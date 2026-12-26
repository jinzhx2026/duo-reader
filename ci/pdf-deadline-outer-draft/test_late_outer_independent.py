"""Independent outer late-publication and signal regressions (synthetic only)."""
import builtins
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,sys.argv.pop(1))
import outer as o
import test_outer as previous


class IndependentBoundaryTests(unittest.TestCase):
    def fixture(self):
        p=previous.OuterTests()
        self.addCleanup(p.doCleanups)
        root,folder,transfer,ok=p.fixture(setup=0,observed=100)
        p.outcome="pass"
        self.assertTrue(ok)
        timeline=o.load_helper(folder/"deadline.py").Plan(**o.PLAN).timeline(100)
        return p,root,folder,transfer,timeline

    def seal(self,p,root,folder,transfer,clock,flag=None):
        return o.seal(root,folder,transfer,"pass",previous.RUN,previous.COMMIT,
                      Path("/unused"),o.Cancel() if flag is None else flag,
                      clock=clock,pipeline=p.synthetic_pipe)

    def assert_no_publication(self,folder,transfer):
        for path in (transfer/"object.age",transfer/"private.pending.age",
                     folder/"prepared.json",folder/"transfer.json"):
            self.assertFalse(path.exists(),str(path))

    def test_both_durable_state_writes_cross_seal_cutoff(self):
        for basename in ("prepared.json","transfer.json"):
            with self.subTest(boundary=basename):
                p,root,folder,transfer,t=self.fixture()
                clock=[t.seal_end-o.PLAN["seal"]]
                write=o.write_json
                def delayed(path,obj):
                    write(path,obj)
                    if path.name==basename:clock[0]=t.seal_end+1
                with patch.object(o,"write_json",side_effect=delayed):
                    with self.assertRaisesRegex(RuntimeError,"seal cutoff"):
                        self.seal(p,root,folder,transfer,lambda:clock[0])
                self.assert_no_publication(folder,transfer)

    def test_rename_crosses_seal_or_upload_cutoff(self):
        for cutoff in ("seal","upload"):
            with self.subTest(cutoff=cutoff):
                p,root,folder,transfer,t=self.fixture()
                clock=[t.seal_end-o.PLAN["seal"]]
                rename=o.os.rename
                def delayed(a,b):
                    rename(a,b)
                    clock[0]=t.seal_end+1 if cutoff=="seal" else t.upload_end+1
                with patch.object(o.os,"rename",side_effect=delayed):
                    with self.assertRaises(RuntimeError):
                        self.seal(p,root,folder,transfer,lambda:clock[0])
                self.assert_no_publication(folder,transfer)

    def test_guard_output_write_then_elapsed_or_cancelled_fails_step(self):
        for mode in ("late","cancelled"):
            with self.subTest(mode=mode):
                p,root,folder,transfer,t=self.fixture()
                self.seal(p,root,folder,transfer,lambda:101)
                flag=o.Cancel();clock=[102];output=root/"step_output"
                class Delayed:
                    def __enter__(self):
                        self.f=builtins.open(output,"a");return self.f
                    def __exit__(self,*args):
                        self.f.close()
                        if mode=="late":clock[0]=t.upload_end
                        else:flag.request()
                with patch.object(o,"open",return_value=Delayed(),create=True):
                    with self.assertRaises(RuntimeError):
                        o.guard_output(folder,transfer,previous.RUN,previous.COMMIT,flag,output,
                                       clock=lambda:clock[0])
                # Output can exist despite failure. Workflow MUST require
                # guard outcome success and noncancelled, not value alone.
                self.assertEqual(output.read_text(),"allowed=true\n")

    def test_known_cancel_during_initial_boundary_write_blocks_native_and_later_seal(self):
        p,root,folder,transfer,t=self.fixture()
        other=root/"other_supervisor";flag=o.Cancel()
        base=o.write_json
        def delayed(path,obj):
            base(path,obj)
            if path.name=="boundary.json":flag.request()
        with patch.object(o,"write_json",side_effect=delayed):
            with self.assertRaisesRegex(RuntimeError,"cancellation"):
                o.init(other,previous.ROOT/"ci/native-deadline-draft/deadline.py",0,
                       previous.RUN,previous.COMMIT,clock=lambda:100,cancel=flag)
        self.assertTrue((other/"cancelled.json").is_file())
        helper=o.load_helper(other/"deadline.py")
        with self.assertRaisesRegex(RuntimeError,"prior cancellation"):
            o.read_boundary(other,helper,previous.RUN,previous.COMMIT,101)


if __name__=="__main__":unittest.main()
