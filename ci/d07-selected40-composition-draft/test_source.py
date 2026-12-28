"""New current-selected40 D07 dependency overlap checks, no old host rerun."""
import sys,types,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1))
m=types.ModuleType("current_d07")
exec(compile(Path(__file__).with_name("verify.py").read_bytes(),"verify.py","exec"),m.__dict__)
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior,cls.old,cls.new,cls.maps=m.derive(REPO)
    def test_exact_complete_two_path_delta(self):
        self.assertEqual({p for p in self.old if self.old[p]!=self.new[p]},{m.P,m.H})
        for k in m.MAPS:
            self.assertEqual(m.mapsha(self.maps[k]),m.MAPS[k][2])
            self.assertEqual({p for p in self.maps[k] if self.maps[k][p]!=self.prior[k][p]},{m.P,m.H})
            self.assertEqual({**self.maps[k],**m.OLD},self.prior[k])
    def test_exact_current_dependencies_and_other_map_identity(self):
        for p,h in m.SUPPORT.items():
            self.assertEqual(m.sha(self.old[p]),h);self.assertEqual(self.old[p],self.new[p])
        for k in m.MAPS:
            self.assertEqual(self.maps[k]['DuoReader/StarAtlas.swift'],'db92e54f4b3d023e718e788d52484e104e96f55cae66d3d293bd25b5cf68ea91')
            self.assertEqual(self.maps[k][m.S],m.SUPPORT[m.S])
            self.assertEqual(self.maps[k][m.L],m.SUPPORT[m.L])
    def test_helper_cannot_be_omitted_or_mutated(self):
        for bad in ({**self.new,m.H:self.old[m.H]},
                    {**self.new,m.H:self.new[m.H]+b'\n'},
                    {**self.new,m.S:self.new[m.S]+b'\n'}):
            with self.assertRaisesRegex(ValueError,'dependency-closure'):
                m.project(self.prior,self.old,bad)
    def test_current_wrong_map_and_stale_support_reject(self):
        for path in (m.H,m.P,m.S,m.G,m.R,m.L,'DuoReader/StarAtlas.swift'):
            wrong={k:dict(v) for k,v in self.prior.items()}
            wrong['fullMap'][path]='0'*64
            with self.assertRaisesRegex(ValueError,'current source projection'):
                m.project(wrong,self.old,self.new)
if __name__=='__main__':unittest.main()
