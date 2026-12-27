"""Exact V4 passive observer candidate and synthetic failure evidence only."""
import contextlib,hashlib,importlib.util,io,json,os,plistlib,shutil,subprocess as sp,sys,tempfile,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
DIR='ci/a06-owned-cold-native-v4-picker-diagnostic-draft'
import failure_ledger as ledger
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*a):return sp.check_output(['git','-C',str(root),*a],timeout=90)
def fixture(root,u):
 container=root/'Library/Developer/CoreSimulator/Devices'/u/'data/Containers/Data/Application'/str(uuid.uuid4()).upper()
 (container/'tmp').mkdir(parents=True);(container/'Library/Application Support').mkdir(parents=True)
 (container/'.com.apple.mobile_container_manager.metadata.plist').write_bytes(plistlib.dumps(dict(MCMMetadataIdentifier=ledger.BUNDLE)))
 return container
def fake(path,u):
 def query(args,**kw):
  assert args==['xcrun','simctl','get_app_container',u,ledger.BUNDLE,'data']
  assert kw=={'stderr':sp.DEVNULL,'text':True,'timeout':8}
  return str(path)+'\n'
 return query
class LedgerTests(unittest.TestCase):
 def test_partial_fixed_observations_and_readonly(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();u=str(uuid.uuid4()).upper();data=fixture(root,u);log=root/'run.log';log.write_text('A06_CREATED_UUID '+u+'\n')
   markers=data/'tmp'
   for n,value in (('d09-created',b'\x01'),('d09-selected',b'other'),('d09-a06-request-entered',b'\x01'),('d09-a06-shelf-onDismiss',b'bad'),('d09-a06-delegate-cancel',b'\x01'),('d09-a06-request-accepted',b'\x01')):(markers/n).write_bytes(value)
   (data/'Library/Application Support/a06-files-observed').write_bytes(b'duplicate')
   # A symlink and an external hardlink cannot represent valid marker bytes.
   outside=root/'outside';outside.write_bytes(b'\x01')
   (markers/'d09-handoff').symlink_to(outside)
   os.link(outside,markers/'d09-a06-delegate-pick')
   before={p.name:p.lstat().st_mtime_ns for p in markers.iterdir()}
   report=ledger.shape(ledger.collect(True,False,u,log,root,fake(data,u)))
   self.assertEqual(report['container'],'verified')
   self.assertEqual(report['markers'],dict(handoff='malformed',created='present',cancelled='absent',dismissed='absent',selected='other',**{'request-entered':'present','request-accepted':'present','shelf-onDismiss':'malformed','picker-representable-onAppear':'absent','picker-representable-onDisappear':'absent','delegate-cancel':'present','delegate-pick':'malformed','files-observed':'duplicate'}))
   self.assertEqual(before,{p.name:p.lstat().st_mtime_ns for p in markers.iterdir()});self.assertEqual(outside.read_bytes(),b'\x01')
   encoded=ledger.canonical(report)
   self.assertNotIn(str(root),encoded);self.assertNotIn(u,encoded);self.assertNotIn('bad',encoded)
   self.assertTrue(report['recordFailed']);self.assertFalse(report['collectFailed'])
 def test_wrong_uuid_creation_metadata_and_ancestor_reject(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();u=str(uuid.uuid4()).upper();data=fixture(root,u);log=root/'run.log';log.write_text('A06_CREATED_UUID '+u+'\n')
   def check(q=fake(data,u),uid=u):
    return ledger.collect(False,True,uid,log,root,q)
   wrong=fixture(root,str(uuid.uuid4()).upper())
   self.assertEqual(check(fake(wrong,u))['container'],'malformed')
   log.write_text('A06_CREATED_UUID '+u+'\nA06_CREATED_UUID '+u+'\n')
   self.assertEqual(check()['container'],'malformed')
   log.write_text('A06_CREATED_UUID '+u+'\nA06_CLEANUP {}\n')
   self.assertEqual(check()['container'],'malformed')
   log.write_text('A06_CREATED_UUID '+u+'\n')
   meta=data/'.com.apple.mobile_container_manager.metadata.plist';meta.write_bytes(plistlib.dumps(dict(MCMMetadataIdentifier='com.other')))
   r=check();self.assertEqual(r['container'],'malformed');self.assertEqual(set(r['markers'].values()),{'unavailable'})
   meta.write_bytes(plistlib.dumps(dict(MCMMetadataIdentifier=ledger.BUNDLE)))
   self.assertEqual(check()['container'],'verified')
   # Linked application ancestor is rejected, even if it resolves to a data directory.
   app_root=data.parent;linked=root/'alternate';app_root.rename(linked);app_root.symlink_to(linked,target_is_directory=True)
   self.assertEqual(check()['container'],'malformed')
 def test_missing_or_unsafe_directories_bounded_values(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();u=str(uuid.uuid4()).upper();data=fixture(root,u);log=root/'run.log';log.write_text('A06_CREATED_UUID '+u+'\n')
   tmp=data/'tmp';tmp.rmdir()
   r=ledger.collect(True,True,u,log,root,fake(data,u));self.assertEqual(r['markers']['handoff'],'unavailable');self.assertEqual(r['markers']['files-observed'],'absent')
   tmp.mkdir();(tmp/'d09-handoff').write_bytes(b'\x01'*65);(tmp/'d09-a06-request-entered').write_bytes(b'')
   # A FIFO cannot block this read-only bounded inventory.
   os.mkfifo(tmp/'d09-a06-request-accepted')
   r=ledger.collect(True,False,u,log,root,fake(data,u))
   self.assertEqual([r['markers'][n] for n in ('handoff','request-entered','request-accepted')],['malformed']*3)
   def timeout(*a,**kw):raise sp.TimeoutExpired('simctl',8)
   r=ledger.collect(True,False,u,log,root,timeout);self.assertEqual(r['container'],'unavailable')
   self.assertEqual(set(r['markers'].values()),{'unavailable'})
   with self.assertRaises(ledger.Malformed):ledger.collect(False,False,u,log,root,fake(data,u))
class SourceTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.t=tempfile.TemporaryDirectory();cls.root=Path(cls.t.name).resolve()/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(cls.root)],check=True)
  ref=git(REPO,'rev-parse','HEAD').decode().strip();git(cls.root,'checkout','-q','--detach',ref)
  dest=cls.root/DIR
  if not dest.exists():
   dest.mkdir()
   for n in ('README.md','source_diag.py','diag.py','failure_ledger.py','picker-diagnostic.patch','run.sh','test_diag.py'):shutil.copyfile(HERE/n,dest/n)
   git(cls.root,'add',DIR);git(cls.root,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','synthetic picker diagnosis source only')
  cls.ref=git(cls.root,'rev-parse','HEAD').decode().strip();cls.dest=dest
  sys.path[:0]=[str(dest),str(cls.root/'ci')]
  import source_diag as source,diag as diag,test_d09_original_gate as synthetic
  cls.source=source;cls.gate=diag;cls.synthetic=synthetic
 @classmethod
 def tearDownClass(cls):cls.t.cleanup()
 def test_actual_source_and_strict_native33_build_proxy(self):
  root=self.root;s=self.source;cwd=Path.cwd()
  try:
   os.chdir(root)
   sp.run([sys.executable,'-I','-B',str(self.dest/'source_diag.py'),'prepare','--ref',self.ref],check=True,timeout=180)
   _,g,first,m,initial,final,capture=s.reconstruct(root,self.ref,True)
   self.assertEqual(len(final),33);self.assertEqual(s.mapsha({n:sha(b) for n,b in final.items()}),s.FINAL_MAP)
   self.assertEqual({n for n in s.NEW if s.NEW[n]!=s.src4.NEW[n]},set(s.POST))
   self.assertEqual(sha((root/s.src4.legacy.TEST_PATH).read_bytes()),s.src4.FIXTURE)
   for n,b in capture.items():self.assertEqual((root/n).read_bytes(),b)
   h=Path(self.t.name).resolve()/'precision.swift';s.src4.host_source(root,self.ref,final,g,h);self.assertEqual(sha(h.read_bytes()),s.src4.HOST_SHA)
   for n in s.POST:self.assertEqual((root/n).read_bytes(),final[n])
   p=root/'DuoReader.xcodeproj';p.mkdir();(p/'project.pbxproj').write_text('INFOPLIST_FILE = "Config/Reader.plist";\nINFOPLIST_FILE = "Config/Share.plist";\n')
   for n,v in first.audit.EXPECTED.items():(root/n).write_bytes(plistlib.dumps(v))
   proof=root/'citation-proof';proof.mkdir();prior=s.verify_generated(root,self.ref);(proof/'a06-generated.json').write_text(json.dumps(prior))
   product=root/'build/Build/Products/Debug-iphonesimulator'
   for n in ('DuoReader.app/DuoReader','DuoReader.app/PlugIns/BookShare.appex/BookShare','DuoReaderUITests.xctest/DuoReaderUITests'):
    f=product/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b'synthetic binary presence only')
   inter=root/'build/Build/Intermediates.noindex'
   for target,prefix in (('DuoReader','DuoReader/'),('DuoReaderUITests','DuoReaderUITests/')):
    f=inter/(target+'.build/Objects-normal/arm64/Files.SwiftFileList');f.parent.mkdir(parents=True);f.write_text('\n'.join(sorted(str((root/n).resolve()) for n in final if n.startswith(prefix)))+'\n')
   self.gate.configure();report=self.gate.v4.old.build_report(root,self.ref)
   self.assertEqual({t:v['required'] for t,v in report['filelists'].items()},{'DuoReader':31,'DuoReaderUITests':2})
   (proof/'run.log').write_text('A06_V2_COMPILED '+self.gate.v4.canonical(report)+'\n');self.gate.v4.old.report_built(root,self.ref,final=True)
   # Any observer or kept V4 source drift fails strict actual source audit.
   for n in (s.LIBRARY,s.SHELF,s.src4.legacy.TEST_PATH):
    f=root/n;b=f.read_bytes();f.write_bytes(b+b'\n')
    with self.assertRaises(RuntimeError):self.gate.v4.old.build_report(root,self.ref)
    f.write_bytes(b)
   # Whole compiler records, not substring.
   sf=inter/'DuoReader.build/Objects-normal/arm64/Files.SwiftFileList';raw=sf.read_text();sf.write_text(raw.replace(str((root/s.LIBRARY).resolve()),str((root/s.LIBRARY).resolve())+'.disabled'))
   with self.assertRaises(RuntimeError):self.gate.v4.old.build_report(root,self.ref)
  finally:
   os.chdir(cwd);git(root,'reset','--hard',self.ref);git(root,'clean','-fd','--','DuoReader','DuoReaderUITests','Config','DuoReader.xcodeproj','citation-proof','build')
 def test_exact_runner_preserves_v4_and_failure_before_cleanup(self):
  p=HERE/'run.sh';new=p.read_text();old=(REPO/'ci/a06-owned-cold-native-v4-draft/run.sh').read_text()
  a=new.index('rc=0\nrecord_failed=0');b=new.index('python3 -I -B "$bound" 120 xcrun xcresulttool get test-results summary',a)
  oa=old.index('rc=0\n');ob=old.index('python3 -I -B "$bound" 120 xcrun xcresulttool get test-results summary',oa)
  self.assertIn('record "$1" || { rc=1; record_failed=1; }',new[a:b]);self.assertIn('collect || { rc=1; collect_failed=1; }',new[a:b]);self.assertIn('if [[ "$record_failed" = 1 || "$collect_failed" = 1 ]]',new[a:b]);self.assertLess(b,new.index('test "$rc" = 0',b))
  restored=(new[:a]+old[oa:ob]+new[b:]).replace(DIR+'/source_diag.py','ci/a06-owned-cold-native-v4-draft/source_v4.py').replace(DIR+'/diag.py','ci/a06-owned-cold-native-v4-draft/v4.py')
  self.assertEqual(restored,old);sp.run(['bash','-n',str(p)],check=True)
 def test_old_strict_v4_positive_gate_rejects_failure_ledger(self):
  # Reuse actual V4 synthetic fixture builder, not an old native receipt.
  # Load exact old test module with harmless argument for its import.
  path=self.root/'ci/a06-owned-cold-native-v4-draft/test_v4.py';prior=sys.argv[:];sys.argv.insert(1,str(self.root))
  import importlib.util
  try:spec=importlib.util.spec_from_file_location('old_v4_synth',path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
  finally:sys.argv[:]=prior
  # Builder uses the diagnostic configuration; only source/terminal marker
  # identities differ from actual V4. All precision/original checks event data unchanged.
  v=self.gate.v4;builder=mod.Tests();builder.v=v;builder.t=self.synthetic
  f=builder.receipt(80);self.addCleanup(builder.doCleanups)
  log=f.out/'run.log';raw=log.read_text()
  raw=raw.replace('A06_SOURCE_PREPARED '+self.source.src4.EXPERIMENT,'A06_SOURCE_PREPARED '+self.source.EXPERIMENT)
  log.write_text(raw)
  with contextlib.redirect_stdout(io.StringIO()) as out:self.gate.validate(f.out)
  self.assertIn(self.gate.MARKER,out.getvalue());log.write_text(raw+out.getvalue());f.manifest()
  original,span,precision=self.gate.binding(f.out,'123','a'*40)
  self.assertEqual(original['mode'],'manifest-bound-replay');self.assertEqual(span['02-import']['decodedSpan'],188);self.assertEqual(precision['steps'][-1]['percent'],82)
  valid=log.read_text();fail=ledger.empty(True,False,'unavailable')
  log.write_text(valid+ledger.PREFIX+ledger.canonical(fail)+'\n');f.manifest()
  with self.assertRaisesRegex(RuntimeError,'failure-only picker ledger'):self.gate.binding(f.out,'123','a'*40)
  log.write_text(valid.replace(self.gate.MARKER,'A06_REAL_FILES_COLD_APPEARANCE_V4_PASS'));f.manifest()
  with self.assertRaises(RuntimeError):self.gate.binding(f.out,'123','a'*40)
if __name__=='__main__':unittest.main()
