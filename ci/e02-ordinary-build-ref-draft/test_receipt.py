"""Full synthetic existing original/state/build and new ref/UUID receipt replay."""
import importlib.util,io,json,sys,tempfile,types,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
a=types.ModuleType('e02_ref_fixture');a.__file__=str(REPO/'ci/e02-ordinary-build-ref-draft/adapter.py')
exec(compile((HERE/'adapter.py').read_bytes(),a.__file__,'exec'),a.__dict__)
saved=sys.argv[:];sys.argv=[sys.argv[0],str(REPO),REF]
spec=importlib.util.spec_from_file_location('e02_span_fixture',REPO/'ci/e02-generated-span-draft/test_span.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f);sys.argv=saved
a.old.configure_all();a.old.configure(f.h)
class Tests(unittest.TestCase):
 def fixture(self,root):
  f.Tests().fixture(root,(79,79));f.Tests().add_synthetic_build(root)
  span=a.old.s.coverage(root,prepared=False);p=root/'run.log';rows=p.read_text().splitlines()
  i=next(i for i,l in enumerate(rows) if l.startswith('E02_CAPTURE_EXPERIMENT '));rows.insert(i+1,a.old.marker())
  i=next(i for i,l in enumerate(rows) if l.startswith('E02_CREATED '));created=json.loads((root/'created.json').read_text());marker=a.MARK+json.dumps(dict(commit=REF,uuid=created['uuid']),sort_keys=True,separators=(',',':'));rows.insert(i+1,marker)
  rows.append(a.old.s.MARK+a.old.a.g.canonical(span).decode());p.write_text('\n'.join(rows)+'\n')
  return marker
 def test_full_synthetic_replay_and_version_isolation(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);marker=self.fixture(root);m=a.engine(REF,False);old=a.original_engine(REF,False)
   self.assertEqual(m.VERSION,a.VERSION);self.assertNotEqual(m.VERSION,old.VERSION)
   stream=io.BytesIO();m.pack(root,stream,'pass','phone','123',REF);stream.seek(0);self.assertEqual(m.check_bundle(stream,'phone','123',REF),'pass')
   stream.seek(0)
   with self.assertRaisesRegex(ValueError,'manifest identity'):old.check_bundle(stream,'phone','123',REF)
   for result in ('pass','fail'):
    legacy=io.BytesIO();old.pack(root,legacy,result,'phone','123',REF);legacy.seek(0)
    with self.assertRaisesRegex(ValueError,'manifest identity'):m.check_bundle(legacy,'phone','123',REF)
   p=root/'run.log';raw=p.read_text();created=json.loads((root/'created.json').read_text())
   for wrong in (raw.replace(marker+'\n',''),raw.replace(marker,marker+'\n'+marker),raw.replace(marker,marker.replace(REF,'a'*40)),raw.replace(marker,marker.replace(created['uuid'],'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa')),raw.replace(marker+'\n','')+marker+'\n'):
    p.write_text(wrong)
    with self.assertRaisesRegex(ValueError,'exact build ref/UUID binding marker'):m.pack(root,io.BytesIO(),'pass','phone','123',REF)
   # Failure receipt remains fail/native null; no success binding required.
   fail=io.BytesIO();m.pack(root,fail,'fail','phone','123',REF);fail.seek(0);self.assertEqual(m.check_bundle(fail,'phone','123',REF),'fail')
   import tarfile
   fail.seek(0)
   with tarfile.open(fileobj=fail,mode='r:') as t:self.assertIsNone(json.load(t.extractfile('manifest.json'))['native'])
if __name__=='__main__':unittest.main()
