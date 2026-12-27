"""Exact 37 source and independent new host/strict-app outcome gates, no native compile."""
import contextlib,importlib.util,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE="a3bf8f829c2edda2188b4dcc9be638b06fb7a265"
DIR="ci/e02-original-37-compile-draft"
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=90)
class Tests(unittest.TestCase):
    def test_exact_new37_and_actual_strict_proxy(self):
        with tempfile.TemporaryDirectory() as t:
            work=Path(t);root=work/"repo"
            sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git(root,"checkout","-q","--detach",BASE)
            dest=root/DIR;dest.mkdir();(dest/"run.py").write_bytes((HERE/"run.py").read_bytes())
            git(root,"add",DIR);git(root,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic source runner")
            ref=git(root,"rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-I","-B",str(dest/"run.py")]
            sp.run([*cmd,"check","--ref",ref],cwd=root,check=True,timeout=180)
            sp.run([*cmd,"prepare","--ref",ref],cwd=root,check=True,timeout=180)
            self.assertNotEqual(sp.run([*cmd,"prepare","--ref",ref],cwd=root,capture_output=True).returncode,0)
            saved=Path.cwd();os.chdir(root)
            try:
                r=load(dest/"run.py","e02_original_runner");base,prior,old,follow,finalmap,g,first,filelist=r.load(root,ref)
                self.assertEqual(len(finalmap),37);self.assertEqual(r.mapsha(finalmap),r.NEW_MAP)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),37)
                self.assertEqual(finalmap["DuoReader/LibraryView.swift"],"dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc")
                self.assertEqual(finalmap[r.PRODUCT],r.POST)
                self.assertEqual(finalmap["DuoReader/StarAtlas.swift"],"a6f1fc07f7839655db301d9bcb3fb523e3c2f76070dfe9e5be7f07872c5276e9")
                # Exact actual prepared source and one real fixture path, but mock process
                # execution; never compile Swift in the pretoolchain source test.
                calls=[]
                class FakeHost:
                    def phase(self,rr,ww,label,cmd,*args):
                        calls.append(label);self.test.assertEqual(rr,root)
                        if label=="E02-original-compile":
                            self.test.assertEqual({str(x) for x in cmd if str(x).endswith(".swift")},
                                {str(root/n) for n in r.HOST_INPUTS}|{str(root/r.SOURCE/"OriginalQuoteTests.swift")})
                            self.test.assertEqual(cmd[:6],["xcrun","--sdk","macosx","swiftc","-swift-version","5"])
                            self.test.assertIn("-parse-as-library",cmd)
                        else:
                            self.test.assertEqual(label,"E02-original-fixture")
                            self.test.assertEqual(cmd,[ww/"e02-original"])
                            self.test.assertEqual(args,(120,r.HOST_MARKER))
                        return self.ok
                fake=FakeHost();fake.test=self;fake.ok=False
                w=work/"host-fail";w.mkdir();self.assertFalse(r.host(root,ref,fake,g,"sdk",w))
                self.assertEqual(calls,["E02-original-compile"])
                fake.ok=True
                w=work/"host-pass";w.mkdir();self.assertTrue(r.host(root,ref,fake,g,"sdk",w))
                self.assertEqual(calls,["E02-original-compile","E02-original-compile","E02-original-fixture"])
                for candidate in (root/r.PRODUCT,root/r.SOURCE/"OriginalQuoteTests.swift",root/"DuoReader/LibraryTexts.swift"):
                    original=candidate.read_bytes();candidate.write_bytes(original+b"\n")
                    with self.subTest(candidate=candidate),self.assertRaises(RuntimeError):
                        r.host(root,ref,fake,g,"sdk",w)
                    candidate.write_bytes(original)
                old.toolchain=lambda *x:"synthetic-sdk"
                seen=[]
                def compile_boundary(rr,rf):
                    prepared=first.gate.assert_prepared(rr,rf);self.assertEqual(set(prepared),set(finalmap))
                    project=rr/"DuoReader.xcodeproj";project.mkdir()
                    (project/"project.pbxproj").write_text("INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;")
                    for n,v in first.audit.EXPECTED.items():(rr/n).write_bytes(plistlib.dumps(v))
                    plists=first.audit.verify(rr,rf);first.audit.verify(rr,rf,plists)
                    altered=rr/r.PRODUCT;original=altered.read_bytes();altered.write_bytes(original+b"\n")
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
                            paths=[p+".disabled" if p==str((rr/r.PRODUCT).resolve()) else p for p in paths]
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
    def test_new_outcome_policy_and_app_report(self):
        r=load(HERE/"run.py","e02_original_runner_policy")
        reports={target:{"required":count,"matchingFileSHA256":["a"*64]} for target,count in (("DuoReader",36),("DuoReaderUITests",1))}
        lines=["STRICT_SWIFT_FILELIST_EXACT_RECORDS OK "+json.dumps(reports)]
        for name,h in r.PLISTS.items():lines += ["GENERATED_PLIST "+name+" "+h]*2
        raw=("\n".join(lines)+"\n").encode()
        self.assertEqual(r.app_report(raw),reports)
        for bad in (raw.replace(b'"required": 36',b'"required": 35'),raw.replace(b'"required": 1',b'"required": 2'),raw+b"\n"+lines[0].encode(),raw.replace(r.PLISTS["Config/Reader.plist"].encode(),b"b"*64)):
            with self.assertRaises(RuntimeError):r.app_report(bad)
        calls=[]
        class Old:
            def toolchain(self,*a):return "synthetic-sdk"
            def verify_prepared(self,*a):pass
        class Prior:
            APP_MARKER="strict-app"
            def phase(self,root,work,label,cmd,*args):
                calls.append(label);(work/(label+".log")).write_bytes(raw);return self.ok
        prior=Prior()
        for hostok,appok in ((False,True),(True,False),(True,True)):
            prior.ok=appok;calls.clear()
            def host(*args):calls.append("only-new-host");return hostok
            r.host=host
            with contextlib.redirect_stdout(io.StringIO()) as out:
                if hostok and appok:r.aggregate(REPO,BASE,None,prior,Old(),None,None,None,None)
                else:
                    with self.assertRaises(RuntimeError):r.aggregate(REPO,BASE,None,prior,Old(),None,None,None,None)
            self.assertEqual(calls,["only-new-host","strict-app-execution"])
            self.assertEqual(r.MARKER in out.getvalue(),hostok and appok)
            self.assertIn("PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS",out.getvalue())
    def test_pure_host_no_old_fixtures_and_compile_failure(self):
        r=load(HERE/"run.py","e02_original_host_policy")
        class G:
            def regular(self,path):return b"host"
            def source_input(self,*a):return b"fixture"
        r.HOST_INPUTS={n:r.sha(b"host") for n in r.HOST_INPUTS}
        r.PINS[r.SOURCE+"/OriginalQuoteTests.swift"]=r.sha(b"fixture")
        for compile_ok in (False,True):
            calls=[]
            class Prior:
                def phase(self,root,work,label,cmd,*args):
                    calls.append((label,cmd,args));return compile_ok
            with tempfile.TemporaryDirectory() as t:
                self.assertEqual(r.host(REPO,BASE,Prior(),G(),"synthetic-sdk",Path(t)),compile_ok)
            self.assertEqual([v[0] for v in calls],["E02-original-compile","E02-original-fixture"] if compile_ok else ["E02-original-compile"])
            self.assertEqual(calls[0][1][:6],["xcrun","--sdk","macosx","swiftc","-swift-version","5"])
            self.assertIn("-parse-as-library",calls[0][1])
            self.assertEqual({str(REPO/n) for n in r.HOST_INPUTS},{str(x) for x in calls[0][1] if str(x).endswith(".swift") and str(x)!=str(REPO/r.SOURCE/"OriginalQuoteTests.swift")})
            if compile_ok:self.assertEqual(calls[1][2][-1],r.HOST_MARKER)
if __name__=="__main__":unittest.main()
