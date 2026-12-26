import unittest
import audit

class Timing(unittest.TestCase):
    def rows(self,packet,frames,best=None,dts=None):
        n=len(packet)
        s=dict(time_base="1/600",nb_frames=n,width=1206,height=2622,has_b_frames=2,codec_name="hevc")
        packets=[dict(pts=p,dts=i) for i,p in enumerate(packet)]
        rows=[dict(pts=p,best_effort_timestamp=(best or frames)[i],pkt_dts=(dts or list(range(n)))[i],
                   pict_type="B" if i%2 else "P") for i,p in enumerate(frames)]
        return s,packets,rows
    def test_normal_b_frames_are_not_failure(self):
        x=audit.audit_rows(*self.rows([0,3,1,2],[0,1,2,3]))
        self.assertEqual(x["packetPTSNonIncreasingCount"],1)
        self.assertTrue(x["originalPresentationTimelineStrict"])
        self.assertTrue(x["bestEffortIsOriginal"])
    def test_duplicate_real_pts_and_recovery_distinguished(self):
        x=audit.audit_rows(*self.rows([0,5,1,5,8],[0,1,5,5,8],[0,1,5,3,8]))
        self.assertEqual(x["packetPTSRepeatedCount"],1)
        self.assertEqual(x["frameOriginalPTSNonIncreasing"][0]["delta"],0)
        self.assertEqual(x["frameBestEffortNonIncreasing"][0]["delta"],-2)
        self.assertFalse(x["originalPresentationTimelineStrict"])
        self.assertFalse(x["bestEffortIsOriginal"])
    def test_backward_original_versus_synthetic_best_effort(self):
        x=audit.audit_rows(*self.rows([0,5,3,2],[0,3,2,5],[0,3,4,5]))
        self.assertEqual(x["frameOriginalPTSNonIncreasing"][0]["delta"],-1)
        self.assertEqual(x["frameBestEffortNonIncreasing"],[])
        self.assertFalse(x["originalPresentationTimelineStrict"])
    def test_missing_original_not_recovered(self):
        s,p,f=self.rows([0,2,1],[0,1,2])
        del f[1]["pts"]
        with self.assertRaises(ValueError):audit.audit_rows(s,p,f)
    def test_not_count_or_multiset_accepted(self):
        s,p,f=self.rows([0,2,1],[0,1,3])
        with self.assertRaises(ValueError):audit.audit_rows(s,p,f)
        f.pop()
        with self.assertRaises(ValueError):audit.audit_rows(s,p,f)
    def test_sparse_static_gap_is_not_automatically_bad(self):
        x=audit.audit_rows(*self.rows([0,36000,72000],[0,36000,72000]))
        self.assertEqual(x["frameOriginalPTSMaxGapSeconds"],60)
        self.assertTrue(x["originalPresentationTimelineStrict"])
        # Not a visual continuity/quality pass.
if __name__=="__main__": unittest.main()
