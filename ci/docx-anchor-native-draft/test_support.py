import json,tempfile,unittest
from pathlib import Path
import support as s
class Support(unittest.TestCase):
    def test_parser_binding_exact(self):
        f=s.fixture
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'report.json'
            raw=s.collect.proof_bytes()
            block=dict(rows=list(f.EXPECTED),headings={'0':1,'2':2})
            row=dict(version='DOCX-ANCHOR-PARSER-1',name=f.NAME,bytes=len(raw),sha256=f.DIGEST,direct=block,snapshot=block,stage=dict(extension='docx',bytes=len(raw),sha256=f.DIGEST,originalUnchanged=True))
            path.write_text(json.dumps(row,ensure_ascii=False,separators=(',',':')))
            marker=s.parser_binding(path)
            self.assertEqual(s.parser_binding(path,marker+'\n'),marker)
            for bad in ('',marker+'\n'+marker+'\n',marker+'x\n'):
                with self.assertRaises(RuntimeError):s.parser_binding(path,bad)
            path.write_text(json.dumps(row,ensure_ascii=False,sort_keys=True))
            with self.assertRaises(RuntimeError):s.parser_binding(path,marker+'\n')
    def test_runner_order_and_one_strict_gate(self):
        text=Path(__file__).with_name('run.sh').read_text()
        steps=['"$helper" host','"$helper" prepare','"$helper" compile','PHONE_UDID=$(',
               '"$helper" record','xcresulttool get test-results summary','"$helper" collect',
               'test "$rc" = 0','"$helper" decode','"$helper" verify','ci/d09_original_gate.py --case '+s.collect.CASE]
        pos=0
        for step in steps:pos=text.index(step,pos)+len(step)
        self.assertEqual(text.count('ci/d09_original_gate.py --case'),1)
        self.assertIn('retry_list=True',text)
        self.assertNotIn('prepare-combined',text)
    def test_exact_precompile_helper(self):
        d=s.helper()
        self.assertEqual(d.COMPILE_TIMEOUT,300);self.assertEqual(d.DECODE_TIMEOUT,420)
if __name__=='__main__':unittest.main()
