"""Exact E07 citation same36 source and independent new host/strict-app outcome gates; no Swift run."""
import contextlib,importlib.util,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE="ba91c8e6c51942f5189a986386eed3032e2b9bc3"
DIR="ci/e07-citation-36-compile-draft"
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=120)
class Tests(unittest.TestCase):
    def test_exact_same36_and_actual_strict_proxy(self):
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
                r=load(dest/"run.py","e07_citation_runner");base,prior,old,follow,m,finalmap,g,first,filelist=r.load(root,ref)
                self.assertEqual(len(finalmap),36);self.assertEqual(r.mapsha(finalmap),r.NEW_MAP)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),36)
                self.assertEqual(finalmap[r.PRODUCT],r.POST)
                self.assertEqual({n:finalmap[n] for n in r.SUPPORT},r.SUPPORT)
                actual=(root/r.PRODUCT).read_bytes();r.verify_host_source(actual)
                for unexpected in (b'\nimport FoundationModels\n',b'\nstruct Fake { let x: ReadingWindow }\n'):
                    with self.assertRaises(RuntimeError):r.verify_host_source(actual+unexpected)
                calls=[]
                class FakeHost:
                    def phase(self,rr,ww,label,cmd,*args):
                        calls.append(label)
                        if label=='E07-citation-compile':
                            self.test.assertEqual(cmd[:7],['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk'])
                            self.test.assertEqual(cmd[7:11],["synthetic-sdk","-parse-as-library",root/r.PRODUCT,root/r.SOURCE/'CitationCharacterBoundaryTests.swift'])
                            self.test.assertEqual(r.sha((root/r.PRODUCT).read_bytes()),r.POST)
                            self.test.assertEqual(r.sha((root/r.SOURCE/'CitationCharacterBoundaryTests.swift').read_bytes()),r.HOST_SHA)
                            self.test.assertEqual({str(x) for x in cmd if str(x).endswith(".swift")},
                                {str(root/r.PRODUCT),str(root/r.SOURCE/'CitationCharacterBoundaryTests.swift')})
                            return self.ok
                        self.test.assertEqual(label,'E07-citation-fixture')
                        self.test.assertEqual(cmd,[ww/'e07-citation'])
                        self.test.assertEqual(args,(120,r.HOST_MARKER));return self.ok
                fake=FakeHost();fake.test=self;fake.ok=False
                w=work/'host';w.mkdir()
                self.assertFalse(r.host(root,ref,fake,g,"synthetic-sdk",w));self.assertEqual(calls,['E07-citation-compile'])
                altered=root/r.PRODUCT;original=altered.read_bytes();altered.write_bytes(original+b"\n")
                w2=work/'wrong';w2.mkdir()
                with self.assertRaisesRegex(RuntimeError,"exact prepared E07 citation helper"):r.host(root,ref,fake,g,"synthetic-sdk",w2)
                altered.write_bytes(original);self.assertEqual(calls,['E07-citation-compile'])
                fake.ok=True;w3=work/'success';w3.mkdir();self.assertTrue(r.host(root,ref,fake,g,"synthetic-sdk",w3))
                self.assertEqual(calls,['E07-citation-compile','E07-citation-compile','E07-citation-fixture'])
                # Prepared source and immutable fixture pinned separately.
                fixture=root/r.SOURCE/'CitationCharacterBoundaryTests.swift';before=fixture.read_bytes();fixture.write_bytes(before+b"\n")
                w4=work/'wrong-template';w4.mkdir()
                with self.assertRaises(RuntimeError):r.host(root,ref,fake,g,"synthetic-sdk",w4)
                fixture.write_bytes(before)
                self.assertEqual(calls,['E07-citation-compile','E07-citation-compile','E07-citation-fixture'])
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
                    extra.unlink();seen.append(36)
                    inter=rr.parent/"derived/Build/Intermediates.noindex"
                    for target,prefix in filelist.TARGETS:
                        folder=inter/(target+".build/Objects-normal/arm64");folder.mkdir(parents=True,exist_ok=True)
                        paths=[str((rr/n).resolve()) for n in prepared if n.startswith(prefix)]
                        if len(seen)==2 and target=="DuoReader":
                            paths=[p+".disabled" if p==str((rr/r.PRODUCT).resolve()) else p for p in paths]
                        (folder/"compiled.SwiftFileList").write_text("\n".join(paths)+"\n")
                first.compiler=compile_boundary
                base.app(root,ref,prior,old,follow,g,first,filelist)
                self.assertEqual(seen,[36])
                shutil.rmtree(root/"DuoReader.xcodeproj")
                for n in first.audit.EXPECTED:(root/n).unlink()
                first.compiler=compile_boundary
                with self.assertRaisesRegex(RuntimeError,"missing exact compiler input records"):
                    base.app(root,ref,prior,old,follow,g,first,filelist)
                self.assertEqual(seen,[36,36])
            finally:os.chdir(saved)
    def test_new_outcome_policy_and_app_report(self):
        r=load(HERE/"run.py","e07_citation_runner_policy")
        reports={target:{"required":count,"matchingFileSHA256":["a"*64]} for target,count in (("DuoReader",35),("DuoReaderUITests",1))}
        lines=["STRICT_SWIFT_FILELIST_EXACT_RECORDS OK "+json.dumps(reports)]
        for name,h in r.PLISTS.items():lines += ["GENERATED_PLIST "+name+" "+h]*2
        raw=("\n".join(lines)+"\n").encode()
        self.assertEqual(r.app_report(raw),reports)
        for bad in (raw.replace(b'"required": 35',b'"required": 36'),raw.replace(b'"required": 1',b'"required": 2'),raw+b"\n"+lines[0].encode(),raw.replace(r.PLISTS["Config/Reader.plist"].encode(),b"b"*64)):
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
if __name__=="__main__":unittest.main()
