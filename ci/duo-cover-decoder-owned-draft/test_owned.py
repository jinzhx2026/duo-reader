"""Actual harmless direct children, synthetic guards; no Apple command."""
import os
import pathlib
import signal
import struct
import subprocess as sp
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import owned as o
REPO=pathlib.Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
    def run_local(self,body,*,timeout=1,cap=1024,deadline=None):
        with tempfile.TemporaryDirectory() as d:
            return o._run([sys.executable,"-u","-c",body],d,dict(os.environ),
                          timeout=timeout,stage_deadline=deadline or time.monotonic()+timeout+o.REAP+2,
                          stdout_cap=cap,stderr_cap=cap)
    def test_actual_local_child_complete_both_streams(self):
        self.assertEqual(self.run_local("import sys;print('ready');print('err',file=sys.stderr)"),(b"ready\n",b"err\n"))
    def test_actual_local_child_nonzero(self):
        with self.assertRaisesRegex(o.OwnedError,"unsuccessful"):self.run_local("raise SystemExit(3)")
    def test_actual_local_child_output_bound_direct_reap(self):
        seen=[]
        # Patch local factory without changing isinstance/type identity: watch via
        # actual reap call instead, direct handle captured and all children settled.
        reap=o._owned_reap
        def observed(child):
            result=reap(child);seen.append((result,child.returncode));return result
        with patch.object(o,"_owned_reap",side_effect=observed),self.assertRaisesRegex(o.OwnedError,"output bound"):
            self.run_local("import time;print('x'*4096);time.sleep(30)",cap=64)
        self.assertEqual(seen,[(True,-signal.SIGKILL)])
    def test_actual_local_child_timeout_direct_reap(self):
        seen=[];reap=o._owned_reap
        def observed(child):
            result=reap(child);seen.append((result,child.returncode));return result
        with patch.object(o,"_owned_reap",side_effect=observed),self.assertRaisesRegex(o.OwnedError,"timeout"):
            self.run_local("import time;time.sleep(30)",timeout=.05)
        self.assertEqual(seen,[(True,-signal.SIGKILL)])
    def test_insufficient_command_reap_reserve_no_spawn(self):
        with patch.object(o.sp,"Popen") as p,self.assertRaisesRegex(o.OwnedError,"reserve"):
            self.run_local("pass",deadline=time.monotonic()+1)
        p.assert_not_called()
    def test_mocked_unreaped_and_already_exited(self):
        class Fake:
            def __init__(self,rc=None):self.rc=rc;self.killed=False
            def poll(self):return self.rc
            def kill(self):self.killed=True
            def wait(self,*,timeout):
                self.assert_limit=timeout;raise sp.TimeoutExpired("fake",timeout)
        p=Fake()
        with patch.object(o.sp,"Popen",Fake):
            self.assertFalse(o._owned_reap(p));self.assertTrue(p.killed)
            self.assertEqual(p.assert_limit,2)
            q=Fake(0);self.assertTrue(o._owned_reap(q));self.assertFalse(q.killed)
            with self.assertRaises(o.OwnedError):o._owned_reap(123)
    def test_exact_frozen_sources_and_synthetic_absolute_reserve(self):
        a=o.load_adapter(REPO);self.assertEqual(a.POST_SHA,"32bf462d990bc99b35f5cc7ba0736eb409753dc0d60308fa5dca24156c6b53a8")
        b=o.load(REPO,o.BUDGET,o.BUDGET_SHA)
        with self.assertRaisesRegex(o.OwnedError,"unproved"):o.Envelope.reviewed(REPO,0,7200,dict(b.STAGES))
        # Hypothetical stage costs only; current actual budget remains blocked.
        bounds={k:(v if v is not None else 600) for k,v in b.STAGES.items()}
        env=o.Envelope.reviewed(REPO,100,7300,bounds)
        for phase in ("prepare-source-build-decoder","original-decode-replay"):
            names=list(bounds);i=names.index(phase);tail=sum(list(bounds.values())[i:])
            self.assertEqual(env.admit(phase,7300-tail),7300-tail+bounds[phase])
            with self.assertRaisesRegex(o.OwnedError,"reserve"):env.admit(phase,7300-tail+0.001)
        for n in ("ownership","cleanup"):
            bad=dict(bounds);bad[n]-=1
            with self.assertRaises(o.OwnedError):o.Envelope.reviewed(REPO,100,7300,bad)
        for n in ("seal","transfer-and-finalize"):
            bad=dict(bounds);bad[n]=None
            with self.assertRaises(o.OwnedError):o.Envelope.reviewed(REPO,100,7300,bad)
        forged=o.Envelope(0,7200,(("prepare-source-build-decoder",999),))
        with self.assertRaises(o.OwnedError):o._checked_envelope(REPO,forged)
    def test_synthetic_build_binding_and_decode_refusal_before_child(self):
        # Source-wiring test only, no native executable or receipt. The fake
        # compiler shim writes an inert Mach-O header to test identity gates.
        bank=o.load(REPO,o.BUDGET,o.BUDGET_SHA)
        bounds={k:(v if v is not None else 600) for k,v in bank.STAGES.items()}
        now=time.monotonic();env=o.Envelope.reviewed(REPO,now,now+7200,bounds)
        fake_compiler=dict(path="/synthetic/compiler",sha256="1"*64,bytes=32)
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);work=root/"build";work.mkdir(mode=0o700)
            proof=root/"citation-proof";proof.mkdir(mode=0o700)
            original=proof/"02-book.mp4";original.write_bytes(b"not a native original")
            def compile_stub(argv,cwd,env,**kw):
                self.assertEqual(argv,[str(o.COMPILER),"-O",str(work/"cover_decode.swift"),"-o",str(work/"cover_decode")])
                self.assertEqual(kw["timeout"],300)
                binary=work/"cover_decode"
                binary.write_bytes(struct.pack("<IIIIIIII",0xfeedfacf,o.CPU_ARM64,0,2,0,0,0,0))
                binary.chmod(0o700)
                return b"",b""
            with patch.object(o,"compiler_identity",return_value=fake_compiler),patch.object(o,"_run",side_effect=compile_stub):
                binding=o.build(REPO,work,env,o.TOOLCHAIN)
            self.assertEqual(binding["sourceSHA"],"32bf462d990bc99b35f5cc7ba0736eb409753dc0d60308fa5dca24156c6b53a8")
            with patch.object(o,"compiler_identity",return_value=fake_compiler),patch.object(o,"_run") as no_child:
                with self.assertRaisesRegex(o.OwnedError,"cleanup"):
                    o.decode(REPO,work,proof,env,o.TOOLCHAIN,binding,"0"*64,cleanup_checked=False)
                with self.assertRaisesRegex(o.OwnedError,"recorded original"):
                    o.decode(REPO,work,proof,env,o.TOOLCHAIN,binding,"0"*64,cleanup_checked=True)
                binary=work/"cover_decode";binary.write_bytes(binary.read_bytes()+b"x")
                with self.assertRaisesRegex(o.OwnedError,"binding drift"):
                    o.decode(REPO,work,proof,env,o.TOOLCHAIN,binding,o.sha(original.read_bytes()),cleanup_checked=True)
                no_child.assert_not_called()
    def test_macho_architecture(self):
        def h(cpu=o.CPU_ARM64,kind=2):return struct.pack("<IIIIIIII",0xfeedfacf,cpu,0,kind,0,0,0,0)
        self.assertTrue(o.arm64(h(),thin=True));self.assertFalse(o.arm64(h(0x01000007),thin=True));self.assertFalse(o.arm64(h(kind=6),thin=True))
        fat=struct.pack(">IIIIIII",0xcafebabe,1,o.CPU_ARM64,0,28,32,0)+h()
        self.assertTrue(o.arm64(fat,thin=False));self.assertFalse(o.arm64(fat,thin=True));self.assertFalse(o.arm64(fat[:-1],thin=False))
    def test_toolchain_exact_and_no_apple_run(self):
        self.assertEqual(o._toolchain(o.TOOLCHAIN),o.sha(o.TOOLCHAIN))
        with self.assertRaises(o.OwnedError):o._toolchain(b"Xcode 27.2")
        with patch.object(o.platform,"system",return_value="Linux"),self.assertRaisesRegex(o.OwnedError,"native host"):
            o.compiler_identity()
if __name__=="__main__":unittest.main()
