"""Actual prepared source plus synthetic generated/native filelist negatives, never native acceptance."""
import copy,importlib.util,io,json,os,shutil,subprocess as sp,sys,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
SOURCE=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name).resolve()/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.root)],check=True);sp.run(['git','-C',str(cls.root),'checkout','-q','--detach',REF],check=True);folder=cls.root/'ci/e02-generated-scope-draft';cls.previous=Path.cwd();os.chdir(cls.root)
    sp.run(['python3','-I','-B','ci/combined35-compile-draft/run.py','prepare','--ref',REF],check=True,stdout=sp.DEVNULL);sp.run(['python3','-I','-B','ci/e02-continuous-host-draft/host.py','prepare',REF],check=True,stdout=sp.DEVNULL);folder.mkdir(exist_ok=True);shutil.copyfile(HERE/'adapter.py',folder/'adapter.py')
    s=importlib.util.spec_from_file_location('e02_v2_test_adapter',folder/'adapter.py');cls.a=importlib.util.module_from_spec(s);s.loader.exec_module(cls.a);g=cls.a.g;audit=g.load_audit(cls.root)
    for f,value in audit.EXPECTED.items():(cls.root/f).write_bytes(audit.canonical(value))
    pbx=cls.root/cls.a.BP;pbx.parent.mkdir();pbx.write_bytes(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = "Config/Share.plist"; E02ContinuousNoteTests.swift')
    cls.want=cls.a.required(REF);assert cls.want==cls.a.required_manifest(REF)
    for target,paths in cls.want.items():
     f=cls.root/'build/Build/Intermediates.noindex'/f'{target}.build/Objects-normal/arm64/list.SwiftFileList';f.parent.mkdir(parents=True);f.write_text('\n'.join(str(cls.root/n) for n in paths)+'\n')
 @classmethod
 def tearDownClass(cls):os.chdir(cls.previous);cls.tmp.cleanup()
 def test_actual_old_rejection_and_new_exact_scope(self):
    a=self.a;p,_=a.h.source_modules()
    with self.assertRaisesRegex(ValueError,'untracked scope'):a.h.verify_generated(p,self.root,REF)
    a.scope(REF);a.snapshot()
    extra=self.root/'Config/Unexpected.plist';extra.write_text('unexpected')
    try:
     with self.assertRaisesRegex(ValueError,'untracked scope'):a.scope(REF)
    finally:extra.unlink()
    path=self.root/'Config/Reader.plist';raw=path.read_bytes();path.write_bytes(raw+b'\n')
    try:
     with self.assertRaisesRegex(ValueError,'raw hash'):a.snapshot()
    finally:path.write_bytes(raw)
    product=self.root/'DuoReader/SpreadReader.swift';raw=product.read_bytes();product.write_bytes(raw+b'\n')
    try:
     with self.assertRaises(ValueError):a.scope(REF)
    finally:product.write_bytes(raw)
 def evidence(self):
    a=self.a;return dict(version=a.VERSION,commit=REF,case=a.h.CASE,sourceRoot=str(self.root),before=a.snapshot(),after=a.snapshot(),filelists=a.filelists(REF),required=self.want)
 def test_complete_filelists_and_replay(self):
    a=self.a;x=self.evidence();a.validate_evidence(x,REF)
    self.assertIn(a.TEST,self.want['DuoReaderUITests']);self.assertIn('Config/Inbox.swift',self.want['DuoReader']);self.assertEqual((len(self.want['DuoReader']),len(self.want['DuoReaderUITests'])),(82,17))
    for target in self.want:
     for bad in ('suffix','missing','extra'):
      value=copy.deepcopy(x);raw=a.g.decode_blob(x['filelists'][target],a.fl.LIMIT);first=raw.splitlines()[0];replacement=first+b'.bad' if bad=='suffix' else b'' if bad=='missing' else first+b'\n'+os.fsencode(str(self.root/'DuoReader/unknown.swift'));value['filelists'][target]=a.g.blob(raw.replace(first,replacement,1))
      with self.assertRaises(ValueError):a.validate_evidence(value,REF)
    value=copy.deepcopy(x);value['after']['pbx']=a.g.blob(a.g.decode_blob(value['after']['pbx'],a.g.MAX_PBX)+b'\n')
    with self.assertRaisesRegex(ValueError,'drift'):a.validate_evidence(value,REF)
    with self.assertRaises(ValueError):a.validate_evidence(x,'0'*40)
 def test_original_shell_derivation_and_receipt_isolation(self):
    a=self.a
    for name,old,new in [('run.sh',b'adapter=ci/e02-continuous-host-draft/host.py',b'adapter=ci/e02-generated-scope-draft/adapter.py'),('seal.sh',b'ci/e02-continuous-host-draft/receipt.py pack',b'ci/e02-generated-scope-draft/adapter.py pack')]:
     raw=a.derived_shell(name);self.assertEqual(raw.replace(new,old),a.pinned('e02-continuous-host-draft/'+name));sp.run(['bash','-n'],input=raw,check=True)
    old=a.r.engine(REF,False);new=a.engine(REF,False);self.assertEqual(old.VERSION,'E02-CANVAS-1');self.assertEqual(new.VERSION,'E02-CANVAS-2');self.assertEqual(new.ALLOWED-old.ALLOWED,{a.BUILD});self.assertEqual(old.ALLOWED-new.ALLOWED,set());self.assertEqual(new.CASES,old.CASES)
 def test_new_receipt_requires_real_evidence_and_original_binding(self):
    a=self.a;raw=a.g.canonical(self.evidence())
    with tempfile.TemporaryDirectory() as folder:
     root=Path(folder);m=a.engine(REF,False)
     for name in m.ALLOWED:(root/name).write_bytes(b'synthetic-not-native')
     (root/a.BUILD).write_bytes(raw);marker='E02 GENERATED BUILD OK '+a.sha(raw);log=root/'run.log';log.write_text('E02_CREATED synthetic\n'+marker+'\nE02_CAPTURE_CASE synthetic\n')
     # Mock only old native binding, retaining new receipt sender/receiver
     # and new full build-evidence validation. No original native pass claim.
     with patch.object(a.r.h,'binding',return_value=({'syntheticOnly':True},{})) as original:
      stream=io.BytesIO();m.pack(root,stream,'pass','phone','1',REF);stream.seek(0);self.assertEqual(m.check_bundle(stream,'phone','1',REF),'pass');self.assertEqual(original.call_count,2)
      old=a.r.engine(REF,False);stream.seek(0)
      with self.assertRaises(ValueError):old.check_bundle(stream,'phone','1',REF)
      log.write_text(marker+'\nE02_CREATED synthetic\nE02_CAPTURE_CASE synthetic\n')
      with self.assertRaises(ValueError):m.pack(root,io.BytesIO(),'pass','phone','1',REF)
      (root/a.BUILD).unlink();log.write_text('E02_CREATED synthetic\n'+marker+'\nE02_CAPTURE_CASE synthetic\n')
      with self.assertRaises(ValueError):m.pack(root,io.BytesIO(),'pass','phone','1',REF)
      stream=io.BytesIO();m.pack(root,stream,'fail','phone','1',REF);stream.seek(0);self.assertEqual(m.check_bundle(stream,'phone','1',REF),'fail')
if __name__=='__main__':unittest.main()
