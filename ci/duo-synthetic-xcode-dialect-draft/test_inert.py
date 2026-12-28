import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from dialect import APP, CAP, INTERMEDIATES, LAYOUT, SCOPE, build_argv, classify, paths
from bounded_local import capture, stable_regular

ROOT="/example-fixture"
DEV="/example-xcode/Contents/Developer"
S,D,_,CLANG=paths(ROOT,DEV)
P=f"{D}/{INTERMEDIATES}/{APP}-Simulated.xcent"
M=f"{D}/{LAYOUT}/{APP}/Probe"
DYLIB=M+".debug.dylib"
E=S+"/Probe.entitlements"
PACK=f"ProcessProductPackaging {E} {P}{SCOPE}\n    cd {S}\n    builtin-productPackagingUtility {E} -entitlements -format xml -o {P}\n"
END="\n** BUILD SUCCEEDED **\n"
def link(out,xcent=True):
    flags=f" -Xlinker -sectcreate -Xlinker __TEXT -Xlinker __entitlements -Xlinker {P}" if xcent else ""
    return f"Ld {out} normal{SCOPE}\n    cd {S}\n    {CLANG} -target arm64-apple-ios26.0-simulator{flags} -o {out}\n"
def check(s,**kw):
    args=dict(root=ROOT,developer=DEV,status=0,complete=True)
    args.update(kw)
    return classify(s.encode(),b"",**args)
def local(source,seconds=5):
    with TemporaryDirectory() as root:
        return capture((sys.executable,"-I","-B","-c",source),cwd=root,env={},seconds=seconds)

class Inert(unittest.TestCase):
    def test_main(self):
        self.assertEqual(check(PACK+link(M)+END),"SYNTHETIC-MAIN")
    def test_dylib(self):
        self.assertEqual(check(PACK+link(DYLIB)+link(M,False)+END),"SYNTHETIC-DEBUG-DYLIB")
    def test_wrong_path(self):
        for p in (P+"x",P.replace("/Derived","/Derived/../Derived"),P.replace("/Derived","/Other"),'"'+P+'"'):
            self.assertEqual(check(PACK+link(M).replace(P,p)+END),"UNBOUND")
    def test_duplicate_reordered(self):
        for v in (PACK*2+link(M),PACK+link(M)+link(DYLIB),link(M)+PACK):
            self.assertEqual(check(v+END),"UNBOUND")
    def test_link_shape(self):
        for v in (link(M).replace("arm64","x86_64"),link(M).replace("-target","@arg -target"),
                  link(M).replace("__entitlements","__unknown"),link(M).replace("'Probe' from","'Other' from"),
                  link(DYLIB).replace("-o "+DYLIB,"-o "+M)):
            self.assertEqual(check(PACK+v+END),"UNBOUND")
    def test_companion_and_orphan(self):
        f=link(M).replace(" -o ",f" -Xlinker -sectcreate -Xlinker __TEXT -Xlinker __ents_der -Xlinker {P}.der -o ")
        self.assertEqual(check(PACK+f+END),"SYNTHETIC-MAIN")
        self.assertEqual(check(PACK+f.replace(P+".der",P+".wrong")+END),"UNBOUND")
        self.assertEqual(check(PACK+f+f.splitlines()[-1]+"\n"+END),"UNBOUND")
    def test_complete_cap(self):
        v=PACK+link(M)+END
        for s in (v[:-1],v.replace("\n","\r\n"),v+" "*8193+"\n","\n"*CAP+v):
            self.assertEqual(check(s),"UNBOUND")
        self.assertEqual(check(v,complete=False),"UNBOUND")
        self.assertEqual(check(v,status=False),"UNBOUND")
    def test_command(self):
        a=build_argv(ROOT,DEV)
        self.assertEqual(a[-1],"build")
        for x in ("-quiet","test","build-for-testing","install","-allowProvisioningUpdates"):
            self.assertNotIn(x,a)
        for p in (ROOT+"/..",ROOT+"/.",ROOT+" x"):
            with self.assertRaises(ValueError):build_argv(p,DEV)
    def test_real_pipes(self):
        self.assertEqual(local("import os;os.write(1,b'a');os.write(2,b'b');raise SystemExit(4)"),("complete",4,b"a",b"b"))
    def test_each_pipe_cap(self):
        for n in (1,2):
            self.assertEqual(local(f"import os;os.write({n},b'x'*{CAP+1})"),("held",None,b"",b""))
    def test_direct_timeout_no_partial(self):
        self.assertEqual(local("import os,time;os.write(1,b'x');time.sleep(2)",.15),("held",None,b"",b""))
    def test_regular_modes_and_links(self):
        with TemporaryDirectory() as root:
            p=Path(root)/"safe"
            p.write_bytes(b"exact");p.chmod(0o600)
            d=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
            try:
                def test(n="safe",uid=os.getuid(),cap=5):
                    return stable_regular(d,n,uid=uid,cap=cap)
                self.assertEqual(test()[0][2],5)
                for a in (dict(uid=os.getuid()+1),dict(cap=4),dict(n="./safe")):
                    with self.assertRaises(ValueError):test(**a)
                (Path(root)/"alias").symlink_to("safe")
                with self.assertRaises(OSError):test("alias")
                twin=Path(root)/"twin";os.link(p,twin)
                with self.assertRaises(ValueError):test()
                twin.unlink();p.chmod(0o662)
                with self.assertRaises(ValueError):test()
                os.mkfifo(Path(root)/"fifo")
                with self.assertRaises(ValueError):test("fifo")
            finally:os.close(d)
