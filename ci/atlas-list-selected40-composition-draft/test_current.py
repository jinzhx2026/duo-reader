import copy,sys,unittest
from pathlib import Path
import current_projection as p
import verify as v
REPO=Path(sys.argv.pop(1))
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs=p.inputs(REPO,v.git(REPO,"rev-parse","HEAD").decode().strip())
    def test_current_projection(self):
        after=p.project(*self.inputs)
        for k,d in after.items():
            self.assertEqual(v.mapsha(d),p.POST[k])
            self.assertEqual({n:d[n] for n in p.CD},p.CD)
            self.assertEqual(len(d),40 if k=="focusMap" else 133)
    def test_mutated_current_rejected(self):
        for path in ("DuoReader/ReadingLamp.swift","DuoReader/SourcePolicy.swift",v.STAR):
            old,earlier,current=copy.deepcopy(self.inputs)
            current["focusMap"][path]="0"*64
            with self.assertRaises(ValueError):p.project(old,earlier,current)
    def test_mutated_earlier_rejected(self):
        old,earlier,current=copy.deepcopy(self.inputs)
        earlier["fullMap"][v.STAR]=v.PRE
        with self.assertRaises(ValueError):p.project(old,earlier,current)
if __name__=="__main__":unittest.main()
