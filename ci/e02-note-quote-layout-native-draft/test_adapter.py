"""Actual frozen source generation plus full synthetic positive/failure receiver replay."""
import importlib.util,io,json,sys,tarfile,tempfile,unittest,subprocess as sp
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
import types
m=types.ModuleType('e02_note_ax');m.__file__=str(REPO/'ci/e02-note-quote-layout-native-draft/adapter.py')
exec(compile((HERE/'adapter.py').read_bytes(),m.__file__,'exec'),m.__dict__)
saved=sys.argv[:];sys.argv=[sys.argv[0],str(REPO),REF]
spec=importlib.util.spec_from_file_location('e02_span_fixture',REPO/'ci/e02-generated-span-draft/test_span.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f);sys.argv=saved
m.configure_all();m.configure(f.h)
class Tests(unittest.TestCase):
 def fixture(self,root):
    f.Tests().fixture(root,(79,79));f.Tests().add_synthetic_build(root)
    span=m.old.s.coverage(root,prepared=False);p=root/'run.log';rows=p.read_text().splitlines()
    i=next(i for i,l in enumerate(rows) if l.startswith('E02_CAPTURE_EXPERIMENT '));rows[i+1:i+1]=[m.old.marker(),m.marker()]
    i=next(i for i,l in enumerate(rows) if l.startswith('E02_CREATED '));created=json.loads((root/'created.json').read_text());marker=m.v2.MARK+json.dumps(dict(commit=REF,uuid=created['uuid']),sort_keys=True,separators=(',',':'));rows.insert(i+1,marker)
    rows.append(m.old.s.MARK+m.a.g.canonical(span).decode());p.write_text('\n'.join(rows)+'\n')
    i=next(i for i,l in enumerate(rows) if l.startswith('E02_ACTUAL_NOTE_SAVED '));rows.insert(i,m.LAYOUT)
    i=next(i for i,l in enumerate(rows) if l.startswith('E02_ACTUAL_NOTE_REOPENED '));rows.insert(i,m.LAYOUT)
    p.write_text('\n'.join(rows)+'\n');return rows
 def test_source(self):
    m.freeze(REF)
    expected=m.c.transform(m.c.existing(REPO))
    for h in (m.a.h,m.a.r.h,f.h):self.assertEqual(h.generate(h.pinned('e02-continuous-native-draft/E02ContinuousNoteTests.swift')),expected)
    for name in ('run.sh','seal.sh'):
       shell=m.shell(name);self.assertEqual(shell.replace((m.DIR+'/adapter.py').encode(),(m.V2_DIR+'/adapter.py').encode()),m.v2.shell(name));sp.run(['bash','-n'],input=shell,check=True)
 def test_full_synthetic_sender_receiver_and_negatives(self):
    with tempfile.TemporaryDirectory() as tmp:
       root=Path(tmp);rows=self.fixture(root);engine=m.engine(REF,False);legacy=m.original_engine(REF,False)
       def pack(result,who=engine):
          s=io.BytesIO();who.pack(root,s,result,'phone','123',REF);s.seek(0);return s
       def check(s,result):self.assertEqual(engine.check_bundle(s,'phone','123',REF),result)
       good=pack('pass');check(good,'pass');good.seek(0)
       with tarfile.open(fileobj=good,mode='r:') as t:
          binding=json.load(t.extractfile('manifest.json'))['native']['noteQuoteLayout']
          self.assertEqual(binding,dict(source=m.c.POST,scope='preliminaryAXOnly',opticalReview='pending',arms=['01-note','02-reopen']))
       for v in (m.v2.VERSION,'E02-CANVAS-ORDINARY-PHONE-NOTE-AX-3'):
          legacy.VERSION=v
          for result in ('pass','fail'):
             with self.assertRaisesRegex(ValueError,'manifest identity'):check(pack(result,legacy),result)
       p=root/'run.log'
       def write(lines):p.write_text('\n'.join(lines)+'\n')
       hits=[i for i,x in enumerate(rows) if x==m.LAYOUT];self.assertEqual(len(hits),2)
       missing=rows[:hits[0]]+rows[hits[0]+1:]
       wrong=[missing,rows[:hits[1]]+rows[hits[1]+1:],rows[:hits[0]]+[m.LAYOUT]+rows[hits[0]:],
              [x.replace('preliminaryAXOnly=true','preliminaryAXOnly=false') if x==m.LAYOUT else x for x in rows],
              [x+' optical=true' if x==m.LAYOUT else x for x in rows],
              missing+[m.LAYOUT],rows[:hits[0]]+rows[hits[0]+1:hits[1]]+[m.LAYOUT]+rows[hits[1]:],
              [x for x in rows if x!=m.marker()],rows+['E02_NOTE_AX_REJECT_BEGIN']]
       for altered in wrong:
          write(altered)
          with self.assertRaises(ValueError):pack('pass')
          # Simulate a sender with the old native predicate but a falsely
          # relabelled new receipt identity; independent receiver rejects.
          legacy.VERSION=m.VERSION
          with self.assertRaises(ValueError):check(pack('pass',legacy),'pass')
       write(rows);legacy.VERSION=m.VERSION
       with self.assertRaisesRegex(ValueError,'native pass binding mismatch'):check(pack('pass',legacy),'pass')
       # Old failure semantics remain: no positive evidence on any fail,
       # including honest first-arm/editor failure after preliminary layout.
       write(rows[:hits[0]+1]);fail=pack('fail');check(fail,'fail');fail.seek(0)
       with tarfile.open(fileobj=fail,mode='r:') as t:self.assertIsNone(json.load(t.extractfile('manifest.json'))['native'])
       # Original action and raw ledger cannot be replaced by new markers.
       for marker in ('E02_ACTUAL_NOTE_SAVED ','E02_ACTUAL_NOTE_REOPENED ','E02 ORIGINAL SAMPLE GATE OK ','E02_CLEANUP '):
          write([x for x in rows if not x.startswith(marker)])
          with self.assertRaises(ValueError):pack('pass')
       write(rows)
       for name in ('pts.txt','02-reopen.mp4','e02-record-binding.json','e02-build-binding.json'):
          target=root/name;raw=target.read_bytes();target.unlink()
          try:
             with self.assertRaises(ValueError):pack('pass')
          finally:target.write_bytes(raw)
if __name__=='__main__':unittest.main()
