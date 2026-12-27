"""Exact combined39 source, strict mock boundary and four-new-host sequencing."""
import contextlib,importlib.util,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE="4684cd2a7122c6645ff08d50972e7b9168a79f4e"
DIR="ci/combined39-d01-e01-e04-e05-compile-draft"
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=90)
class Tests(unittest.TestCase):
    def test_exact_39_and_actual_strict_proxy(self):
        with tempfile.TemporaryDirectory() as t:
            work=Path(t);root=work/"repo"
            sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git(root,"checkout","-q","--detach",BASE)
            dest=root/DIR;dest.mkdir();(dest/"run.py").write_bytes((HERE/"run.py").read_bytes())
            git(root,"add",DIR);git(root,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic combined39 source runner")
            ref=git(root,"rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-I","-B",str(dest/"run.py")]
            sp.run([*cmd,"check","--ref",ref],cwd=root,check=True,timeout=240)
            sp.run([*cmd,"prepare","--ref",ref],cwd=root,check=True,timeout=240)
            self.assertNotEqual(sp.run([*cmd,"prepare","--ref",ref],cwd=root,capture_output=True).returncode,0)
            saved=Path.cwd();os.chdir(root)
            try:
                r=load(dest/"run.py","combined39_runner");base,prior,old,follow,finalmap,g,first,filelist,d01,e01,e01extract,e04,e05=r.load(root,ref)
                self.assertEqual(len(finalmap),39);self.assertEqual(r.mapsha(finalmap),r.NEW_MAP)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),39)
                self.assertEqual(finalmap["DuoReader/LibraryView.swift"],"14dacd50bb13bbf0ef2ed7ce62cda5b0a670018a59fafa0cc0eadf7b290dbdf6")
                self.assertNotIn("DuoReaderUITests/A08DirectEntryUITests.swift",finalmap)
                self.assertEqual({n for m in r.GROUPS.values() for n in m},set(r.PRE))
                calls=[]
                class Probe:
                    def phase(self,rr,w,label,cmd,*args):
                        calls.append(label)
                        if label=="E04-motion-compile":
                            self_outer.assertEqual(r.sha((w/"extract"/"Policy.swift").read_bytes()),e04.EXTRACTS["Policy.swift"])
                            self_outer.assertEqual(r.sha((w/"extract"/"StudyMotionChecks.swift").read_bytes()),e04.EXTRACTS["StudyMotionChecks.swift"])
                        return True
                self_outer=self
                hostwork=work/"actual-host-scratch";hostwork.mkdir()
                self.assertTrue(r.host_e04(root,ref,Probe(),g,"synthetic-sdk",hostwork,e04))
                self.assertEqual(calls,["E04-motion-compile","E04-motion-fixture"])
                old.toolchain=lambda *x:"synthetic-sdk"
                seen=[]
                def compile_boundary(rr,rf):
                    prepared=first.gate.assert_prepared(rr,rf);self.assertEqual(set(prepared),set(finalmap))
                    project=rr/"DuoReader.xcodeproj";project.mkdir()
                    (project/"project.pbxproj").write_text("INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;")
                    for n,v in first.audit.EXPECTED.items():(rr/n).write_bytes(plistlib.dumps(v))
                    plists=first.audit.verify(rr,rf);first.audit.verify(rr,rf,plists)
                    altered=rr/"DuoReader/ReaderScreen.swift";original=altered.read_bytes();altered.write_bytes(original+b"\n")
                    with self.assertRaises(RuntimeError):first.audit.verify(rr,rf,plists)
                    altered.write_bytes(original)
                    extra=rr/"Config/Unexpected.plist";extra.write_text("bad")
                    with self.assertRaises(RuntimeError):first.audit.verify(rr,rf,plists)
                    extra.unlink();seen.append(39)
                    inter=rr.parent/"derived/Build/Intermediates.noindex"
                    for target,prefix in filelist.TARGETS:
                        folder=inter/(target+".build/Objects-normal/arm64");folder.mkdir(parents=True,exist_ok=True)
                        paths=[str((rr/n).resolve()) for n in prepared if n.startswith(prefix)]
                        if len(seen)==2 and target=="DuoReader":
                            paths=[p+".disabled" if p==str((rr/"DuoReader/KnowledgeMap.swift").resolve()) else p for p in paths]
                        (folder/"compiled.SwiftFileList").write_text("\n".join(paths)+"\n")
                first.compiler=compile_boundary
                base.app(root,ref,prior,old,follow,g,first,filelist)
                self.assertEqual(seen,[39])
                shutil.rmtree(root/"DuoReader.xcodeproj")
                for n in first.audit.EXPECTED:(root/n).unlink()
                first.compiler=compile_boundary
                with self.assertRaisesRegex(RuntimeError,"missing exact compiler input records"):
                    base.app(root,ref,prior,old,follow,g,first,filelist)
                self.assertEqual(seen,[39,39])
            finally:os.chdir(saved)
    def test_four_independent_attempts_and_strict_final_outcome(self):
        r=load(HERE/"run.py","combined39_policy")
        reports={target:{"required":count,"matchingFileSHA256":["a"*64]} for target,count in (("DuoReader",38),("DuoReaderUITests",1))}
        lines=["STRICT_SWIFT_FILELIST_EXACT_RECORDS OK "+json.dumps(reports)]
        for name,h in r.PLISTS.items():lines += ["GENERATED_PLIST "+name+" "+h]*2
        raw=("\n".join(lines)+"\n").encode()
        self.assertEqual(r.app_report(raw),reports)
        for bad in (raw.replace(b'"required": 38',b'"required": 37'),raw.replace(b'"required": 1',b'"required": 2'),raw+b"\n"+lines[0].encode(),raw.replace(r.PLISTS["Config/Share.plist"].encode(),b"b"*64)):
            with self.assertRaises(RuntimeError):r.app_report(bad)
        calls=[]
        class Old:
            def toolchain(self,*a):return "synthetic-sdk"
            def verify_prepared(self,*a):pass
        class Prior:
            APP_MARKER="strict-app"
            def phase(self,root,work,label,cmd,*args):
                calls.append(label);(work/(label+".log")).write_bytes(raw);return self.ok
        class Module:
            def __init__(self,label,outcome):self.label=label;self.outcome=outcome
            def host(self,*args):
                calls.append(self.label)
                if self.outcome=="exception":raise RuntimeError("synthetic host failed")
                return self.outcome
        prior=Prior()
        for statuses,appok in (((False,True,True,True),True),(("exception",True,True,True),True),((True,False,True,True),True),((True,True,False,True),True),((True,True,True,False),True),((True,True,True,True),False),((True,True,True,True),True)):
            prior.ok=appok;calls.clear()
            d01,e01,e04,e05=(Module(n,x) for n,x in zip(r.HOSTS,statuses));r.host_e04=lambda *args:e04.host()
            passed=all(x is True for x in statuses) and appok
            with contextlib.redirect_stdout(io.StringIO()) as out:
                if passed:r.aggregate(REPO,BASE,prior,Old(),None,None,None,d01,e01,None,e04,e05)
                else:
                    with self.assertRaises(RuntimeError):r.aggregate(REPO,BASE,prior,Old(),None,None,None,d01,e01,None,e04,e05)
            self.assertEqual(calls,["D01","E01","E04","E05","strict-app-execution"])
            self.assertEqual(r.MARKER in out.getvalue(),passed)
    def test_independent_delta_scope_negatives(self):
        r=load(HERE/"run.py","combined39_deltas")
        self.assertEqual(sum(len(x) for x in r.GROUPS.values()),6)
        self.assertEqual(len({p for x in r.GROUPS.values() for p in x}),6)
        self.assertEqual(set(r.HOSTS),{"D01","E01","E04","E05"})
        prior={"one":b"original"};init={"one":"digest"};after={"one":b"changed"}
        self.assertEqual(r.prove_delta(init,prior,init,after,{"one":r.sha(b"changed")}),after)
        for ii,ff,delta in ((init,{"one":b"wrong"},{"one":r.sha(b"changed")}),({"one":"other"},after,{"one":r.sha(b"changed")}),({"one":"digest","extra":None},{**after,"extra":b"x"},{"one":r.sha(b"changed")})):
            with self.assertRaises(RuntimeError):r.prove_delta(init,prior,ii,ff,delta)
if __name__=="__main__":unittest.main()
