"""Actual exact source extraction and mocked host-only invocation; no Mac."""
import contextlib,importlib.util,io,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=120)
def module():
    spec=importlib.util.spec_from_file_location("e06_dependency_repair",HERE/"run.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r);return r
class Tests(unittest.TestCase):
    def test_exact_actual_extraction_and_source_only(self):
        r=module()
        with tempfile.TemporaryDirectory() as td:
            top=Path(td).resolve();root=top/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git(root,"checkout","-q","--detach",REF)
            previous=Path.cwd();os.chdir(root)
            try:
                before=git(root,"status","--porcelain","--untracked-files=all")
                loaded=r.load(root,REF);prior,_,_,_,_,_,_,extractor,inputs,expected=loaded
                self.assertEqual(len(expected),8);self.assertEqual(expected,{**prior.EXTRACTS,"ReaderLayout.swift":r.LAYOUT_SHA})
                self.assertEqual(inputs,{**extractor.PINS,r.LAYOUT:r.LAYOUT_SHA})
                out=top/"extract";r.extract(root,REF,out,loaded)
                self.assertEqual({p.name:r.sha(p.read_bytes()) for p in out.iterdir()},expected)
                self.assertNotEqual(r.sha((root/r.LAYOUT).read_bytes()),expected["ReaderLayout.swift"])
                self.assertIn("struct ReaderLayout: Equatable",(out/"ReaderLayout.swift").read_text())
                self.assertIn("struct TurnPickup",(out/"ReaderLayout.swift").read_text())
                self.assertEqual(loaded[4]["zipfoundation"],prior.ZIP)
                f=r.make_fixtures(root,top,loaded);prior.verify_fixtures(f,loaded[4])
                with self.assertRaises(RuntimeError):r.extract(root,REF,out,loaded)
                p=out/"ReaderLayout.swift";raw=p.read_bytes();p.unlink()
                with self.assertRaises(RuntimeError):r.verify_extract(out,expected)
                p.write_bytes(raw+b"\n")
                with self.assertRaises(RuntimeError):r.verify_extract(out,expected)
                p.write_bytes(raw);extra=out/"Extra.swift";extra.write_text("bad")
                with self.assertRaises(RuntimeError):r.verify_extract(out,expected)
                extra.unlink();r.verify_extract(out,expected)
                # Refuse a formal or dirty layout even if exact previous extracts remain.
                formal=root/r.LAYOUT;data=formal.read_bytes();formal.write_bytes(raw)
                with self.assertRaises(RuntimeError):r.load(root,REF)
                formal.write_bytes(data)
                self.assertEqual(before,git(root,"status","--porcelain","--untracked-files=all"))
            finally:os.chdir(previous)
    def test_zip_pinned_regular_source_boundary(self):
        r=module()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();git(root,"init","-q");folder=root/"Sources/ZIPFoundation";folder.mkdir(parents=True)
            p=folder/"A.swift";p.write_text("struct A {}\n");git(root,"add","--all");git(root,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic ZIP boundary")
            ref=git(root,"rev-parse","HEAD").decode().strip()
            self.assertEqual(r.zip_sources(root,ref),[p])
            p.write_text("struct B {}\n")
            with self.assertRaises(RuntimeError):r.zip_sources(root,ref)
            p.write_text("struct A {}\n");e=folder/"Extra.swift";e.write_text("unexpected")
            with self.assertRaises(RuntimeError):r.zip_sources(root,ref)
            e.unlink()
            with self.assertRaises(RuntimeError):r.zip_sources(root,"0"*40)
    def test_exact_host_only_sequence_and_failure(self):
        r=module();previous=Path.cwd();os.chdir(REPO)
        try:
            actual=r.load(REPO,REF)
            prior,_,toolchain,follow,m,g,first,extractor,inputs,expected=actual
            with tempfile.TemporaryDirectory() as td:
                top=Path(td).resolve();actual_out=top/"actual-extract";r.extract(REPO,REF,actual_out,actual)
                original_extract=r.extract
                def copy_extract(root,ref,out,loaded):shutil.copytree(actual_out,out)
                r.extract=copy_extract
                r.zip_sources=lambda zipdir,commit:[zipdir/"Sources/ZIPFoundation/Synthetic.swift"]
                class G:
                    def git(self,root,*a):
                        self.assertion.assertEqual(a,("rev-parse","FETCH_HEAD"))
                        return prior.ZIP["commit"].encode()
                fakeg=G();fakeg.assertion=self
                for stop in ("ZIP-module","E06-dependency-repair-compile",None):
                    calls=[]
                    class Phase:
                        def phase(self,root,work,label,cmd,*args):
                            calls.append((label,cmd,args))
                            if label=="E06-fixture-bytes":sp.run([str(v) for v in cmd],cwd=root,check=True,timeout=60)
                            return label!=stop
                    work=top/("pass" if stop is None else stop);work.mkdir()
                    loaded=(prior,Phase(),toolchain,follow,m,fakeg,first,extractor,inputs,expected)
                    self.assertEqual(r.host(REPO,REF,loaded,"sdk",work),stop is None)
                    wanted=["E06-fixture-bytes","ZIP-source-init","ZIP-source-fetch","ZIP-source-checkout","ZIP-module","E06-dependency-repair-compile","E06-dependency-repair-fixture"]
                    if stop:wanted=wanted[:wanted.index(stop)+1]
                    self.assertEqual([v[0] for v in calls],wanted)
                    if "E06-dependency-repair-compile" in wanted:
                        cmd=calls[wanted.index("E06-dependency-repair-compile")][1]
                        self.assertEqual({str(x) for x in cmd if str(x).endswith(".swift")},
                            {str(work/"extract"/n) for n in expected}|{str(REPO/r.SOURCE/"ChapterSnapshotChecks.swift")})
                        self.assertEqual(cmd[:6],["xcrun","--sdk","macosx","swiftc","-swift-version","5"])
                        self.assertIn(str(work/"extract"/"ReaderLayout.swift"),[str(x) for x in cmd])
                    if stop is None:self.assertEqual(calls[-1][2],(120,r.HOST_MARKER))
                r.extract=original_extract
                # The public aggregate never launches strict app, any other
                # host or simulator even when this host fails.
                class Toolchain:
                    def toolchain(self,*a):return "sdk"
                loaded=(prior,None,Toolchain(),follow,m,g,first,extractor,inputs,expected)
                for success in (False,True):
                    called=[]
                    def host(*args):called.append("sole corrected E06");return success
                    r.host=host
                    with contextlib.redirect_stdout(io.StringIO()) as output:
                        if success:r.execute(REPO,REF,loaded)
                        else:
                            with self.assertRaises(RuntimeError):r.execute(REPO,REF,loaded)
                    self.assertEqual(called,["sole corrected E06"])
                    self.assertEqual(r.MARKER in output.getvalue(),success)
        finally:os.chdir(previous)
if __name__=="__main__":unittest.main()
