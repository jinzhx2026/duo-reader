"""Actual frozen source generation plus full synthetic positive/failure receiver replay."""
import importlib.util,io,json,sys,tarfile,tempfile,unittest,subprocess as sp
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
import types
m=types.ModuleType('e02_note_ax');m.__file__=str(REPO/'ci/e02-note-ax-native-draft/adapter.py')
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
    return rows
 def test_source(self):
    m.freeze(REF)
    expected=m.c.transform(m.c.existing(REPO))
    for h in (m.a.h,m.a.r.h,f.h):self.assertEqual(h.generate(h.pinned('e02-continuous-native-draft/E02ContinuousNoteTests.swift')),expected)
    for name in ('run.sh','seal.sh'):
       shell=m.shell(name);self.assertEqual(shell.replace((m.DIR+'/adapter.py').encode(),(m.V2_DIR+'/adapter.py').encode()),m.v2.shell(name));sp.run(['bash','-n'],input=shell,check=True)
 def test_full_positive_and_failure(self):
    with tempfile.TemporaryDirectory() as tmp:
       root=Path(tmp);rows=self.fixture(root);engine=m.engine(REF,False);legacy=m.original_engine(REF,False)
       def pack(result,who=engine):
          s=io.BytesIO();who.pack(root,s,result,'phone','123',REF);s.seek(0);return s
       def check(s,result):self.assertEqual(engine.check_bundle(s,'phone','123',REF),result)
       check(pack('pass'),'pass');check(pack('fail'),'fail')
       with self.assertRaisesRegex(ValueError,'manifest identity'):engine.check_bundle(pack('fail',legacy),'phone','123',REF)
       p=root/'run.log'
       start=next(i for i,x in enumerate(rows) if x.startswith('E02_CAPTURE_ARM 01-note start '))
       sample=' hittable=false enabled=true exactQuote=true frame=-0.25,1,0,3.0 app=0,0,400,800'
       probe=[m.BEGIN,m.PREFIX+' role=quote count=1 exists=true'+sample,m.PREFIX+' role=heading count=1 exists=true'+sample.replace('exactQuote=true','exactQuote=false'),m.PREFIX+' role=editor count=0 exists=false',m.PREFIX+' role=scroll-0 count=1 exists=true'+sample.replace('exactQuote=true','exactQuote=false'),m.END]
       failure=rows[:start+1]+probe
       def write(lines):p.write_text('\n'.join(lines)+'\n')
       write(failure);self.assertEqual(m.diagnostic(root,REF)['arm'],'01-note')
       bundle=pack('fail');check(bundle,'fail');bundle.seek(0)
       with tarfile.open(fileobj=bundle,mode='r:') as t:self.assertIsNone(json.load(t.extractfile('manifest.json'))['native'])
       for bad in (probe[:-1],probe+probe,probe[:1]+list(reversed(probe[1:-1]))+probe[-1:], [x.replace('count=1 exists=true','count=2 exists=true') if 'scroll-0' in x else x for x in probe],[x.replace('frame=-0.25','frame=nan') for x in probe],[x.replace('enabled=true','enabled=YES') for x in probe],[x+' rawLabel=forbidden' if 'role=quote' in x else x for x in probe]):
          write(rows[:start+1]+bad)
          with self.assertRaises(ValueError):pack('fail')
          # A deliberately old unvalidated sender emitting the new identity
          # still cannot pass independent replay of malformed diagnostic rows.
          legacy.VERSION=m.VERSION
          with self.assertRaises(ValueError):check(pack('fail',legacy),'fail')
       write(failure+[rows[start+1]] if rows[start+1].startswith('E02_ACTUAL_NOTE_SAVED ') else failure+['E02_ACTUAL_NOTE_SAVED offset=12 original=1 font=20'])
       with self.assertRaises(ValueError):pack('fail')
       write(rows+probe)
       with self.assertRaisesRegex(ValueError,'rejected note AX'):pack('pass')
       write([x for x in rows if x!=m.marker()])
       with self.assertRaises(ValueError):pack('pass')
       second=next(i for i,x in enumerate(rows) if x.startswith('E02_CAPTURE_ARM 02-reopen start '))
       write(rows[:second+1]+probe);self.assertEqual(m.diagnostic(root,REF)['arm'],'02-reopen');check(pack('fail'),'fail')
if __name__=='__main__':unittest.main()
