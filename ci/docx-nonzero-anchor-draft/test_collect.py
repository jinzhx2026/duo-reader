import json,plistlib,tempfile,unittest
from pathlib import Path
import collect as c
import fixture as f
class Collector(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.data=self.root/'data';self.proof=self.root/'proof';self.proof.mkdir()
        self.mark=self.data/'tmp';self.mark.mkdir(parents=True)
        self.lib=self.data/'Library/Application Support/Collection';self.lib.mkdir(parents=True)
        self.prefs=self.data/'Library/Preferences/com.jin.duoreader.plist';self.prefs.parent.mkdir()
        self.report=self.root/'parser.json';self.raw=c.proof_bytes()
        self.file=self.lib/(f.DIGEST+'.docx');self.file.write_bytes(self.raw)
        self.put(self.lib/'index.json',{'volumes':[dict(id=f.DIGEST,title=c.TITLE,file=self.file.name,source=None)]})
        self.put(self.proof/'summary.json',dict(result='Passed',totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0))
        self.put(self.proof/'phone.json',dict(case=c.CASE,runtime='com.apple.CoreSimulator.SimRuntime.iOS-27-3',ios='27.3',model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',state='Booted'))
        for n in ('handoff','created','dismissed'):(self.mark/('d09-'+n)).write_bytes(b'\x01')
        (self.mark/'d09-selected').write_bytes(b'single-match')
        for n in ('close','restored'):(self.mark/('d09-docx-'+n+'-anchor')).write_bytes(bytes([14]))
        self.prefs.write_bytes(plistlib.dumps({'owned.'+f.DIGEST+'.paragraph':14}))
        self.stages=['export','save-root','save','enter','inventory','local','inventory-dismissed','reader-root','reader-select','reader-confirm','reader-returned','inventory-restored','read','docx-anchor-target-14','docx-tools','docx-close','docx-reopen-inventory','docx-reopen','docx-anchor-reopened-14']
        self.log=self.proof/'run.log';self.write_log(self.stages)
        self.report_obj=dict(version='DOCX-ANCHOR-PARSER-1',name=f.NAME,bytes=len(self.raw),sha256=f.DIGEST,
            direct=dict(rows=list(f.EXPECTED),headings=c.HEADINGS),snapshot=dict(rows=list(f.EXPECTED),headings=c.HEADINGS),
            stage=dict(extension='docx',bytes=len(self.raw),sha256=f.DIGEST,originalUnchanged=True))
        self.put(self.report,self.report_obj)
    def put(self,p,obj):p.write_text(json.dumps(obj))
    def write_log(self,rows):self.log.write_text(''.join(f'D09 {x} {100+i}.0\n' for i,x in enumerate(rows)))
    def verify(self):return c.verify(self.data,self.proof,self.report)
    def test_exact_and_optional_confirm(self):
        self.assertEqual(self.verify()['actual_anchor'],14)
        self.write_log([x for x in self.stages if x!='reader-confirm']);self.assertEqual(self.verify()['actual_anchor'],14)
    def test_parser_exact_rows_and_heading(self):
        for key in ('direct','snapshot'):
            ref=self.report_obj[key]['rows'];self.report_obj[key]['rows']=ref[:-1];self.put(self.report,self.report_obj)
            with self.assertRaises(RuntimeError):self.verify()
            self.report_obj[key]['rows']=ref
            h=self.report_obj[key]['headings'];self.report_obj[key]['headings']={'0':True,'2':2};self.put(self.report,self.report_obj)
            with self.assertRaises(RuntimeError):self.verify()
            self.report_obj[key]['headings']=h
    def test_stream_and_dynamic_anchor_rejection(self):
        for bad in (self.stages[:-1],self.stages+[self.stages[-1]],self.stages[:-1]+['docx-anchor-reopened-13'],self.stages[:-1]+['docx-anchor-reopened-0'],self.stages[:14]+[self.stages[15],self.stages[14]]+self.stages[16:]):
            self.write_log(bad)
            with self.assertRaises(RuntimeError):self.verify()
    def test_actual_markers_prefs_and_lifecycle(self):
        a=self.mark/'d09-docx-restored-anchor'
        for raw in (b'\x00',bytes([15]),bytes([14,14])):
            a.write_bytes(raw)
            with self.assertRaises(RuntimeError):self.verify()
        a.write_bytes(bytes([14]));self.prefs.write_bytes(plistlib.dumps({'owned.'+f.DIGEST+'.paragraph':True}))
        with self.assertRaises(RuntimeError):self.verify()
        self.prefs.write_bytes(plistlib.dumps({'owned.'+f.DIGEST+'.paragraph':14}))
        (self.mark/'d09-cancelled').write_bytes(b'\x01')
        with self.assertRaises(RuntimeError):self.verify()
    def test_original_bytes_catalog_selection(self):
        self.file.write_bytes(self.raw[:-1])
        with self.assertRaises(RuntimeError):self.verify()
        self.file.write_bytes(self.raw);(self.mark/'d09-selected').write_bytes(b'other')
        with self.assertRaises(RuntimeError):self.verify()
        (self.mark/'d09-selected').write_bytes(b'single-match')
        self.put(self.lib/'index.json',{'volumes':[{},{}]})
        with self.assertRaises(RuntimeError):self.verify()
    def test_linked_anchor_rejected(self):
        p=self.mark/'d09-docx-close-anchor';p.unlink();p.symlink_to('d09-docx-restored-anchor')
        with self.assertRaises(OSError):self.verify()
if __name__=='__main__':unittest.main()
