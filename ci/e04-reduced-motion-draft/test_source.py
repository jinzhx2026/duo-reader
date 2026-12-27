"""Exact actual combined36 reconstruction, E04 source apply/reverse, projected pure policy truth table."""
import importlib.util,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
SOURCE=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name).resolve()/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.root)],check=True);sp.run(['git','-C',str(cls.root),'checkout','-q','--detach',REF],check=True)
    folder=cls.root/'ci/e04-reduced-motion-draft';folder.mkdir(exist_ok=True)
    for n in ('README.md','prepare.py','test_source.py','e04-quiet-motion.patch','StudyMotionChecks.swift'):shutil.copyfile(HERE/n,folder/n)
    if sp.check_output(['git','-C',str(cls.root),'status','--porcelain','--untracked-files=all','--',str(folder)]):
     sp.run(['git','-C',str(cls.root),'add','--',str(folder)],check=True);sp.run(['git','-C',str(cls.root),'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','offline E04 source only'],check=True)
    cls.ref=sp.check_output(['git','-C',str(cls.root),'rev-parse','HEAD']).decode().strip();cls.previous=Path.cwd();os.chdir(cls.root)
    sp.run(['python3','-I','-B','ci/combined36-purge-filelist-draft/run.py','prepare','--ref',cls.ref],check=True,stdout=sp.DEVNULL)
    s=importlib.util.spec_from_file_location('e04_test_prepare',folder/'prepare.py');cls.a=importlib.util.module_from_spec(s);s.loader.exec_module(cls.a)
    _,_,_,_,_,final,_=cls.a.reconstruct(cls.root,cls.ref);cls.original={n:bytes(raw) for n,raw in final.items()};cls.source={n:(cls.root/n).read_bytes() for n in cls.a.PRE}
 @classmethod
 def tearDownClass(cls):os.chdir(cls.previous);cls.tmp.cleanup()
 def undo(self):
    a=self.a
    if all(a.sha((self.root/n).read_bytes())==h for n,h in a.POST.items()):
     a.git(self.root,'apply','--reverse',a.PATCH)
     for n in a.POST:(self.root/n).chmod(0o644)
 def test_exact_38_and_reverse(self):
    a=self.a
    try:
     result=a.prepare(self.root,self.ref);self.assertEqual(result,a.verify_after(self.root,self.ref));self.assertEqual(result['sourcePaths'],38);self.assertEqual(result['changed'],a.POST);self.assertEqual(result['productMap'],a.NEW_MAP)
     for n,raw in self.original.items():self.assertEqual((self.root/n).read_bytes(),raw)
     for n,h in a.POST.items():self.assertEqual(a.sha((self.root/n).read_bytes()),h)
    finally:self.undo()
    for n,raw in self.source.items():self.assertEqual((self.root/n).read_bytes(),raw)
 def test_actual_old_policy_omission_and_new_projection(self):
    a=self.a;oldNote=self.source[a.NOTE].decode();oldSky=self.source[a.SKY].decode()
    self.assertIn(r'@Environment(\.accessibilityReduceMotion) private var reduced',oldNote)
    self.assertIn(r'@Environment(\.accessibilityReduceMotion) private var still',oldSky)
    self.assertNotIn('desk.quiet',oldNote);self.assertNotIn('desk.quiet',oldSky)
    # Existing exact combined36 service desk + ReaderScreen already acknowledge both.
    self.assertIn('deskSwitch("减弱馆内动效", $quiet, "desk-quiet")',(self.root/'DuoReader/LampSettings.swift').read_text())
    self.assertIn('deviceReduced || quietDesk',(self.root/'DuoReader/ReaderScreen.swift').read_text())
    try:
     a.prepare(self.root,self.ref);note=(self.root/a.NOTE).read_text();sky=(self.root/a.SKY).read_text()
     for src in (note,sky):
      self.assertIn('@AppStorage("desk.quiet") private var quietDesk = false',src)
      self.assertIn('StudyMotionPolicy.suppress(systemReduced: deviceReduced, quiet: quietDesk)',src)
     self.assertIn('.transition(reduced ? .identity : .scale.combined(with: .opacity))',note)
     self.assertIn('withAnimation(reduced ? nil : .spring(duration: 0.46)) { starred.toggle() }',note)
     self.assertIn('TimelineView(.animation(minimumInterval: 1.0/24, paused: still))',sky)
     self.assertIn('let t = still ? 0 : tick.date.timeIntervalSinceReferenceDate',sky)
     self.assertIn('if connected && !still {',sky)
     # Source projection of actual extracted expression, no Swift interpreter or OS/native claim.
     code=a.extract_policy(self.root,self.ref).decode();expr=code.splitlines()[2].strip();self.assertEqual(expr,'systemReduced || quiet')
     for system,quiet,expected in ((False,False,False),(False,True,True),(True,False,True),(True,True,True)):
      self.assertEqual(eval(expr.replace('||','or'),{'__builtins__':{}},{'systemReduced':system,'quiet':quiet}),expected)
     with tempfile.TemporaryDirectory() as d:
      out=Path(d).resolve()/'pure';proof=a.write_pure(self.root,self.ref,out);self.assertEqual((out/'Policy.swift').read_text(),code);self.assertEqual(a.sha((out/'StudyMotionChecks.swift').read_bytes()),a.FIXTURE_SHA)
      self.assertEqual(proof['policySHA256'],a.sha(code.encode()))
    finally:self.undo()
 def test_negative_scope_patch_and_fixture(self):
    a=self.a
    for n in (*a.PRE,a.PATCH,a.FIXTURE,'DuoReader/LibraryTexts.swift'):
     p=self.root/n;raw=p.read_bytes();p.write_bytes(raw+b'\n')
     try:
      with self.subTest(path=n),self.assertRaises((ValueError,RuntimeError,sp.CalledProcessError)):a.prepare(self.root,self.ref)
     finally:p.write_bytes(raw)
    extra=self.root/'DuoReader/E04Unexpected.swift';extra.write_text('// unexpected\n')
    try:
     with self.assertRaises((ValueError,RuntimeError)):a.prepare(self.root,self.ref)
    finally:extra.unlink()
if __name__=='__main__':unittest.main()
