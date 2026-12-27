"""Exact native source preparation and synthetic full receipt boundary only."""
import importlib.util,io,os,shutil,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent;DIR='ci/e02-unscaled-phone-native-draft'
# For isolated source package before commit, bind loader file path to its future exact location.
a=types.ModuleType('ordinary_native_test');a.__file__=str(REPO/DIR/'adapter.py');exec(compile((HERE/'adapter.py').read_bytes(),a.__file__,'exec'),a.__dict__)
saved=sys.argv[:];sys.argv=[sys.argv[0],str(REPO),REF]
spec=importlib.util.spec_from_file_location('original_span_fixture',REPO/'ci/e02-generated-span-draft/test_span.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f);sys.argv=saved
a.configure_all();a.configure(f.h)
class Tests(unittest.TestCase):
 def test_exact_actual_prepared(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True);sp.run(['git','-C',str(root),'checkout','-q','--detach',REF],check=True)
   dest=root/DIR;dest.mkdir(exist_ok=True)
   shutil.copyfile(HERE/'adapter.py',dest/'adapter.py')
   if sp.check_output(['git','-C',str(root),'status','--porcelain','--',DIR]):
    sp.run(['git','-C',str(root),'add',DIR],check=True);sp.run(['git','-C',str(root),'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','isolated source test'],check=True)
   ref=sp.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip()
   sp.run(['python3','-I','-B','ci/combined35-compile-draft/run.py','prepare','--ref',ref],cwd=root,check=True)
   r=sp.run(['python3','-I','-B',DIR+'/adapter.py','prepare',ref],cwd=root,capture_output=True,text=True)
   self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(r.stdout.splitlines()[-1],a.marker())
   self.assertEqual(a.sha((root/'DuoReaderUITests/E02ContinuousNoteTests.swift').read_bytes()),a.GENERATED)
   self.assertEqual(a.sha((root/'ci/record_shelf76.py').read_bytes()),a.a.h.REC_POST)
   self.assertEqual(a.sha((root/'ci/phone_decode.swift').read_bytes()),a.a.h.DEC_POST)
   for n in ('run.sh','seal.sh'):
    v=a.derived_shell(n);self.assertEqual(v.replace(b'ci/e02-unscaled-phone-native-draft/adapter.py',b'ci/e02-canvas-geometry-native-draft/adapter.py'),a.old.derived_shell(n));sp.run(['bash','-n'],input=v,check=True)
 def fixture(self,root):
  f.Tests().fixture(root,(79,79));f.Tests().add_synthetic_build(root)
  span=a.s.coverage(root,prepared=False);p=root/'run.log';rows=p.read_text().splitlines()
  i=next(i for i,l in enumerate(rows) if l.startswith('E02_CAPTURE_EXPERIMENT '));rows.insert(i+1,a.marker());rows.append(a.s.MARK+a.a.g.canonical(span).decode());p.write_text('\n'.join(rows)+'\n')
 def test_full_synthetic_success_and_failure_identity(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);self.fixture(root);m=a.engine(REF,False)
   self.assertEqual(m.identity('phone','123',REF)['generatedTest'],a.GENERATED);self.assertEqual(m.VERSION,a.VERSION)
   stream=io.BytesIO();m.pack(root,stream,'pass','phone','123',REF);stream.seek(0);self.assertEqual(m.check_bundle(stream,'phone','123',REF),'pass')
   stream.seek(0)
   same=a.a.r.h.GENERATED;a.a.r.h.GENERATED=a.old.GENERATED
   try:old=a.old.engine(REF,False)
   finally:a.a.r.h.GENERATED=same
   with self.assertRaisesRegex(ValueError,'manifest identity'):old.check_bundle(stream,'phone','123',REF)
   legacy=io.BytesIO();old.pack(root,legacy,'fail','phone','123',REF);legacy.seek(0)
   with self.assertRaisesRegex(ValueError,'manifest identity'):m.check_bundle(legacy,'phone','123',REF)
   log=root/'run.log';raw=log.read_text()
   for altered in (raw.replace(a.marker()+'\n',''),raw.replace(a.marker(),a.marker()+'\n'+a.marker()),raw+'E02_CANVAS_GEOMETRY_REJECT reason=width\n',raw+a.old.marker()+'\n'):
    log.write_text(altered)
    with self.assertRaisesRegex(ValueError,'ordinary phone source success marker'):m.pack(root,io.BytesIO(),'pass','phone','123',REF)
   # A failed diagnostic remains authenticated failure, not a positive binding.
   stream=io.BytesIO();m.pack(root,stream,'fail','phone','123',REF);stream.seek(0);self.assertEqual(m.check_bundle(stream,'phone','123',REF),'fail')
if __name__=='__main__':unittest.main()
