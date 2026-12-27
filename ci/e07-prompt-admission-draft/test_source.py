import importlib.util,hashlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve();DIR='ci/e07-prompt-admission-draft';BASE='ba91c8e6c51942f5189a986386eed3032e2b9bc3'
def git(root,*args):return sp.check_output(['git','--no-replace-objects','-C',str(root),*args],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
class Tests(unittest.TestCase):
    def test_exact_actual_source_map_and_scope(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True)
            git(root,'checkout','-q','--detach',BASE);dest=root/DIR;dest.mkdir()
            for p in HERE.iterdir():
                if p.is_file():shutil.copyfile(p,dest/p.name)
            git(root,'add',DIR);git(root,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','isolated E07 prompt admission source')
            ref=git(root,'rev-parse','HEAD').decode().strip()
            spec=importlib.util.spec_from_file_location('e07_admission',dest/'check.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
            m,initial,final,fixture=c.load(root,ref)
            self.assertEqual(len(initial),36);self.assertEqual(m['newMapSHA'],'dcd2ecfaf00426e06ffe85cf8820dea21908526c0fe7eafb1dafc43433bc24a2')
            self.assertEqual({n:sha(v) for n,v in final.items() if n not in (c.PRODUCT,c.CARD)},{n:h for n,h in m['oldMap'].items() if n not in (c.PRODUCT,c.CARD)})
            self.assertIn('state.pending == nil',fixture.decode());self.assertIn('count: 418',fixture.decode())
            for p in (dest/'manifest.json',dest/'prompt-admission.patch',dest/'PromptAdmissionTests.swift'):
                raw=p.read_bytes();p.write_bytes(raw+b'\n')
                with self.subTest(path=p),self.assertRaises(RuntimeError):c.load(root,ref)
                p.write_bytes(raw)
    def test_source_contract_projection_ascii_only(self):
        # Actual Swift Character semantics tested only in unexecuted pure fixture.
        old=lambda s:bool(s)
        new=lambda s:len(s[:420].strip())>=3
        for s in ('甲','甲乙',' \t\n ',' '*420+'甲乙丙',' '*418+'甲乙丙'):
            self.assertTrue(old(s));self.assertFalse(new(s))
        for s in (' 甲乙丙 ',' '*417+'甲乙丙丁'):self.assertTrue(new(s))
        self.assertTrue(1<=len(' \t\n ')<=160);self.assertFalse(bool(' \t\n '.strip()))
if __name__=='__main__':unittest.main()
