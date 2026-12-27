"""Exact A05 same36 source and independent new host/strict-app outcome gates; no Swift run."""
import contextlib,importlib.util,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE="a85cd87f08fc307311276a97049c892d3ae426cd"
DIR="ci/a05-system-restore-36-compile-draft"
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
                r=load(dest/"run.py","a05_runner");base,prior,old,follow,m,finalmap,g,first,filelist=r.load(root,ref)
                self.assertEqual(len(finalmap),36);self.assertEqual(r.mapsha(finalmap),r.NEW_MAP)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),36)
                self.assertEqual(finalmap[r.PRODUCT],r.POST);self.assertEqual(finalmap[r.LAYOUT],r.LAYOUT_SHA)
                calls=[]
                class FakeHost:
                    def phase(self,rr,ww,label,cmd,*args):
                        calls.append(label);self.test.assertIn("swiftc",cmd)
                        self.test.assertEqual(r.sha((ww/'A05Fixture.swift').read_bytes()),r.HOST_SHA);self.test.assertEqual(r.sha((ww/'ReaderLayout.swift').read_bytes()),r.LAYOUT_SHA)
                        return False
                fake=FakeHost();fake.test=self
                w=work/'host';w.mkdir()
                self.assertFalse(r.host(root,ref,fake,g,"synthetic-sdk",w));self.assertEqual(calls,['A05-restore-compile'])
                altered=root/r.PRODUCT;original=altered.read_bytes();altered.write_bytes(original+b"\n")
                w2=work/'wrong';w2.mkdir()
                with self.assertRaisesRegex(RuntimeError,"exact prepared A05 host input"):r.host(root,ref,fake,g,"synthetic-sdk",w2)
                altered.write_bytes(original);self.assertEqual(calls,['A05-restore-compile'])
                class SimulatedSuccess:
                    def phase(self,rr,ww,label,cmd,*args):
                        calls.append(label)
                        if label=='A05-restore-compile':
                            self.test.assertIn("swiftc",cmd)
                            self.test.assertEqual(r.sha((ww/'A05Fixture.swift').read_bytes()),r.HOST_SHA)
                            self.test.assertEqual(r.sha((ww/'ReaderLayout.swift').read_bytes()),r.LAYOUT_SHA)
                        else:
                            self.test.assertEqual(label,'A05-restore-fixture')
                            (ww/(label+'.log')).write_text(self.marker+"\n")
                        return True
                for marker,expect in ((r.HOST_MARKER,True),("wrong",False),(r.HOST_MARKER+"\n"+r.HOST_MARKER,False)):
                    h=SimulatedSuccess();h.marker=marker;h.test=self
                    ww=Path(tempfile.mkdtemp(dir=work));calls.clear()
                    self.assertEqual(r.host(root,ref,h,g,"synthetic-sdk",ww),expect)
                    self.assertEqual(calls,['A05-restore-compile','A05-restore-fixture'])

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
        r=load(HERE/"run.py","a05_runner_policy")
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
