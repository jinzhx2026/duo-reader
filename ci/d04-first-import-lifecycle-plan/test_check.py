import sys
from pathlib import Path
import unittest
import check as c
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
    def test_actual_full_render_one_case_only(self):
        r=c.source(REPO,"corrupt")
        self.assertEqual(r["case"],c.CASES["corrupt"])
        self.assertEqual(r["sourceFiles"],134)
        self.assertEqual(r["sourceMapSHA256"],c.POST_MAP)
        self.assertEqual({k:x["count"] for k,x in r["targets"].items()},{"DuoReader":82,"BookShare":2,"DuoReaderUITests":17,"OrbitCourier":1})
        self.assertFalse(r["nativeAccepted"]);self.assertFalse(r["fullBudgetProven"]);self.assertFalse(r["receiptCreated"])
    def test_case_exact(self):
        self.assertEqual(len(set(c.CASES.values())),3)
        for k,v in c.CASES.items():self.assertEqual(c.bind_case(k),v)
        for x in (None,["healthy","corrupt"],"all","corrupt ","testCorruptOrphanTXT"):
            with self.assertRaises(ValueError):c.bind_case(x)
if __name__=="__main__":unittest.main()
