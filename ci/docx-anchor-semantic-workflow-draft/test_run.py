import subprocess as sp,unittest,tempfile,shutil
from pathlib import Path
import run as r
class Run(unittest.TestCase):
    def test_exact_one_insert_unchanged_rest(self):
        root=Path.cwd();old=(root/r.RUN).read_text();text=r.transform(root)
        line='python3 -I -B '+r.PICKER+' --disposable\n'
        self.assertEqual(text.count(line),1);self.assertEqual(text.replace(line,''),old)
        steps=['"$helper" host','"$helper" prepare',line,'"$helper" compile','"$helper" record','"$helper" collect','"$helper" decode','"$helper" verify','ci/d09_original_gate.py --case ']
        pos=0
        for step in steps:pos=text.index(step,pos)+len(step)
        sp.run(['bash','-n'],input=text.encode(),check=True)
    def test_source_tamper(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for name in (r.RUN,r.PICKER):
                p=root/name;p.parent.mkdir(parents=True);shutil.copyfile(Path.cwd()/name,p)
            self.assertTrue(r.transform(root))
            with (root/r.PICKER).open('ab') as f:f.write(b'\n')
            with self.assertRaises(RuntimeError):r.transform(root)
if __name__=='__main__':unittest.main()
