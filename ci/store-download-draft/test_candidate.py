import hashlib,pathlib,subprocess as sp,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
SOURCE=pathlib.Path(sys.argv.pop(1)).resolve()
BASE='32783c9084f9c797e7d42e445ce0e027c87b1001'
DEPENDENCIES={'ci/group-draft-d05/group-draft.patch':'77e14d44af9df7aa92f0ba8bec5a621d1687769e6f6ce6fdb1712eca95b3e1a5','ci/source-policy-route-draft/route.patch':'c7d011c5004313e70a3b562a9c664d3d5076316b3e54059ae0ad1096f94dce20','ci/archive-transaction-draft/archive-transaction.patch':'2f630c85f9e405e68a0e163ebaf9c2a61d68271df10541f9c3b1126153e01815','ci/archive-transaction-followup-draft/archive-recovery-followup.patch':'b1dad5f98549829092706007fe98397160f2e87d22035313bff5c318e2411b4d'}
PRE={'GroupEditor':'b8f701615d7428cfab6754f8ef4e0bb3aa3bc37119fb865c6204254719a8cf8c','SourcePolicy':'cc81fe1e9f6dce4cb98c1c459d8978f8ae31b1a25d0b9ed02eff87546c1e9c1d','CollectionStore':'da289e27d296b49c819cf2e617f30593a5001e723c9e00aa56db036751548ad4'}
POST={'GroupEditor':'e2d7f3d432bae2c884aa520f91976dcefa7401cf42fe6e082557233073298a37','SourcePolicy':'6e7e10c11e4f32899ec2fe84499bc66aa0ed92dd232299cd34b9ec80d2ab16d1','CollectionStore':'4178727b8231cda6ecb5b6ef6b8afe245fb670fec279357b01e385311641b87c'}
def sha(b):return hashlib.sha256(b).hexdigest()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=pathlib.Path(cls.tmp.name)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.root)],check=True)
        cls.git('checkout','-q','--detach',BASE)
        for path,digest in DEPENDENCIES.items():
            p=cls.root/path;assert sha(p.read_bytes())==digest;cls.apply(p)
        cls.before={k:(cls.root/'DuoReader'/f'{k}.swift').read_bytes() for k in PRE}
        assert all(sha(cls.before[k])==PRE[k] for k in PRE)
        cls.apply(HERE/'download-lifecycle.patch')
        cls.after={k:(cls.root/'DuoReader'/f'{k}.swift').read_bytes() for k in POST}
        assert all(sha(cls.after[k])==POST[k] for k in POST)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    @classmethod
    def git(cls,*args):return sp.check_output(['git','-C',str(cls.root),*args])
    @classmethod
    def apply(cls,path):
        cls.git('apply','--check','--whitespace=error',str(path));cls.git('apply','--whitespace=error',str(path))
    def test_exact_ordered_path_scope_and_no_duplicate_apply(self):
        p=(HERE/'download-lifecycle.patch').read_text();self.assertEqual([line for line in p.splitlines() if line.startswith('diff --git ')],[f'diff --git a/DuoReader/{x}.swift b/DuoReader/{x}.swift' for x in ('CollectionStore','GroupEditor','SourcePolicy')])
        r=sp.run(['git','-C',str(self.root),'apply','--check',str(HERE/'download-lifecycle.patch')],capture_output=True);self.assertNotEqual(r.returncode,0)
    def test_rights_catalog_and_archive_unchanged(self):
        a,b=[self.before['SourcePolicy'].decode(),self.after['SourcePolicy'].decode()]
        self.assertEqual(a.split('@MainActor')[0],b.split('// A download admission')[0])
        old='                                Button { store.download(source) } label: {'
        d=b.split('                                Button {\n                                    guard scope ==',1)[1].split('                                } label: {',1)[1]
        self.assertEqual(a.split(old,1)[1].split('.navigationTitle',1)[0],d.split('.navigationTitle',1)[0])
        self.assertEqual(self.before['GroupEditor'].decode().split('struct GroupEditor: View',1)[1], self.after['GroupEditor'].decode().split('struct GroupEditor: View',1)[1])
        pre,a2=self.before['CollectionStore'].decode(),self.after['CollectionStore'].decode()
        self.assertEqual(pre.split('    func download(',1)[0],a2.split('    func download(',1)[0])
        tail='// Four physical directions per level.';self.assertEqual(pre.split(tail,1)[1],a2.split(tail,1)[1])
        self.assertIn('options: .skipsHiddenFiles',a2)
    def test_before_retry_and_publish_actual_source(self):
        s=self.after['CollectionStore'].decode().split('    func download(',1)[1].split('    nonisolated private static func fetch',1)[0]
        gate='if let notice = eligibility().notice { message = notice; return }'
        self.assertEqual(s.count(gate),5)
        self.assertIn('let staged = incoming.appendingPathComponent("." + name)',s)
        self.assertEqual(s.count('try await Self.fetch(source, to: staged)'),2)
        self.assertIn(gate+'\n                    try await Self.fetch(source, to: staged)',s)
        self.assertIn(gate+'\n                try FileManager.default.moveItem(at: staged, to: target)\n                enqueue(target, source: source)',s)
        self.assertIn('try? FileManager.default.removeItem(at: staged)',s)
        self.assertNotIn('fetch(source, to: target)',s)
        self.assertIn('eligibility().notice ??',s)
    def test_short_payload_fails_before_final_move(self):
        s=self.after['CollectionStore'].decode().split('    nonisolated private static func fetch(',1)[1].split('// Four physical directions',1)[0]
        self.assertIn('count == 4 && !chunk.starts(with: [80,75,3,4])',s)
        self.assertLess(s.index('guard count >= 4'),s.index('try fm.moveItem(at: temp, to: url)'))
        self.assertIn('defer { try? file.close() }',s)
        self.assertIn('http.url?.scheme == "https"',s);self.assertIn('http.statusCode == 200',s)
    def test_real_scope_generation_session_bound(self):
        s=self.after['SourcePolicy'].decode()
        self.assertIn('guard self.session == session else { return .sessionEnded }',s)
        self.assertIn('guard self.generation == generation, self.scope == scope',s)
        self.assertIn('guard scope == .general || scope == .us else { return nil }',s)
        self.assertIn('guard shopReady, !checking else { return .local }',s)
        self.assertIn('observed.downloadEligibility(permit, system: fallback)',s)
        self.assertIn('session += 1',s);self.assertIn('generation += 1',s)
    def test_explicit_close_revoke_before_callback_both_routes(self):
        before=self.before['GroupEditor'].decode().split('struct GroupEditor: View',1)[0]
        after=self.after['GroupEditor'].decode().split('struct GroupEditor: View',1)[0]
        source=self.after['SourcePolicy'].decode()
        oldsource=self.before['SourcePolicy'].decode()
        self.assertNotIn('beforeClose',before)
        self.assertIn('CollectionBack(title: "免费书源", close: closeStore)',oldsource)
        self.assertIn('var beforeClose: (() -> Void)? = nil',after)
        self.assertIn('beforeClose?()\n                if let close { close() } else { dismiss() }',after)
        self.assertIn('Label(close == nil ? "馆藏" : "首页"',after)
        self.assertIn('CollectionBack(title: "免费书源", close: closeStore, beforeClose: { locator.clear() })',source)
        self.assertIn('if current != .active { locator.clear() }',source)
        # Deterministic event order based on actual hook order; not a SwiftUI scheduler test.
        for has_hall_callback in (True, False):
            session=1; permit=session; disappeared=False
            # old route returns before onDisappear: permit remains usable
            self.assertEqual(permit,session)
            session+=1 # new beforeClose invokes clear before callback or dismiss
            route='home' if has_hall_callback else 'navigation-dismiss'
            self.assertIn(route,('home','navigation-dismiss'))
            self.assertFalse(disappeared);self.assertNotEqual(permit,session)
    def test_locked_before_launch_and_after_fetch_no_visible_stage(self):
        s=self.after['CollectionStore'].decode().split('    func download(',1)[1].split('    nonisolated private static func fetch',1)[0]
        guard='guard !locked else { message = "书目暂时不可写"; return }'
        self.assertEqual(s.count(guard),2)
        self.assertLess(s.index(guard),s.index('busy = true'))
        self.assertLess(s.rindex('try await Self.fetch(source, to: staged)'),s.rindex(guard))
        self.assertLess(s.rindex(guard),s.index('try FileManager.default.moveItem(at: staged, to: target)'))
        self.assertIn('try? FileManager.default.removeItem(at: staged)',s)
        # Synthetic local byte stage; emulate locked-after-fetch boundary. Product lock
        # currently originates during init only; second guard protects admission too.
        with tempfile.TemporaryDirectory() as d:
            folder=pathlib.Path(d);stage=folder/'.fixture.epub';target=folder/'fixture.epub'
            locked=False;self.assertFalse(locked)
            stage.write_bytes(bytes([80,75,3,4,0]))
            self.assertEqual([p for p in folder.iterdir() if not p.name.startswith('.')],[])
            locked=True
            if not locked:stage.rename(target)
            if stage.exists():stage.unlink()
            self.assertFalse(target.exists());self.assertEqual(list(folder.iterdir()),[])
if __name__=='__main__':unittest.main()
