"""Actual prepared source and negative markers; no native or evidence claim."""
import os, subprocess as sp, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import runner as r
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
    def test_transform(self):
        old=r.old(REPO);raw=(REPO/old.RUNNER).read_bytes();s=r.transform(REPO,raw).decode()
        self.assertEqual(s.count('runner.py apply'),1);self.assertEqual(s.count('runner.py verify-log'),1)
        self.assertLess(s.index('"$adapter" prepare'),s.index('runner.py apply'));self.assertLess(s.index('runner.py apply'),s.index('preflight.py compile'))
        self.assertLess(s.index('preflight.py verify-log'),s.index('runner.py verify-log'));self.assertLess(s.index('runner.py verify-log'),s.index('"$adapter" gate'))
        sp.run(['bash','-n'],input=s,text=True,check=True)
        with self.assertRaises(RuntimeError):r.transform(REPO,raw+b'\n')
    def test_actual_prepare_apply_binding_and_negative_markers(self):
        with tempfile.TemporaryDirectory() as d:
            clone=Path(d)/'repo';sp.run(['git','clone','-q','--shared',str(REPO),str(clone)],check=True)
            sp.run(['python3','-I','-B','ci/a03-geometry-host-draft/capture.py','prepare'],cwd=clone,check=True)
            r.apply(clone);self.assertEqual(r.sha((clone/r.TEST).read_bytes()),r.GENERATED)
            with self.assertRaises(RuntimeError):r.apply(clone)
            log=clone/'citation-proof/run.log';log.parent.mkdir();marker=r.binding(clone)
            rows=[r.EXPERIMENT,marker,'D09 DECODER_PREFLIGHT_BEGIN','A03_CREATED actual','A03_CAPTURE_CASE actual','A03_CLEANUP actual','A03 DECODER_PREFLIGHT_ORDER_AND_BINDING_OK']
            def setlog(lines):log.write_text('\n'.join(lines)+'\n')
            setlog(rows);r.verify_log(clone)
            complete=rows+['A03_RTL_LOGICAL_OFFSET_BINDING_OK','A03 ORIGINAL SAMPLE GATE OK synthetic-only']
            setlog(complete);r.check_log(log,marker,complete=True)
            with self.assertRaises(RuntimeError):r.check_log(log,r.expected_marker('0'*40),complete=True)
            with self.assertRaises(RuntimeError):r.verify_log(clone)
            setlog(rows)
            with self.assertRaises(RuntimeError):r.check_log(log,marker,complete=True)
            for bad in (rows[:1]+rows[2:],rows[:1]+[marker,marker]+rows[2:],rows[:1]+[marker.replace(r.PATCH_SHA,'0'*64)]+rows[2:],rows[:1]+[rows[2],marker]+rows[3:],rows+['A03 ORIGINAL SAMPLE GATE OK replay']):
                setlog(bad)
                with self.assertRaises(RuntimeError):r.verify_log(clone)
            setlog(rows);target=clone/next(iter(r.AFTER));target.write_bytes(target.read_bytes()+b'\n')
            with self.assertRaises(RuntimeError):r.verify_log(clone)
if __name__=='__main__':unittest.main()
