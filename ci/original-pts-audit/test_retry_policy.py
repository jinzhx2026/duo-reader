import unittest
from retry_policy import next_step

class Retry(unittest.TestCase):
    def base(self,**changes):
        x=dict(functional_pass=True,recorder_completed=True,decoded_strict=True,
               independent_original_strict=True,same_codec_retries=0,alternate_codec_attempted=False)
        x.update(changes)
        return next_step(**x)
    def test_ui_failure_not_capture_retry(self):
        self.assertEqual(self.base(functional_pass=False,decoded_strict=False), "resolve-native-functional-failure")
    def test_no_gate_bypass(self):
        for field in ("recorder_completed","decoded_strict","independent_original_strict"):
            self.assertEqual(self.base(**{field:False}),"one-fresh-complete-same-product-test-original-capture")
    def test_bound(self):
        self.assertEqual(self.base(decoded_strict=False,same_codec_retries=1),"consider-one-controlled-native-codec-experiment")
        self.assertEqual(self.base(decoded_strict=False,same_codec_retries=1,alternate_codec_attempted=True),
                         "stop-and-investigate-native-capture-platform")
    def test_independent_review_still_required(self):
        self.assertEqual(self.base(),"eligible-for-independent-receipt-and-visual-review")
    def test_unverified_status_rejects(self):
        with self.assertRaises(ValueError):self.base(functional_pass=None)
        with self.assertRaises(ValueError):self.base(same_codec_retries=2)

if __name__=="__main__": unittest.main()
