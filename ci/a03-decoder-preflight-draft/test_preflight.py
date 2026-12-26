"""Exact actual preparation and synthetic compiler/decoder binding, no native."""
import importlib.util,json,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("a03_preflight",HERE/"preflight.py")
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
REPO=Path(sys.argv.pop(1)).resolve()
PARENT="b3ad938dc1978f110277209fa1833790e3e6681b"
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.folder=Path(self.tmp.name)
        self.repo=self.folder/"repo"
        sp.run(["git","clone","--shared","--no-checkout",str(REPO),str(self.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        sp.run(["git","-C",str(self.repo),"checkout","--detach",PARENT],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        self.d=p.helper(self.repo)
    def tearDown(self):self.tmp.cleanup()
    def prepared(self):
        sp.run([sys.executable,"-I","-B",str(p.CAPTURE),"prepare"],cwd=self.repo,check=True,stdout=sp.DEVNULL)
        out=self.repo/"citation-proof";out.mkdir(mode=0o700)
        (out/"toolchain.txt").write_text("\n".join(self.d.TOOLCHAIN_LINES)+"\n")
        self.assertEqual(p.sha((self.repo/self.d.SOURCE).read_bytes()),p.SOURCE_SHA)
        bound=self.folder/"bound";bound.mkdir(mode=0o700)
        return out,bound
    def test_exact_transform(self):
        raw=(self.repo/p.RUNNER).read_bytes();data=p.transform(raw);s=data.decode()
        sp.run(["bash","-n"],input=data,check=True)
        self.assertEqual(p.sha(data),p.RUNNER_POST)
        self.assertLess(s.index("/preflight.py compile"),s.index("PHONE_UDID=$("))
        self.assertLess(s.index('record "$mode"'),s.index("/preflight.py decode"))
        self.assertLess(s.rindex('cleanup "$PHONE_UDID"'),s.index("/preflight.py verify-log"))
        self.assertLess(s.index("/preflight.py verify-log"),s.index('gate "$mode"'))
        self.assertEqual(s.count('gate "$mode"'),1)
        self.assertEqual(s.count("ab.boot_device"),1)
        self.assertNotIn("swiftc",s)
        with self.assertRaises(RuntimeError):p.transform(raw+b"\n")
    def test_exact_source_compiler_execution_and_log_binding(self):
        out,bound=self.prepared();calls=[]
        def compiler(cmd,root,timeout):
            calls.append((cmd,root,timeout));binary=Path(cmd[-1]);binary.write_bytes(b"synthetic fixture executable identity");binary.chmod(0o700)
        rec=self.d.compile_decoder(self.repo,bound,compiler)
        self.assertEqual(calls,[(['xcrun','swiftc','-O','ci/phone_decode.swift','-o',str(bound/'decode')],self.repo,300)])
        def execute(cmd,**kwargs):
            self.assertEqual(cmd,[str(bound/"decode")]);self.assertEqual(kwargs["timeout"],420)
            kwargs["stdout"].write(b"synthetic decoder fixture text\n")
        self.d.decode_originals(self.repo,bound,execute)
        val=json.dumps(rec,sort_keys=True)
        lines=["A03_CAPTURE_EXPERIMENT "+p.EXPERIMENT,"D09 DECODER_PREFLIGHT_BEGIN","D09 DECODER_PREFLIGHT_OK "+val,"A03_CREATED {}","A03_BOOT {}","A03_CAPTURE_CASE "+p.CASE]
        lines.extend("A03_CAPTURE_ARM "+clip+" "+phase+" 1.0" for clip in ("01-ltr","02-rtl") for phase in ("start","end"))
        lines.extend(["D09 PREFLIGHT_DECODER_EXECUTED "+val,"A03_CLEANUP {}"])
        log=out/"run.log"
        def verify(rows):
            log.write_text("\n".join(rows)+"\n");p.verify_log(self.repo,self.d,bound)
        verify(lines)
        negatives=[lines[1:],lines+[lines[2]],lines[:3]+[lines[6]]+lines[3:6]+lines[7:],
                   lines[:2]+[lines[3],lines[2]]+lines[4:],lines[:-2]+[lines[-1],lines[-2]],
                   [x.replace(rec["binary_sha256"],"0"*64) if x.startswith("D09 PREFLIGHT_DECODER_EXECUTED") else x for x in lines],
                   lines+["A03 ORIGINAL SAMPLE GATE OK {}"]]
        for bad in negatives:
            with self.subTest(rows=bad),self.assertRaises(RuntimeError):verify(bad)
        (bound/"decode").write_bytes(b"tampered")
        with self.assertRaises(RuntimeError):verify(lines)
    def test_wrong_source_and_toolchain_fail_before_compiler(self):
        out,bound=self.prepared()
        source=self.repo/self.d.SOURCE;raw=source.read_bytes();source.write_bytes(raw+b"\n")
        def never(*a):raise AssertionError("compiler called on invalid input")
        with self.assertRaises(RuntimeError):self.d.compile_decoder(self.repo,bound,never)
        source.write_bytes(raw);(out/"toolchain.txt").write_text("wrong")
        with self.assertRaises(RuntimeError):self.d.compile_decoder(self.repo,bound,never)
if __name__=="__main__":unittest.main()
