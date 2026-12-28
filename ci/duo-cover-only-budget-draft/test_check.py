import pathlib
import subprocess
import sys
import tempfile
import unittest
import check as c
REPO=pathlib.Path(sys.argv.pop(1)).resolve()
def modeled():
    # Explicit synthetic durations only, never source evidence/admission.
    return {n:(b if b is not None else 60) for n,b in c.STAGES.items()}
class Tests(unittest.TestCase):
    def test_source_and_current_blockers(self):
        x=c.audit(REPO)
        self.assertEqual((x["declaredReadinessActiveMax"],x["oldReadinessHeadroom"],
                          x["knownFullReserve"],x["oldRecorderWaitSubtotal"]),(1233,87,1593,2213.6))
        self.assertEqual(x["actual120m"],"unproven-blocked")
        self.assertTrue(all(not v["fits"] and v["missing"] for v in x["gates"].values()))
    def test_exact_source_tamper_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"r"
            subprocess.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(p)],check=True,timeout=30)
            subprocess.run(["git","-C",str(p),"checkout","-q","--detach",c.FREEZE],check=True,timeout=30)
            c.verify_sources(p)
            f=p/"ci/record_shelf76.py"
            f.write_bytes(f.read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError,"checkout source drift"):c.verify_sources(p)
    def test_each_gate_exact_boundary(self):
        b=modeled(); names=list(b)
        for gate, stage in c.GATES.items():
            tail=sum(b[n] for n in names[names.index(stage):])
            x=c.suffix_budget(b,gate,start=100,deadline=7300,now=7300-tail)
            self.assertTrue(x["fits"],gate)
            x=c.suffix_budget(b,gate,start=100,deadline=7300,now=7301-tail)
            self.assertFalse(x["fits"],gate); self.assertEqual(x["shortfall"],1)
    def test_known_reserve_cannot_shrink(self):
        for n in ("ownership","cleanup","environment-missing-only","create"):
            b=modeled();b[n]-=1
            with self.assertRaisesRegex(ValueError,"known reserve"):c.suffix_budget(b,"pre-create",start=0,deadline=7200,now=0)
    def test_missing_zero_reordered_and_unknown_bounds(self):
        b=modeled(); del b["seal"]
        with self.assertRaises(ValueError):c.suffix_budget(b,"pre-create",start=0,deadline=7200,now=0)
        b=modeled();b["seal"]=None
        self.assertFalse(c.suffix_budget(b,"pre-capture",start=0,deadline=7200,now=0)["fits"])
        for bad in (0,-1,True,1.2,float("inf")):
            b=modeled();b["seal"]=bad
            with self.assertRaises(ValueError):c.suffix_budget(b,"pre-transfer",start=0,deadline=7200,now=0)
        b=dict(reversed(list(modeled().items())))
        with self.assertRaises(ValueError):c.suffix_budget(b,"pre-create",start=0,deadline=7200,now=0)
    def test_clock_and_completed_stage_bound(self):
        b=modeled();names=list(b); gates=list(c.GATES)
        stamps={g:100+sum(b[n] for n in names[:names.index(c.GATES[g])]) for g in gates}
        self.assertTrue(all(v["fits"] for v in c.trace_budget(b,start=100,deadline=7300,stamps=stamps).values()))
        bad=dict(stamps);bad["pre-create"]+=1
        with self.assertRaisesRegex(ValueError,"completed phase"):c.trace_budget(b,start=100,deadline=7300,stamps=bad)
        bad=dict(stamps);bad["pre-create"]=99
        with self.assertRaisesRegex(ValueError,"regression"):c.trace_budget(b,start=100,deadline=7300,stamps=bad)
        for start,d,n in ((0,7201,0),(0,7200,7201),(1,0,0),(True,1,1)):
            with self.assertRaises(ValueError):c.suffix_budget(b,"pre-create",start=start,deadline=d,now=n)
    def test_cleanup_reserve_unconditional_even_if_transfer_unknown(self):
        self.assertTrue(c.cleanup_only(deadline=7200,now=6840))
        self.assertFalse(c.cleanup_only(deadline=7200,now=6841))
        self.assertFalse(c.suffix_budget(dict(c.STAGES),"pre-cleanup",start=0,deadline=7200,now=6840)["fits"])
if __name__=="__main__":unittest.main()
