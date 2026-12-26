"""Offline structural checks of the exact dormant SourcePolicy patch, not native CoreLocation."""
import hashlib, pathlib, subprocess, tempfile, unittest
HERE=pathlib.Path(__file__).resolve().parent
PRE='35461b1e43edec67c4a142beb3b5ca9dd3b040f58ba6e32ea8ca7cc9094dcd3f'
POST='cc81fe1e9f6dce4cb98c1c459d8978f8ae31b1a25d0b9ed02eff87546c1e9c1d'
PATH='DuoReader/SourcePolicy.swift'
def sha(data):return hashlib.sha256(data).hexdigest()
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name);target=self.root/PATH;target.parent.mkdir()
        old=subprocess.check_output(['git','-C',str(HERE.parent),'show','HEAD:'+PATH]);self.assertEqual(sha(old),PRE);target.write_bytes(old)
        subprocess.run(['git','apply','--check','--whitespace=error',str(HERE/'route.patch')],cwd=self.root,check=True)
        subprocess.run(['git','apply','--whitespace=error',str(HERE/'route.patch')],cwd=self.root,check=True)
        self.old=old.decode();self.new=target.read_text();self.assertEqual(sha(target.read_bytes()),POST)
    def tearDown(self):self.tmp.cleanup()
    def test_only_source_policy_and_scope_unchanged(self):
        patch=(HERE/'route.patch').read_text();self.assertEqual(patch.count('diff --git '),1);self.assertIn('diff --git a/'+PATH+' b/'+PATH,patch)
        a,b='    static func scope(', '    static func language('
        old=self.old.split(a,1)[1].split(b,1)[0];new=self.new.split(a,1)[1].split('    // A queued CLLocationManager callback',1)[0]
        self.assertEqual(old,new)
        self.assertEqual(self.old.split(b,1)[1].split('@MainActor',1)[0],self.new.split(b,1)[1].split('@MainActor',1)[0])
        self.assertEqual(self.old.split('struct SourceLibrary:',1)[1],self.new.split('struct SourceLibrary:',1)[1])
    def test_request_identity_and_invalidation(self):
        self.assertIn('active === callback',self.new);self.assertNotIn('manager.requestLocation()',self.new)
        helper=self.new.split('private func stopLocationRequest()',1)[1].split('private func accepts',1)[0];self.assertLess(helper.index('locationRequest = nil'),helper.index('old?.delegate = nil'))
        self.assertEqual(self.new.count('stopLocationRequest()'),4)
        self.assertIn('guard manager === self.manager else { return }',self.new)
        self.assertIn('guard accepts(manager) else { return }',self.new)
        self.assertIn('guard accepts(manager), authorized, let fix',self.new)
        self.assertIn('guard accepts(manager), authorized, generation == request',self.new)
        self.assertIn('guard accepts(manager), generation == request',self.new)
        request=self.new.split('let active = CLLocationManager()',1)[1].split('Task {',1)[0]
        self.assertLess(request.index('locationRequest = active'),request.index('active.delegate = self'));self.assertLess(request.index('active.delegate = self'),request.index('active.requestLocation()'))
        self.assertIn('fix.timestamp >= requestedAt',self.new)
    def test_drift_patch_fails(self):
        target=self.root/PATH;target.write_text(self.old.replace('private let manager = CLLocationManager()','private let manager = CLLocationManager() // drift'))
        r=subprocess.run(['git','apply','--check',str(HERE/'route.patch')],cwd=self.root,capture_output=True);self.assertNotEqual(r.returncode,0)
if __name__=='__main__':unittest.main()
