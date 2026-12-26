from pathlib import Path
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
ROOT=Path.cwd()
sys.path.insert(0,str(HERE))
import coordinator as c
import stage
UUID="A067D601-F6FD-426C-9832-0BAEC78CDC2A"

class CoordinatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a,cls.old=c.modules(ROOT)
        cls.d=cls.old.helper(ROOT)

    def fixture(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        root=Path(t.name)
        target=root/self.a.HELPER;target.parent.mkdir(parents=True);shutil.copyfile(ROOT/self.a.HELPER,target)
        folder=root/"ledger";folder.mkdir(mode=0o700);ledger=folder/"phase.jsonl"
        stage.access(root,self.a,ledger,"init","0",clock=lambda:100)
        for phase in self.a.PHASES[:-1]:
            stage.access(root,self.a,ledger,"admit",phase,clock=lambda:101)
            if phase=="create":stage.access(root,self.a,ledger,"register",UUID,clock=lambda:101)
        stage.access(root,self.a,ledger,"cleanup",UUID,clock=lambda:102)
        proof=root/"citation-proof";proof.mkdir(mode=0o700)
        (proof/"phone.json").write_text(json.dumps(dict(udid=UUID,case=c.CASE,runtime=c.RUNTIME)))
        (proof/"run.log").write_text('D09_CLEANUP {"cleanupConfirmed":true}\n')
        (proof/"run.log").chmod(0o600)
        return root,ledger

    def test_native_success_exact_absence_and_strict_once(self):
        root,ledger=self.fixture();calls=[]
        self.assertTrue(c.finish(root,self.a,self.d,ledger,True,now=lambda:103,
            query=lambda:{"devices":{c.RUNTIME:[]}},strict=lambda r:calls.append(r)))
        self.assertEqual(calls,[root])
        log=(root/c.LOG).read_text()
        self.assertEqual(log.count("D09 PDF_DEADLINE_COOPERATIVE_OK "),1)
        self.assertEqual(log.count("D09 PDF_DEADLINE_LEDGER "),1)
        self.assertEqual(log.count("D09 PDF_DEADLINE_INDEPENDENT_ABSENCE_CONFIRMED"),1)
        with self.assertRaises(RuntimeError):c.finish(root,self.a,self.d,ledger,True,now=lambda:104,
            query=lambda:{"devices":{c.RUNTIME:[]}},strict=lambda r:calls.append(r))
        self.assertEqual(calls,[root])

    def test_no_strict_on_failed_native_wrong_identity_or_missing_absence(self):
        for failure in ("native","present","runtime","receipt","cleanup"):
            with self.subTest(failure=failure):
                root,ledger=self.fixture();calls=[]
                q={"devices":{c.RUNTIME:[]}}
                if failure=="present":q={"devices":{c.RUNTIME:[{"udid":UUID}]}}
                if failure=="runtime":q={"devices":{}}
                if failure=="receipt":(root/"citation-proof/phone.json").write_text(json.dumps(dict(udid="B"+UUID[1:],case=c.CASE,runtime=c.RUNTIME)))
                if failure=="cleanup":(root/c.LOG).write_text('D09_CLEANUP {"cleanupConfirmed":false}\n')
                with self.assertRaises(RuntimeError):c.finish(root,self.a,self.d,ledger,failure!="native",now=lambda:103,
                    query=lambda:q,strict=lambda r:calls.append(r))
                self.assertEqual(calls,[])
                self.assertNotIn("D09 PDF_DEADLINE_COOPERATIVE_OK",(root/c.LOG).read_text())

    def test_nonblocking_lock_and_stale_after_append(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);p=folder/"ledger";a=self.a
            stage.access(ROOT,a,p,"init","0",clock=lambda:100)
            with p.open("rb+") as f:
                fcntl.flock(f,fcntl.LOCK_EX)
                with self.assertRaises(BlockingIOError):stage.access(ROOT,a,p,"admit","prepare",clock=lambda:101)
            timeline=a.helper(ROOT).Plan(**a.PLAN).timeline(100)
            start=timeline.active_end-a.ALLOWANCES["prepare"]
            values=iter((start,start+1))
            with self.assertRaisesRegex(RuntimeError,"allowance lost"):
                stage.access(ROOT,a,p,"admit","prepare",clock=lambda:next(values))
            # An admitted ledger attempt is not a launched phase; caller
            # must honor nonzero exit, so strict cannot be reached.
            rows=[json.loads(line) for line in p.read_text().splitlines()]
            self.assertEqual(rows[-1]["kind"],"admitted")
            self.assertEqual(a.replay(ROOT,rows)[1],1)

    def test_exact_runner_cleanup_first_same_waits(self):
        raw=self.old.transform_runner((ROOT/self.old.RUNNER).read_bytes(),ROOT,True)
        out=stage.transform(raw,self.a)
        self.assertEqual(c.sha(out),c.DERIVED)
        subprocess.run(["bash","-n"],input=out,check=True)
        body=out.decode()
        self.assertGreater(body.index(stage.DRAFT+' cleanup "$PHONE_UDID"'),body.index("<<'CLEAN_D09'"))
        self.assertLess(body.index("trap cleanup EXIT"),body.index(stage.DRAFT+" register"))
        self.assertEqual(body.count(stage.DRAFT+" admit record"),1)
        stripped="".join(line for line in body.splitlines(True) if stage.DRAFT not in line)
        self.assertEqual(stripped.encode(),raw)
        with self.assertRaises(RuntimeError):stage.transform(raw+b"\n",self.a)

    def test_workflow_fragment_no_seal_or_old_trigger_change(self):
        import workflow_contract as w
        raw=(ROOT/".github/workflows/duo-pdf-dual-picker-preflight-d09.yml").read_bytes()
        out=w.transform(raw).decode()
        self.assertIn("timeout-minutes: 180",out)
        self.assertIn('D09_PDF_SETUP_MONOTONIC="$setup_start"',out)
        self.assertEqual(out.count("coordinator.py run-disposable"),1)
        self.assertEqual(out.count("evidence.py 3>&-"),1)
        self.assertEqual(out.split("phase=SEAL",1)[1],raw.decode().split("phase=SEAL",1)[1])
        # Verify script syntax, not execute or generate a live workflow.
        import yaml
        y=yaml.safe_load(out)
        subprocess.run(["bash","-n"],input=y["jobs"]["verify"]["steps"][0]["run"].encode(),check=True)
        for script in ("coordinator.py","stage.py"):
            p=subprocess.run([sys.executable,"-I","-B",str(HERE/script),"--help"],
                             stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            self.assertEqual(p.returncode,0,p.stderr.decode())

    def test_receipt_ledger_binder(self):
        import evidence
        root,ledger=self.fixture()
        # Binder modules are independently pinned source files, not fake.
        for p in c.PINS:
            dst=root/p;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,dst)
        helper=self.old.HELPER
        dst=root/helper;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/helper,dst)
        def strict(r):
            c.append_log(r,'D09 ORIGINAL SAMPLE GATE OK {}')
        self.assertTrue(c.finish(root,self.a,self.d,ledger,True,now=lambda:103,
            query=lambda:{"devices":{c.RUNTIME:[]}},strict=strict))
        self.assertTrue(evidence.verify(root))
        log=(root/c.LOG).read_text()
        for bad in (log.replace("D09 PDF_DEADLINE_LEDGER ","D09 LOST_LEDGER "),
                    log.replace("D09 PDF_DEADLINE_COOPERATIVE_OK ","D09 LOST_OK "),
                    log.replace("D09 ORIGINAL SAMPLE GATE OK ","D09 LOST_STRICT "),
                    log+"D09 PDF_DEADLINE_INDEPENDENT_ABSENCE_CONFIRMED\n",
                    log.replace("D09 PDF_DEADLINE_COOPERATIVE_OK ","D09 PDF_DEADLINE_COOPERATIVE_OK 0")):
            (root/c.LOG).write_text(bad)
            with self.assertRaises(RuntimeError):evidence.verify(root)

    def test_strict_completion_outside_admitted_and_active_cutoffs(self):
        for late in (224., 8711.):
            with self.subTest(late=late):
                root,ledger=self.fixture()
                clock=[103.]
                calls=[]
                def strict(r):
                    calls.append(r)
                    clock[0]=late
                with self.assertRaisesRegex(RuntimeError,"strict completed outside"):
                    c.finish(root,self.a,self.d,ledger,True,now=lambda:clock[0],
                        query=lambda:{"devices":{c.RUNTIME:[]}},strict=strict)
                self.assertEqual(calls,[root])
                log=(root/c.LOG).read_text()
                self.assertNotIn("D09 PDF_DEADLINE_COOPERATIVE_OK",log)
                self.assertNotIn("D09 PDF_DEADLINE_LEDGER",log)

    def test_private_log_mode_and_prospective_byte_limit(self):
        root,ledger=self.fixture()
        p=root/c.LOG
        p.chmod(0o644)
        with self.assertRaises(RuntimeError):c.append_log(root,"new")
        self.assertNotIn("new",p.read_text())
        p.chmod(0o600);p.write_bytes(b"x"*(c.MAX_LOG-1))
        with self.assertRaises(RuntimeError):c.append_log(root,"new")
        self.assertEqual(p.stat().st_size,c.MAX_LOG-1)
        p.parent.chmod(0o755)
        with self.assertRaises(RuntimeError):c.append_log(root,"x")

    def test_duplicate_cleanup_result_rejected(self):
        self.assertFalse(c.native_cleanup_ok('D09_CLEANUP {"cleanupConfirmed":false,"cleanupConfirmed":true}\n'))
        root,ledger=self.fixture();calls=[]
        (root/c.LOG).write_text('D09_CLEANUP {"cleanupConfirmed":false,"cleanupConfirmed":true}\n')
        with self.assertRaises(RuntimeError):c.finish(root,self.a,self.d,ledger,True,now=lambda:103,
            query=lambda:{"devices":{c.RUNTIME:[]}},strict=lambda r:calls.append(r))
        self.assertEqual(calls,[])

    def test_duplicate_device_inventory_mapping_rejected(self):
        from unittest.mock import patch
        raw=('{"devices":{"'+c.RUNTIME+'":[{"udid":"'+UUID+'"}]},'
             '"devices":{"'+c.RUNTIME+'":[]}}').encode()
        with patch.object(c.sp,"check_output",return_value=raw):
            with self.assertRaisesRegex(RuntimeError,"duplicate JSON key"):c.fresh_inventory()
        # Also refuse duplicate keys anywhere in phone receipt.
        root,ledger=self.fixture();calls=[]
        (root/"citation-proof/phone.json").write_text('{"udid":"'+UUID+'","udid":"'+UUID+
             '","case":"'+c.CASE+'","runtime":"'+c.RUNTIME+'"}')
        with self.assertRaises(RuntimeError):c.finish(root,self.a,self.d,ledger,True,now=lambda:103,
            query=lambda:{"devices":{c.RUNTIME:[]}},strict=lambda r:calls.append(r))
        self.assertEqual(calls,[])

if __name__=="__main__":unittest.main()
