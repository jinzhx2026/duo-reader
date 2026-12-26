from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
ROOT=Path.cwd()
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(ROOT/"ci/pdf-dual-picker-draft"))
import admission as a
import root_ready as original

UUID="A067D601-F6FD-426C-9832-0BAEC78CDC2A"

class AdmissionTests(unittest.TestCase):
    def test_complete_order_and_reserves(self):
        rows=[a.init_row(ROOT,0,1200)]
        now=1200
        for phase in a.PHASES:
            if phase=="strict":
                rows.append(a.next_row(ROOT,rows,"cleanup",now,UUID))
            rows.append(a.next_row(ROOT,rows,"admit",now,phase))
            self.assertEqual(rows[-1]["kind"],"admitted")
            now+=a.ALLOWANCES[phase]
            if phase=="create":
                rows.append(a.next_row(ROOT,rows,"register",now,UUID))
        timeline,i,device,deny,clean,past=a.replay(ROOT,rows)
        self.assertEqual(i,len(a.PHASES))
        self.assertEqual(device,UUID)
        self.assertFalse(deny);self.assertTrue(clean)
        self.assertEqual(timeline.upload_end,10800)
        self.assertLessEqual(now,timeline.active_end)
        self.assertGreater(timeline.cleanup_end,timeline.active_end)
        self.assertGreater(timeline.seal_end,timeline.cleanup_end)
        self.assertGreater(timeline.upload_end,timeline.seal_end)

    def test_insufficient_full_phase_denied_and_cleanup_not_blocked(self):
        rows=[a.init_row(ROOT,0,100)]
        for p in ("prepare","precompile","create"):
            rows.append(a.next_row(ROOT,rows,"admit",100,p))
        rows.append(a.next_row(ROOT,rows,"register",100,UUID))
        denied=a.next_row(ROOT,rows,"admit",8700,"donor_build")
        self.assertEqual(denied["kind"],"denied")
        rows.append(denied)
        with self.assertRaises(RuntimeError):a.next_row(ROOT,rows,"admit",8700,"donor_build")
        rows.append(a.next_row(ROOT,rows,"cleanup",9000,UUID))
        self.assertTrue(a.replay(ROOT,rows)[4])
        with self.assertRaises(RuntimeError):a.next_row(ROOT,rows,"admit",9001,"strict")

    def test_clock_order_uuid_and_tamper(self):
        rows=[a.init_row(ROOT,0,100)]
        for bad in (float("nan"),float("inf"),99):
            with self.assertRaises(RuntimeError):a.next_row(ROOT,rows,"admit",bad,"prepare")
        with self.assertRaises(RuntimeError):a.next_row(ROOT,rows,"admit",100,"boot")
        with self.assertRaises(RuntimeError):a.next_row(ROOT,rows,"register",100,UUID)
        row=a.next_row(ROOT,rows,"admit",100,"prepare")
        for bad in (dict(row,allowance=1),dict(row,phase="record"),dict(row,kind="denied")):
            with self.assertRaises(RuntimeError):a.replay(ROOT,rows+[bad])
        with self.assertRaises(RuntimeError):a.init_row(ROOT,0,1201)
        with self.assertRaises(RuntimeError):a.next_row(ROOT,rows,"cleanup",101,"garbage")

    def test_bounded_private_ledger_access(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);p=folder/"admit.jsonl"
            a.access(ROOT,p,"init","0",now=100)
            a.access(ROOT,p,"admit","prepare",now=100)
            rows=[json.loads(s) for s in p.read_text().splitlines()]
            self.assertEqual(a.replay(ROOT,rows)[1],1)
            with self.assertRaises(FileExistsError):a.access(ROOT,p,"init","0",now=100)
            clone=folder/"linked";clone.symlink_to(p)
            with self.assertRaises(OSError):a.access(ROOT,clone,"admit","precompile",now=101)
            p.write_text(p.read_text().rstrip("\n"))
            with self.assertRaises(RuntimeError):a.access(ROOT,p,"admit","precompile",now=101)

    def test_exact_source_insertion_only(self):
        raw=original.transform_runner((ROOT/original.RUNNER).read_bytes(),ROOT,True)
        self.assertEqual(a.sha(raw),a.RUN_SHA)
        changed=a.transform(raw)
        subprocess.run(["bash","-n"],input=changed,check=True)
        body=changed.decode()
        # Removing only new command lines restores byte-identical reviewed
        # runner including original UI/record/strict helper/capture behavior.
        stripped="".join(line for line in body.splitlines(True) if a.DRAFT not in line)
        self.assertEqual(stripped.encode(),raw)
        self.assertEqual(body.count(a.DRAFT+" admit record"),1)
        self.assertLess(body.index("trap cleanup EXIT"),body.index(a.DRAFT+" register"))
        self.assertLess(body.index(a.DRAFT+' cleanup "$PHONE_UDID" || rc=1'),body.index("<<'CLEAN_D09'"))
        self.assertNotIn("run_group(",body)
        with self.assertRaises(RuntimeError):a.transform(raw+b"\n")
        print("ADMISSION_SOURCE_SHA",a.sha(changed),flush=True)

if __name__=="__main__":unittest.main()
