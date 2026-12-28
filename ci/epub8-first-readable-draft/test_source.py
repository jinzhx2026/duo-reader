import copy,json,plistlib,sys,tempfile,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_exact_source_and_genuine_import_unchanged(self):
  raw=c.transform(REPO);self.assertEqual(c.sha(raw),c.POST)
  orig=c.load(REPO,'ci/epub-return-preflight-draft/preflight.py').transform_test(c.exact(REPO,'ci/epub-d09/EPUBRootTests.swift'))
  # No change at all to system Files donor and actual product import path
  # except removing earlier capture arms and renaming the test.
  before=b'        let scroll = reader.scrollViews.firstMatch'
  old=orig.split(before,1)[0]
  for line in (b'        try signal("01-export", "start")\n',b'        try signal("01-export", "end")\n',b'        try signal("02-import", "start")\n'):old=old.replace(line,b'')
  old=old.replace(b'testExportEPUBSpineAndReopen',b'testExportEPUBFirstReadable8AndReopen').replace(b'let ink = app.staticTexts["owned-ink-15"]',b'let ink = app.staticTexts["owned-ink-7"]')
  self.assertEqual(raw.split(before,1)[0],old)
  self.assertEqual(raw.count(b'.press(forDuration: 0.1, thenDragTo:'),1)
  self.assertEqual(raw.count(b'for _ in 0..<24'),1)
  self.assertNotIn(b'.press(',raw.split(b'mark("epub8-at-close")',1)[1])
  self.assertIn(b'for i in 0..<7',raw);self.assertIn(b'guard valid(f), !positive(view, f)',raw)
  self.assertIn(b'ink.label == expected(7)',raw);self.assertIn(b'let view = readerFrame.intersection(scrollFrame)',raw)
  region=raw.split(b'for i in 0..<7',1)[1].split(b'return reader.frame',1)[0];self.assertNotIn(b'isHittable',region)
  self.assertIn(b'let deadline = ProcessInfo.processInfo.systemUptime + timeout',raw)
  self.assertEqual(raw.count(b'try signal("01-epub8-return"'),2)
 def test_geometry_owner_surrogate_negative(self):
  g=c.load(REPO,'ci/epub8-geometry-draft/test_geometry.py');a=(0,0,100,100);b=(0,10,100,80);t=(10,10,50,40)
  self.assertTrue(g.guard(a,b,t,[None]*7))
  self.assertFalse(g.guard(a,b,t,[None]*6+[(10,4,40,7)]))
  self.assertTrue(g.guard(a,b,t,[None]*6+[(10,4,40,6)]))
  self.assertFalse(g.guard(a,b,t,[None]*6+[(0,0,0,0)]))
  self.assertFalse(g.guard(a,b,t,[None]*7,False))
 def test_exact_index7_independent_record_and_stage_component(self):
  m,raw=c.record_module(REPO);self.assertEqual(c.sha(raw),c.DIGEST);self.assertEqual(c.sha(c.record_source(REPO)),c.RECORD_POST)
  with tempfile.TemporaryDirectory() as td:
   data=Path(td);root=data/'Library/Application Support/Collection';root.mkdir(parents=True);tmp=data/'tmp';tmp.mkdir();prefs=data/'Library/Preferences';prefs.mkdir()
   orig=root/(c.DIGEST+'.epub');orig.write_bytes(raw);(tmp/'d09-selected').write_bytes(b'single-match')
   (root/'index.json').write_text(json.dumps(dict(volumes=[dict(id=c.DIGEST,title='潮汐回声',author='合成校验',file=orig.name,source=None)],removed=[])))
   f=prefs/'com.jin.duoreader.plist';a=tmp/'d09-epub-close-anchor';b=tmp/'d09-epub-restored-anchor'
   def put(x,y,z):
    f.write_bytes(plistlib.dumps({'owned.'+c.DIGEST+'.paragraph':x}));a.write_bytes(bytes([y]));b.write_bytes(bytes([z]))
   put(7,7,7);rec=c.record_receipt(REPO,data);self.assertFalse(rec['actualUIAcceptance'])
   log='\n'.join(f'D09 {n} {i+1}' for i,n in enumerate(c.STAGES))
   x=c.stage_receipt(log,rec);self.assertEqual(x['targetIndex'],7)
   badrec=copy.deepcopy(rec);badrec['recordFlags']['persisted_reading']=False
   with self.assertRaises(ValueError):c.stage_receipt(log,badrec)
   for bad in (log.replace('epub8-first-readable-reopened','epub-ink-15'),log.replace('epub8-at-close','epub8-record-before'),log+'\nD09 epub8-at-close 20'):
    with self.assertRaises(ValueError):c.stage_receipt(bad,rec)
   for vals in ((15,15,15),(8,8,8),(7,7,8),(7,8,7),(0,0,0)):
    put(*vals)
    with self.assertRaises(ValueError):c.record_receipt(REPO,data)
   put(7,7,7);orig.write_bytes(raw+b'x')
   with self.assertRaises(ValueError):c.record_receipt(REPO,data)
if __name__=='__main__':unittest.main()
