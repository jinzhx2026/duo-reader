"""Offline exact reconstruction + prepared scope + mocked sole F03 compile boundary."""
import contextlib,hashlib,importlib.util,io,json,os,re,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("group37_optimization",HERE/"run.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=180,umask=0o022)
def app_log(app=36,uit=1):
    report={"DuoReader":{"required":app,"matchingFileSHA256":["a"*64]},"DuoReaderUITests":{"required":uit,"matchingFileSHA256":["b"*64]}}
    return ("STRICT_SWIFT_FILELIST_EXACT_RECORDS OK "+json.dumps(report)+"\n"+"".join(("GENERATED_PLIST "+p+" "+h+"\n")*2 for p,h in m.PLISTS.items())).encode()
class G:
    @staticmethod
    def regular(p):return p.read_bytes()
    @staticmethod
    def source_input(root,ref,n,h):
        data=(root/n).read_bytes();m.need(m.sha(data)==h,"test source drift");return data
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)/"repo"
        git(REPO,"clone","-q","--shared","--no-checkout",str(REPO),str(cls.root))
        git(cls.root,"checkout","-q","--detach",REF)
        assert not git(cls.root,"status","--porcelain")
        cls.check=sp.check_output([sys.executable,"-I","-B",str(HERE/"run.py"),"check","--ref",REF],cwd=cls.root,timeout=240)
        assert cls.check.decode().splitlines().count(m.CHECK)==1 and not git(cls.root,"status","--porcelain")
        cls.prepared=sp.check_output([sys.executable,"-I","-B",str(HERE/"run.py"),"prepare","--ref",REF],cwd=cls.root,timeout=240)
        assert cls.prepared.decode().splitlines().count(m.PREP)==1
        old=Path.cwd()
        try:
            os.chdir(cls.root);base,prior,store,follow,cls.map,g,first,filelist=m.load(cls.root,REF)
            initial,cls.final=follow.reconstruct(cls.root,REF);store.verify_prepared(cls.root,REF,follow,g)
        finally:os.chdir(old)
        assert len(initial)==len(cls.final)==37 and m.mapsha(cls.map)==m.NEW_MAP
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_exact_prepared(self):
        self.assertEqual(m.hashes(self.final),self.map)
        self.assertEqual({n:m.sha((self.root/n).read_bytes()) for n in self.final},self.map)
        self.assertEqual(sum(n.startswith("DuoReader/") for n in self.map),36)
        self.assertEqual(sum(n.startswith("DuoReaderUITests/") for n in self.map),1)
        self.assertEqual(m.HOSTS,("F03",))
        self.assertEqual(len({p for rows in m.GROUPS.values() for p in rows}),5)
        self.assertEqual(self.map[m.CLOSE],m.GROUPS["B10"][m.CLOSE])
        self.assertFalse(any("ContinuousTailAudit" in n for n in self.map))
        # D10/F03/C/B10 are the only changed paths vs actual36, previous 32 unchanged.
        original=json.loads(git(self.root,"show",REF+":ci/e07-citation-character-boundary-draft/manifest.json"))["oldMap"]
        self.assertEqual(m.mapsha(original),m.OLD_MAP)
        self.assertEqual({n for n in self.map if self.map[n]!=original.get(n)},set(m.PRE))
        self.assertEqual(len([n for n in original if self.map[n]==original[n]]),32)
    def test_mock_host_and_failure(self):
        class Prior:
            def __init__(self,ok):self.ok=ok;self.calls=[]
            def phase(self,*a):
                self.calls.append(a)
                return self.ok if len(self.calls)==1 else True
        for ok in (True,False):
            with tempfile.TemporaryDirectory() as t:
                work=Path(t);p=Prior(ok);self.assertEqual(m.host(self.root,REF,p,G(),"synthetic-sdk",work),ok)
                self.assertEqual(len(p.calls),2 if ok else 1)
                c=p.calls[0]
                self.assertEqual(c[2],"F03-cold-count-compile")
                self.assertEqual(c[3],["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk","synthetic-sdk","-parse-as-library",self.root/m.WORKER,self.root/m.INDEX,self.root/m.FIXTURE,"-lsqlite3","-o",work/"f03-cold-count"])
                if ok:self.assertEqual(p.calls[1][2:],("F03-cold-count-fixture",[work/"f03-cold-count"],120,m.HOST_MARKER))
        with self.assertRaises(RuntimeError):
            m.verify_host_source(self.final[m.WORKER]+b"\n",self.final[m.INDEX],(self.root/m.FIXTURE).read_bytes())
    def test_app_report_rejects_drift(self):
        self.assertEqual(m.app_report(app_log())["DuoReader"]["required"],36)
        for data in (app_log(35),app_log(36,2),app_log()+app_log(),app_log().replace(b"GENERATED_PLIST",b"FAKE_PLIST",1)):
            with self.assertRaises(RuntimeError):m.app_report(data)
    def test_mock_aggregate_only_one_host_and_app_independent(self):
        class Old:
            def toolchain(self,*_):return "synthetic-sdk"
            def verify_prepared(self,*_):pass
        class Prior:
            APP_MARKER="STUB_APP"
            def __init__(self,ok):self.ok=ok;self.calls=[]
            def phase(self,root,work,label,*args):
                self.calls.append(label)
                if label=="F03-cold-count-compile":return self.ok
                if label=="F03-cold-count-fixture":return True
                if label=="strict-app-execution":
                    (work/"strict-app-execution.log").write_bytes(app_log());return True
                raise AssertionError(label)
        for ok in (True,False):
            p=Prior(ok);out=io.StringIO()
            with contextlib.redirect_stdout(out):
                if ok:m.aggregate(self.root,REF,None,p,Old(),None,G(),None,None)
                else:
                    with self.assertRaises(RuntimeError):m.aggregate(self.root,REF,None,p,Old(),None,G(),None,None)
            self.assertEqual(p.calls,["F03-cold-count-compile"]+(["F03-cold-count-fixture"] if ok else [])+["strict-app-execution"])
            self.assertEqual(out.getvalue().splitlines().count(m.MARKER),int(ok))
            self.assertNotIn("B10 PASS",out.getvalue());self.assertNotIn("D10 PASS",out.getvalue())
    def test_frozen_source_drift_rejected(self):
        path=self.root/m.PATCHES["F03"];raw=path.read_bytes();old=Path.cwd()
        try:
            path.write_bytes(raw+b"\n");os.chdir(self.root)
            with self.assertRaises((RuntimeError,ValueError)):m.load(self.root,REF)
        finally:path.write_bytes(raw);os.chdir(old)
if __name__=="__main__":
    REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);unittest.main()
