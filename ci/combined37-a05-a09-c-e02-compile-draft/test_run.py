"""Exact combined37 source, strict mock boundary and four-new-host sequencing."""
import contextlib,importlib.util,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE="072bda5992d480102ea73c7c31cc1d7041792131"
DIR="ci/combined37-a05-a09-c-e02-compile-draft"
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=90)
class Tests(unittest.TestCase):
    def test_exact_37_and_actual_strict_proxy(self):
        with tempfile.TemporaryDirectory() as t:
            work=Path(t);root=work/"repo"
            sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git(root,"checkout","-q","--detach",BASE)
            dest=root/DIR;dest.mkdir();(dest/"run.py").write_bytes((HERE/"run.py").read_bytes())
            git(root,"add",DIR);git(root,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic combined37 source runner")
            ref=git(root,"rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-I","-B",str(dest/"run.py")]
            sp.run([*cmd,"check","--ref",ref],cwd=root,check=True,timeout=240)
            sp.run([*cmd,"prepare","--ref",ref],cwd=root,check=True,timeout=240)
            self.assertNotEqual(sp.run([*cmd,"prepare","--ref",ref],cwd=root,capture_output=True).returncode,0)
            saved=Path.cwd();os.chdir(root)
            try:
                r=load(dest/"run.py","combined37_runner");base,prior,old,follow,finalmap,g,first,filelist,mods=r.load(root,ref)
                self.assertEqual(len(finalmap),37);self.assertEqual(r.mapsha(finalmap),r.NEW_MAP)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),37)
                self.assertEqual(finalmap["DuoReader/LibraryView.swift"],r.GROUPS["A05"]["DuoReader/LibraryView.swift"])
                self.assertEqual(sum(1 for p in finalmap if p.startswith("DuoReaderUITests/")),1)
                self.assertEqual({n for m in r.GROUPS.values() for n in m},set(r.PRE))
                # Actual exact combined prepared host inputs are accepted by
                # each real independent host adapter before fake compiler exit.
                calls=[];inputs={}
                expected={
                    "A05-restore-compile":{"ReaderLayout.swift":r.LAYOUT_SHA,"A05Fixture.swift":mods["A05"].HOST_SHA},
                    "A09-trail-compile":{"ReaderLayout.swift":r.LAYOUT_SHA,"ReadingRecord.swift":r.RECORD_SHA,"ReadingWindow.swift":r.WINDOW_SHA,"A09FixedTrailProbe.swift":mods["A09"].HOST_SHA},
                    "C-parallel-media-compile":{"ListeningIntent.swift":r.LISTENING_SHA,"c-parallel-media.swift":mods["C-PARALLEL"].HOST_SHA},
                    "E02-original-compile":{"ReaderLayout.swift":r.LAYOUT_SHA,"ReadingRecord.swift":r.RECORD_SHA,"ReadingWindow.swift":r.WINDOW_SHA,
                        "LibraryTexts.swift":r.LIBRARY_TEXTS_SHA,"KnowledgeMap.swift":mods["E02"].POST,"OriginalQuoteTests.swift":mods["E02"].PINS[mods["E02"].SOURCE+"/OriginalQuoteTests.swift"]},
                }
                class RejectCompile:
                    def phase(self,rr,ww,label,cmd,*args):
                        calls.append(label);assert "swiftc" in cmd
                        paths=[Path(x) for x in cmd if str(x).endswith(".swift")]
                        assert len(paths)==len({p.name for p in paths})
                        inputs[label]={p.name:r.sha(p.read_bytes()) for p in paths}
                        assert inputs[label]==expected[label],(label,inputs[label],expected[label])
                        return False
                for name in r.HOSTS:
                    w=work/name;w.mkdir()
                    self.assertFalse(mods[name].host(root,ref,RejectCompile(),g,"synthetic-sdk",w))
                self.assertEqual(calls,["A05-restore-compile","A09-trail-compile","C-parallel-media-compile","E02-original-compile"])
                support=root/"DuoReader/ReadingRecord.swift";before=support.read_bytes();support.write_bytes(before+b"\n")
                (work/"A09-tampered").mkdir();(work/"E02-tampered").mkdir()
                try:
                    with self.assertRaises(RuntimeError):mods["A09"].host(root,ref,RejectCompile(),g,"synthetic-sdk",work/"A09-tampered")
                    with self.assertRaises(RuntimeError):mods["E02"].host(root,ref,RejectCompile(),g,"synthetic-sdk",work/"E02-tampered")
                finally:support.write_bytes(before)
                layout=root/r.LAYOUT;before=layout.read_bytes();layout.write_bytes(before+b"\n")
                try:
                    for name in ("A05","A09","E02"):
                        ww=work/(name+"-layout-tampered");ww.mkdir()
                        with self.assertRaisesRegex(RuntimeError,"exact prepared closure host input"):mods[name].host(root,ref,RejectCompile(),g,"synthetic-sdk",ww)
                    self.assertEqual(calls,["A05-restore-compile","A09-trail-compile","C-parallel-media-compile","E02-original-compile"])
                finally:layout.write_bytes(before)
                self.assertEqual(inputs,expected)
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
                    extra.unlink();seen.append(37)
                    inter=rr.parent/"derived/Build/Intermediates.noindex"
                    for target,prefix in filelist.TARGETS:
                        folder=inter/(target+".build/Objects-normal/arm64");folder.mkdir(parents=True,exist_ok=True)
                        paths=[str((rr/n).resolve()) for n in prepared if n.startswith(prefix)]
                        if len(seen)==2 and target=="DuoReader":
                            paths=[p+".disabled" if p==str((rr/"DuoReader/KnowledgeMap.swift").resolve()) else p for p in paths]
                        (folder/"compiled.SwiftFileList").write_text("\n".join(paths)+"\n")
                first.compiler=compile_boundary
                base.app(root,ref,prior,old,follow,g,first,filelist)
                self.assertEqual(seen,[37])
                shutil.rmtree(root/"DuoReader.xcodeproj")
                for n in first.audit.EXPECTED:(root/n).unlink()
                first.compiler=compile_boundary
                with self.assertRaisesRegex(RuntimeError,"missing exact compiler input records"):
                    base.app(root,ref,prior,old,follow,g,first,filelist)
                self.assertEqual(seen,[37,37])
            finally:os.chdir(saved)
    def test_four_independent_attempts_and_strict_final_outcome(self):
        r=load(HERE/"run.py","combined37_policy")
        reports={target:{"required":count,"matchingFileSHA256":["a"*64]} for target,count in (("DuoReader",36),("DuoReaderUITests",1))}
        lines=["STRICT_SWIFT_FILELIST_EXACT_RECORDS OK "+json.dumps(reports)]
        for name,h in r.PLISTS.items():lines += ["GENERATED_PLIST "+name+" "+h]*2
        raw=("\n".join(lines)+"\n").encode()
        self.assertEqual(r.app_report(raw),reports)
        for bad in (raw.replace(b'"required": 36',b'"required": 35'),raw.replace(b'"required": 1',b'"required": 2'),raw+b"\n"+lines[0].encode(),raw.replace(r.PLISTS["Config/Share.plist"].encode(),b"b"*64)):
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
            mods={n:Module(n,x) for n,x in zip(r.HOSTS,statuses)}
            passed=all(x is True for x in statuses) and appok
            with contextlib.redirect_stdout(io.StringIO()) as out:
                if passed:r.aggregate(REPO,BASE,prior,Old(),None,None,None,mods)
                else:
                    with self.assertRaises(RuntimeError):r.aggregate(REPO,BASE,prior,Old(),None,None,None,mods)
            self.assertEqual(calls,["A05","A09","C-PARALLEL","E02","strict-app-execution"])
            self.assertEqual(r.MARKER in out.getvalue(),passed)
    def test_full_source_host_list_admission(self):
        from types import SimpleNamespace
        r=load(HERE/"run.py","combined37_host_closure")
        a09=SimpleNamespace(SUPPORT={r.RECORD:r.RECORD_SHA,r.WINDOW:r.WINDOW_SHA})
        self.assertEqual(r.exact_host_inputs("A09",a09),{r.RECORD:r.RECORD_SHA,r.WINDOW:r.WINDOW_SHA,r.LAYOUT:r.LAYOUT_SHA})
        e02=SimpleNamespace(PRODUCT="DuoReader/KnowledgeMap.swift",POST=r.GROUPS["E02"]["DuoReader/KnowledgeMap.swift"])
        e02.HOST_INPUTS={r.RECORD:r.RECORD_SHA,r.WINDOW:r.WINDOW_SHA,r.LIBRARY_TEXTS:r.LIBRARY_TEXTS_SHA,e02.PRODUCT:e02.POST}
        self.assertEqual(r.exact_host_inputs("E02",e02),{**e02.HOST_INPUTS,r.LAYOUT:r.LAYOUT_SHA})
        for bad in ({r.RECORD:r.RECORD_SHA},{r.RECORD:r.RECORD_SHA,r.WINDOW:"bad"},{**a09.SUPPORT,"other":"wrong"}):
            with self.assertRaises(RuntimeError):r.exact_host_inputs("A09",SimpleNamespace(SUPPORT=bad))
        for bad in ({**e02.HOST_INPUTS,r.WINDOW:"bad"},{**e02.HOST_INPUTS,"other":"wrong"}):
            with self.assertRaises(RuntimeError):r.exact_host_inputs("E02",SimpleNamespace(PRODUCT=e02.PRODUCT,POST=e02.POST,HOST_INPUTS=bad))
        self.assertEqual(r.exact_host_inputs("A05",SimpleNamespace(LAYOUT=r.LAYOUT,LAYOUT_SHA=r.LAYOUT_SHA)),{r.LAYOUT:r.LAYOUT_SHA})
        self.assertEqual(r.exact_host_inputs("C-PARALLEL",SimpleNamespace(STORE=r.LISTENING,STORE_SHA=r.LISTENING_SHA)),{r.LISTENING:r.LISTENING_SHA})
    def test_independent_delta_scope_negatives(self):
        r=load(HERE/"run.py","combined37_deltas")
        self.assertEqual(sum(len(x) for x in r.GROUPS.values()),4)
        self.assertEqual(len({p for x in r.GROUPS.values() for p in x}),4)
        self.assertEqual(set(r.HOSTS),{"A05","A09","C-PARALLEL","E02"})
        prior={"one":b"original"};init={"one":"digest"};after={"one":b"changed"}
        self.assertEqual(r.prove_delta(init,prior,init,after,{"one":r.sha(b"changed")}),after)
        for ii,ff,delta in ((init,{"one":b"wrong"},{"one":r.sha(b"changed")}),({"one":"other"},after,{"one":r.sha(b"changed")}),({"one":"digest","extra":None},{**after,"extra":b"x"},{"one":r.sha(b"changed")})):
            with self.assertRaises(RuntimeError):r.prove_delta(init,prior,ii,ff,delta)
if __name__=="__main__":unittest.main()
