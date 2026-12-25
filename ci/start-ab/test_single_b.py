import io
import json
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch
import ab


class TestSingleCandidate(unittest.TestCase):
    def test_old_b_still_requires_a_cleanup(self):
        with tempfile.TemporaryDirectory() as d, patch.object(ab,"PROOF",Path(d)), patch.object(ab,"prior_arm_clean",return_value=False):
            self.assertFalse(ab.run("B"))
            self.assertEqual(json.loads((Path(d)/"B.json").read_text())["stage"],"blocked-by-cleanup")

    def test_single_b_has_no_a_dependency_and_no_false_native_pass(self):
        with tempfile.TemporaryDirectory() as d, patch.object(ab,"PROOF",Path(d)), patch.object(ab,"prior_arm_clean",side_effect=AssertionError), patch.object(ab,"text",side_effect=RuntimeError):
            self.assertFalse(ab.run("B",single_b=True))
            b=json.loads((Path(d)/"B.json").read_text())
            self.assertFalse(b["pass"])
            self.assertEqual(b["stage"],"source")
            self.assertEqual(b["product"],ab.ARMS["B"])

    def test_single_b_cannot_launch_a(self):
        with self.assertRaises(ValueError):ab.run("A",single_b=True)

    def test_single_b_receipt_fails_closed(self):
        with tempfile.TemporaryDirectory() as d, patch.object(ab,"PROOF",Path(d)):
            p=Path(d)/"B.json"
            p.write_text(json.dumps({"arm":"B","product":ab.ARMS["B"],"stage":"source","pass":False}))
            attempted=[]
            fake=types.SimpleNamespace(pack=lambda *args: attempted.append(args))
            with patch.dict("sys.modules",{"seal":fake}):
                with self.assertRaises(ValueError):ab.seal_single_b("pass","1","a"*40)
                ab.seal_single_b("fail","1","a"*40)
                self.assertEqual(fake.ALLOWED,("B.json","B.mp4","B.pts"))
                self.assertEqual(attempted[0][2:5],("fail","1","a"*40))
                p.write_text(json.dumps({"arm":"B","product":ab.ARMS["A"]}))
                with self.assertRaises(ValueError):ab.seal_single_b("fail","1","a"*40)
