from pathlib import Path
import json
import os
import shutil
import subprocess as sp
import sys
import tempfile
import time
import unittest

HERE=Path(__file__).resolve().parent
ROOT=Path.cwd()
sys.path.insert(0,str(HERE))
import outer as o
import workflow_contract as w

RUN="12345";COMMIT="a"*40
AGE=ROOT.parent/"tools-local/age/age"

class OuterTests(unittest.TestCase):
    def fixture(self,*,setup=None,observed=None):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        root=Path(t.name);folder=root/"supervisor";transfer=root/"transfer";transfer.mkdir(mode=0o700)
        (root/"ci/d09").mkdir(parents=True)
        shutil.copyfile(ROOT/"ci/d09/seal.py",root/"ci/d09/seal.py")
        (root/"citation-proof").mkdir(mode=0o700)
        (root/"citation-proof/run.log").write_text("synthetic fixture only\n")
        actual=time.monotonic();setup=actual if setup is None else setup;observed=actual if observed is None else observed
        ok=o.init(folder,ROOT/"ci/native-deadline-draft/deadline.py",setup,RUN,COMMIT,clock=lambda:observed)
        return root,folder,transfer,ok

    def synthetic_pipe(self,left,right,end,stop,cancel,*,cwd,clock):
        self.assertEqual(left[2:5],["-B","ci/d09/seal.py",self.outcome])
        self.assertEqual(right[1:4],["--encrypt","--recipient",o.RECIPIENT])
        p=Path(right[-1]);p.write_bytes(o.HEADER+b"\nsynthetic ciphertext marker\n");p.chmod(0o600)

    def test_boundary_both_outcomes_and_exact_transfer(self):
        for result in ("pass","fail"):
            with self.subTest(result=result):
                root,folder,transfer,ok=self.fixture(setup=0,observed=100)
                self.assertTrue(ok);self.outcome=result
                digest=o.seal(root,folder,transfer,result,RUN,COMMIT,Path("/unused/test-age"),o.Cancel(),
                     clock=lambda:101,pipeline=self.synthetic_pipe)
                self.assertEqual(len(digest),64)
                self.assertTrue(o.guard(folder,transfer,RUN,COMMIT,o.Cancel(),clock=lambda:102))
                with self.assertRaises(RuntimeError):o.guard(folder,transfer,"999",COMMIT,o.Cancel(),clock=lambda:102)
                p=transfer/"object.age";p.write_bytes(p.read_bytes()+b"x")
                with self.assertRaises(RuntimeError):o.guard(folder,transfer,RUN,COMMIT,o.Cancel(),clock=lambda:102)

    def test_late_setup_cancel_and_insufficient_full_budgets(self):
        root,folder,transfer,ok=self.fixture(setup=0,observed=1201);self.assertFalse(ok)
        self.outcome="pass"
        with self.assertRaises(RuntimeError):o.seal(root,folder,transfer,"pass",RUN,COMMIT,Path("/unused"),o.Cancel(),
            clock=lambda:1202,pipeline=self.synthetic_pipe)
        self.assertFalse((transfer/"object.age").exists())
        root,folder,transfer,ok=self.fixture(setup=0,observed=100)
        flag=o.Cancel();flag.request()
        with self.assertRaises(RuntimeError):o.seal(root,folder,transfer,"pass",RUN,COMMIT,Path("/unused"),flag,
            clock=lambda:101,pipeline=self.synthetic_pipe)
        self.assertFalse((transfer/"object.age").exists())
        timeline=o.load_helper(folder/"deadline.py").Plan(**o.PLAN).timeline(100)
        with self.assertRaises(Exception):o.seal(root,folder,transfer,"pass",RUN,COMMIT,Path("/unused"),o.Cancel(),
            clock=lambda:timeline.seal_end-419,pipeline=self.synthetic_pipe)
        self.assertFalse((transfer/"object.age").exists())

    def test_late_or_cancelled_pipeline_not_published(self):
        for cancelled in (False,True):
            root,folder,transfer,_=self.fixture(setup=0,observed=100)
            clock=[101.];flag=o.Cancel();self.outcome="pass"
            def pipe(*args,**kw):
                self.synthetic_pipe(*args,**kw)
                if cancelled:flag.request()
                else:clock[0]+=421
            with self.assertRaises(RuntimeError):o.seal(root,folder,transfer,"pass",RUN,COMMIT,Path("/unused"),flag,
                 clock=lambda:clock[0],pipeline=pipe)
            self.assertFalse((transfer/"object.age").exists())
            self.assertFalse((transfer/"private.pending.age").exists())

    def test_transfer_guard_rejects_late_or_known_cancel(self):
        root,folder,transfer,_=self.fixture(setup=0,observed=100);self.outcome="pass"
        o.seal(root,folder,transfer,"pass",RUN,COMMIT,Path("/unused"),o.Cancel(),clock=lambda:101,pipeline=self.synthetic_pipe)
        t=o.load_helper(folder/"deadline.py").Plan(**o.PLAN).timeline(100)
        with self.assertRaises(RuntimeError):o.guard(folder,transfer,RUN,COMMIT,o.Cancel(),clock=lambda:t.upload_end-179)
        flag=o.Cancel();flag.request()
        with self.assertRaises(RuntimeError):o.guard(folder,transfer,RUN,COMMIT,flag,clock=lambda:102)

    def test_direct_child_timeout_and_failure(self):
        with tempfile.TemporaryDirectory() as d:
            cwd=Path(d)
            left=[sys.executable,"-c","import time;time.sleep(30)"]
            right=[sys.executable,"-c","import sys;sys.stdin.buffer.read()"]
            now=time.monotonic()
            with self.assertRaises(RuntimeError):o.pipe_owned(left,right,now+.15,now+8,o.Cancel(),cwd=cwd)
            now=time.monotonic()
            with self.assertRaises(RuntimeError):o.pipe_owned([sys.executable,"-c","raise SystemExit(1)"],right,
                now+2,now+8,o.Cancel(),cwd=cwd)

    @unittest.skipUnless(AGE.is_file(),"local authorized age binary unavailable")
    def test_real_allowlist_age_pipeline_synthetic_failure_receipt(self):
        self.assertEqual(sp.check_output([str(AGE),"--version"]).strip(),b"v1.3.1")
        root,folder,transfer,_=self.fixture()
        old=os.umask(0o077)
        try:
            digest=o.seal(root,folder,transfer,"fail",RUN,COMMIT,AGE.resolve(),o.Cancel())
            self.assertEqual(len(digest),64)
            self.assertTrue(o.guard(folder,transfer,RUN,COMMIT,o.Cancel()))
            self.assertEqual((transfer/"object.age").read_bytes()[:len(o.HEADER)],o.HEADER)
            self.assertFalse((transfer/"private.pending.age").exists())
        finally:os.umask(old)

    @unittest.skipUnless(AGE.is_file(),"local authorized age binary unavailable")
    def test_real_allowlist_empty_proof_does_not_fabricate_receipt(self):
        root,folder,transfer,_=self.fixture()
        (root/"citation-proof/run.log").unlink()
        old=os.umask(0o077)
        try:
            with self.assertRaises(RuntimeError):
                o.seal(root,folder,transfer,"fail",RUN,COMMIT,AGE.resolve(),o.Cancel())
            self.assertFalse((transfer/"object.age").exists())
            self.assertFalse((transfer/"private.pending.age").exists())
            self.assertFalse((folder/"transfer.json").exists())
        finally:os.umask(old)

    def test_boundary_and_transfer_duplicate_json_rejected(self):
        root,folder,transfer,_=self.fixture(setup=0,observed=100)
        p=folder/"boundary.json";raw=p.read_text()
        p.write_text(raw.replace('"setup_ok": true','"setup_ok": false, "setup_ok": true'))
        self.outcome="pass"
        with self.assertRaises(RuntimeError):o.seal(root,folder,transfer,"pass",RUN,COMMIT,Path("/unused"),
            o.Cancel(),clock=lambda:101,pipeline=self.synthetic_pipe)
        p.write_text(raw)
        o.seal(root,folder,transfer,"pass",RUN,COMMIT,Path("/unused"),o.Cancel(),clock=lambda:101,pipeline=self.synthetic_pipe)
        p=folder/"transfer.json";p.write_text(p.read_text().replace('"result": "pass"','"result": "fail", "result": "pass"'))
        with self.assertRaises(RuntimeError):o.guard(folder,transfer,RUN,COMMIT,o.Cancel(),clock=lambda:102)

    def test_source_only_workflow_action_fence(self):
        import yaml
        raw=(ROOT/".github/workflows/duo-pdf-dual-picker-preflight-d09.yml").read_bytes()
        out=w.transform(ROOT,raw,o.sha((HERE/"outer.py").read_bytes()))
        y=yaml.safe_load(out)
        job=y["jobs"]["verify"];self.assertEqual(job["timeout-minutes"],180)
        script=job["steps"][0]["run"]
        self.assertIn("outer.py init --setup",script)
        self.assertIn("outer.py seal --result",script)
        self.assertNotIn("python3 -I -B ci/d09/seal.py",script)
        self.assertEqual(script.count("coordinator.py run-disposable"),1)
        self.assertEqual(script.count("evidence.py 3>&-"),1)
        sp.run(["bash","-n"],input=script.encode(),check=True)
        g,upload=job["steps"][1:3]
        self.assertEqual(g["id"],"transfer_admit");self.assertEqual(g["timeout-minutes"],1)
        self.assertIn("!cancelled()",g["if"]);sp.run(["bash","-n"],input=g["run"].encode(),check=True)
        self.assertEqual(upload["timeout-minutes"],3)
        self.assertIn("!cancelled()",upload["if"]);self.assertIn("outputs.allowed == 'true'",upload["if"])
        self.assertEqual(upload["with"]["path"],"${{ runner.temp }}/d09-transfer/object.age")
        self.assertEqual(upload["with"]["retention-days"],1)
        self.assertEqual(upload["with"]["compression-level"],0)
        self.assertEqual(job["steps"][-1]["run"],'test ! -e "$RUNNER_TEMP/d09-failed"')
        old=yaml.safe_load(raw);self.assertEqual(old["on"],y["on"]) # not an activation
        self.assertEqual(old["jobs"]["verify"]["if"],job["if"])

if __name__=="__main__":unittest.main()
