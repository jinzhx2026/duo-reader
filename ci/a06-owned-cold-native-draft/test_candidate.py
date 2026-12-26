"""Exact A06 source and receipt-contract tests; no native UI or Mac execution."""
import hashlib,importlib.util,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE="f4d6c11be6be567ace445b85dcec30615169b897"
DIR="ci/a06-owned-cold-native-draft"
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=90)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(cls.root)],check=True)
        git(cls.root,"checkout","-q","--detach",BASE)
        dest=cls.root/DIR;dest.mkdir()
        for n in ("source.py","native.py","run.sh","bound.py","manifest.json","OwnedReadingAppearanceColdTests.swift"):shutil.copyfile(HERE/n,dest/n)
        git(cls.root,"add",DIR);git(cls.root,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-qm","Synthetic A06 cold source")
        cls.ref=git(cls.root,"rev-parse","HEAD").decode().strip()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_source_prepare_and_strict_generated_audit(self):
        cmd=[sys.executable,"-I","-B",str(self.root/DIR/"source.py")]
        sp.run([*cmd,"prepare","--ref",self.ref],cwd=self.root,check=True,timeout=180)
        try:
            m=json.loads((HERE/"manifest.json").read_text());self.assertEqual(len(m["previous_final"]),30);self.assertEqual(len(m["final"]),33)
            for n,h in {**m["final"],**m["capture_post"]}.items():self.assertEqual(hashlib.sha256((self.root/n).read_bytes()).hexdigest(),h)
            self.assertNotEqual(sp.run([*cmd,"prepare","--ref",self.ref],cwd=self.root,capture_output=True).returncode,0)
            # Actual strict plist/33-path audit code against synthetic exact
            # generated output; no Xcode or native claim.
            script="""import importlib.util,plistlib,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('s',Path.cwd()/'ci/a06-owned-cold-native-draft/source.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
root=Path.cwd();_,_,_,_,first,_=m.load(root,sys.argv[1],prepared=True)
project=root/'DuoReader.xcodeproj';project.mkdir()
(project/'project.pbxproj').write_text('INFOPLIST_FILE = "Config/Reader.plist";\\nINFOPLIST_FILE = "Config/Share.plist";\\n')
for name,p in first.audit.EXPECTED.items():(root/name).write_bytes(plistlib.dumps(p))
firsthash=m.verify_generated(root,sys.argv[1]);assert m.verify_generated(root,sys.argv[1],firsthash)==firsthash
extra=root/'DuoReader/Unexpected.swift';extra.write_text('// extra')
try:
 m.verify_generated(root,sys.argv[1],firsthash)
except RuntimeError:pass
else:raise RuntimeError('extra source accepted')
finally:extra.unlink()
"""
            sp.run([sys.executable,"-I","-B","-c",script,self.ref],cwd=self.root,check=True,timeout=180)
        finally:git(self.root,"reset","--hard",self.ref);git(self.root,"clean","-fd","--","DuoReader","DuoReaderUITests","Config","DuoReader.xcodeproj")
    def test_actual_fixture_scope_and_no_injected_defaults(self):
        f=(HERE/"OwnedReadingAppearanceColdTests.swift").read_text()
        for token in ('func testRealFilesTXTSharedAppearanceCold()','reader.terminate()','reader.wait(for: .notRunning','reader.launch()','a06Brightness.adjust(toNormalizedSliderPosition: 0.5)','"22 磅 · 薄荷 · 82%"','XCTAssertEqual(reader.buttons.matching(identifier: "owned-OrbitHarbor").count, 1)','a06-cold-settings-verified','try signal("02-import", "terminated")'):
            self.assertIn(token,f)
        self.assertEqual(f.count('pick(reader, "reader"'),1)
        self.assertNotIn("UserDefaults",f);self.assertNotIn("launchArguments",f)
        sp.run(["bash","-n",str(HERE/"run.sh")],check=True)
        p=sp.run([sys.executable,str(HERE/"bound.py"),"1",sys.executable,"-c","import time;time.sleep(10)"],capture_output=True,timeout=10)
        self.assertEqual(p.returncode,124)
    def test_host_snapshot_contract_and_marker_rejections(self):
        script="""import importlib.util,sys,tempfile,plistlib,json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'ci/a06-owned-cold-native-draft'))
import native as n
with tempfile.TemporaryDirectory() as t:
 d=Path(t);c=d/'Library/Application Support/Collection';c.mkdir(parents=True);(c/'Incoming').mkdir()
 (c/(n.DIGEST+'.txt')).write_bytes(n.EXPECTED);(c/'index.json').write_text(json.dumps({'volumes':[{'id':n.DIGEST,'title':'OrbitHarbor','file':n.DIGEST+'.txt'}]}))
 (d/n.src.PREFERENCE_CALLBACK).write_bytes(b'single-match')
 p=d/'Library/Preferences';p.mkdir();(p/'com.jin.duoreader.plist').write_bytes(plistlib.dumps({'desk.points':22,'desk.stock':'薄荷','desk.dim':0.18}))
 store=n.storage(d);appearance=n.appearance(d);views={}
 for stage,ids in zip(n.STAGES,([100],[],[101])):
  v={'storage':store,'appearance':appearance,'pids':ids};n.validate_snapshot(stage,v,views);views[stage]=v
 try:n.validate_snapshot('reopened',{'storage':store,'appearance':appearance,'pids':[100]},{k:views[k] for k in ('first','stopped')})
 except RuntimeError:pass
 else:raise RuntimeError('same PID accepted')
 marks=('save-root','save','enter','a06-home-desk','a06-home-reading','a06-home-paper','a06-home-brightness','a06-home-done','inventory-dismissed','reader-root','reader-select','reader-returned','inventory-restored','original-text','listen-enabled','a06-owned-desk','a06-owned-font-decrease','a06-owned-paper','a06-brightness-adjust','a06-brightness-82','a06-owned-done','a06-return-library','a06-reverse-desk','a06-reverse-reading','a06-reverse-done','a06-settings-roundtrip','a06-before-restart','a06-reader-terminated','a06-second-launch','a06-second-enter','a06-second-inventory','a06-second-read','a06-second-original-text','a06-second-tools','a06-second-desk','a06-second-done','a06-cold-settings-verified')
 fixture='fixture'
 rows=['A06_SOURCE_PREPARED '+n.src.EXPERIMENT+' '+fixture,'A06_COLD no-reader-process','A06_GENERATED_SCOPE audit-before','A06_GENERATED_SCOPE audit-after']
 for name in ('Config/Reader.plist','Config/Share.plist'):
  rows.extend(['GENERATED_PLIST '+name+' '+('a'*64)]*2)
 for name in marks:
  rows.append('D09 '+name+' 1.0')
  if name in ('a06-before-restart','a06-reader-terminated','a06-cold-settings-verified'):
   stage={'a06-before-restart':'first','a06-reader-terminated':'stopped','a06-cold-settings-verified':'reopened'}[name]
   rows.append('A06_CHECKPOINT '+stage+' '+json.dumps(views[stage]))
 rows.extend(['A06_FINAL '+json.dumps({'storage':store,'appearance':appearance}),'A06_CLEANUP '+json.dumps({'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True})])
 log='\\n'.join(rows);n.validate_log(log,fixture)
 for bad in (log.replace('D09 a06-second-read 1.0',''),log+'\\nD09 reader-select 1.0',log.replace('"cleanupConfirmed": true','"cleanupConfirmed": false')):
  try:n.validate_log(bad,fixture)
  except RuntimeError:pass
  else:raise RuntimeError('bad log accepted')
 (p/'com.jin.duoreader.plist').write_bytes(plistlib.dumps({'desk.points':22,'desk.stock':'薄荷','desk.dim':0.17}))
 try:n.appearance(d)
 except RuntimeError:pass
 else:raise RuntimeError('wrong brightness accepted')
"""
        sp.run([sys.executable,"-I","-B","-c",script],cwd=self.root,check=True)
if __name__=="__main__":unittest.main()
