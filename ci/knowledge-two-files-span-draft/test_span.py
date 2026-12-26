"""Exact existing synthetic MP4+metadata fixture, no native recording."""
import hashlib,importlib.util,sys,unittest
from pathlib import Path
from unittest.mock import Mock
ROOT=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"ci/knowledge-two-files-original-draft"))
sys.argv.insert(1,str(ROOT))
import test_gate as fixture
sys.path.pop(0)
spec=importlib.util.spec_from_file_location("k2_span",HERE/"span.py");span=importlib.util.module_from_spec(spec);spec.loader.exec_module(span)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert hashlib.sha256((ROOT/"ci/knowledge-two-files-original-draft/test_gate.py").read_bytes()).hexdigest()=="4ae27071cf4a7ad28e08834c8cecc16cb8afdd982aa5e8036073a6f277c7a114"
        fixture.Offline.setUpClass()
    def setUp(self):
        self.f=fixture.Offline();self.f.setUp();self.addCleanup(self.f.doCleanups)
    def set_pts(self,pts):
        self.f.encoded(pts);self.f.decoded(pts)
    def check(self):
        return span.evaluate(ROOT,self.f.out,commit=self.f.commit,expected_udid=self.f.udid)
    def test_old_accepts_bad_new_rejects(self):
        for pts,error in (([0,4,8,12,16,20,24],"cannot guarantee"),([5,10,15,20,25,30,35],"first PTS"),([-5,0,5,10,15,20,25],"first PTS")):
            self.set_pts(pts)
            self.assertEqual(self.f.verify()["checkpoints"],13)
            with self.assertRaisesRegex(ValueError,error):self.check()
    def test_sparse_valid_original_and_one_old_gate(self):
        self.set_pts([0,1,21,30])
        old=span.old(ROOT);call=Mock(wraps=old.evaluate)
        actual=span.evaluate_with(ROOT,self.f.out,call,commit=self.f.commit,expected_udid=self.f.udid)
        self.assertEqual(call.call_count,1)
        r=actual["originalCoverage"]
        self.assertEqual((r["requiredMarkers"],r["maxGapSeconds"],r["visualReview"]),(13,20,"not-evaluated"))
        self.assertEqual(actual["nativeVisualAcceptance"],"not-evaluated")
    def test_original_strict_unchanged(self):
        self.f.encoded([0,5,5,10,15,20,25,30]);self.f.decoded([0,5,10,15,20,25,30])
        with self.assertRaisesRegex(RuntimeError,"duplicate original encoded"):self.check()
        self.f.encoded([0,5,10,15,20,25,30]);self.f.decoded([0,5,10,15,20,25,30]);self.f.events.pop(5);self.f.event_rows()
        with self.assertRaisesRegex(ValueError,"lifecycle event"):self.check()
    def test_postcheck_fails_if_previous_inputs_changed(self):
        old=span.old(ROOT)
        def changed(*args,**kw):
            value=old.evaluate(*args,**kw)
            p=self.f.out/"record.log";p.write_text(p.read_text()+"additional log line\n")
            return value
        with self.assertRaisesRegex(ValueError,"inputs changed"):
            span.evaluate_with(ROOT,self.f.out,changed,commit=self.f.commit,expected_udid=self.f.udid)
    def test_process_duration_bound(self):
        self.set_pts([0,5,10,15,20,25,32])
        self.assertEqual(self.f.verify()["duration"],32)
        with self.assertRaisesRegex(ValueError,"exceeds owned process duration"):self.check()
if __name__=="__main__":unittest.main()
