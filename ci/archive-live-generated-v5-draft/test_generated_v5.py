"""Exact generated plist source boundary, raw receipt replay, and mocked lifecycle flow."""
import copy,hashlib,io,json,os,subprocess,sys,tarfile,tempfile,time,types,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import generated as g
import lifecycle as l
import structural as s
import run as r
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
FOLDER='ci/archive-live-generated-v5-draft'
class StopBeforeArtifacts(RuntimeError):pass
class Tests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.top=Path(self.temp.name).resolve()
  self.out=self.top/'out';self.out.mkdir(mode=0o700);self.audit=g.load_audit(REPO)
  self.created=dict(event='created',udid=str(uuid.uuid4()).upper(),name='DuoArchive-'+str(uuid.uuid4()),epoch=time.time()-2)
 def put(self,path,raw):
  path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);path.chmod(0o600)
 def generate_fixture(self,build):
  for path,value in self.audit.EXPECTED.items():self.put(build/path,self.audit.canonical(value))
  self.put(build/'DuoReader.xcodeproj/project.pbxproj',b'INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = "Config/Share.plist";\n')
 def small_fixture(self):
  build=self.top/'small';build.mkdir();self.put(build/'project.yml',(REPO/'project.yml').read_bytes());self.generate_fixture(build);return build
 def manifest(self):
  raw=s.canonical({'syntheticOnly':True});self.put(self.out/'source-manifest.json',raw);self.put(self.out/'lifecycle.json',s.canonical(dict(udid=self.created['udid'],name=self.created['name'],events=[self.created],diagnosticCompleted=False)));return s.sha(raw)
 def stage(self,build,name,source,prior=None):
  raw,doc=g.capture(REPO,build,name,source,self.created,prior);self.put(self.out/name,raw);return doc
 def test_exact_known_raw_and_refs(self):
  build=self.small_fixture();source=self.manifest();before=self.stage(build,g.BEFORE,source)
  after=self.stage(build,g.AFTER,source,before)
  self.assertEqual(before['plists'],after['plists'])
  self.assertEqual({p:(v['bytes'],v['sha256']) for p,v in before['plists'].items()},g.EXPECTED)
  self.assertEqual(g.validate((self.out/g.AFTER).read_bytes(),g.AFTER,source,before,self.audit),after)
  with self.assertRaises(ValueError):g.validate((self.out/g.AFTER).read_bytes(),g.AFTER,'0'*64,before,self.audit)
  self.put(build/'DuoReader.xcodeproj/project.pbxproj',b'INFOPLIST_FILE = Config/Reader.plist;')
  with self.assertRaisesRegex(ValueError,'missing plist ref'):g.capture(REPO,build,g.AFTER,source,self.created,before)
  for fake in (b'/* INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist; */',b'OTHER = "INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;";'):
   self.put(build/'DuoReader.xcodeproj/project.pbxproj',fake)
   with self.assertRaisesRegex(ValueError,'missing plist ref'):g.capture(REPO,build,g.AFTER,source,self.created,before)
  self.put(build/'DuoReader.xcodeproj/project.pbxproj',b'// comment\nINFOPLIST_FILE = Config/Reader.plist; /* x */ INFOPLIST_FILE = "Config/Share.plist";')
  g.capture(REPO,build,g.AFTER,source,self.created,before)
 def test_generated_wrong_semantic_raw_duplicate_symlink(self):
  build=self.small_fixture();source=self.manifest();p=build/'Config/Reader.plist';original=p.read_bytes()
  wrong=copy.deepcopy(self.audit.EXPECTED['Config/Reader.plist']);wrong['CFBundleDisplayName']='incorrect'
  self.put(p,self.audit.canonical(wrong))
  with self.assertRaisesRegex(ValueError,'semantics'):g.capture(REPO,build,g.BEFORE,source,self.created)
  self.put(p,original+b'\n')
  with self.assertRaisesRegex(ValueError,'raw hash'):g.capture(REPO,build,g.BEFORE,source,self.created)
  self.put(p,original.replace(b'<dict>',b'<dict><key>CFBundleDisplayName</key><string>duplicate</string>',1))
  with self.assertRaises(ValueError):g.capture(REPO,build,g.BEFORE,source,self.created)
  p.unlink();p.symlink_to(build/'Config/Share.plist')
  with self.assertRaises(ValueError):g.capture(REPO,build,g.BEFORE,source,self.created)
 def test_strict_scope_before_and_after(self):
  build=self.top/'prepared';manifest=l.prepare(REPO,build)
  l.check_manifest(build,manifest)
  self.generate_fixture(build)
  with self.assertRaisesRegex(ValueError,'unexpected formal input Config'):l.check_manifest(build,manifest)
  l.check_manifest(build,manifest,generated=True)
  extra=build/'Config/Unexpected.plist';self.put(extra,b'extra')
  with self.assertRaisesRegex(ValueError,'Config/Unexpected.plist'):l.check_manifest(build,manifest,generated=True)
  extra.unlink();(build/'DuoReader/unknown-empty').mkdir()
  with self.assertRaisesRegex(ValueError,'DuoReader/unknown-empty'):l.check_manifest(build,manifest,generated=True)
  (build/'DuoReader/unknown-empty').rmdir();p=build/'Config/Share.plist';p.unlink()
  with self.assertRaisesRegex(ValueError,'Config/Share.plist'):l.check_manifest(build,manifest,generated=True)
  self.generate_fixture(build);p=build/'DuoReader/LibraryView.swift';self.put(p,p.read_bytes()+b'\n// drift')
  with self.assertRaisesRegex(ValueError,'prepared source drift DuoReader/LibraryView.swift'):l.check_manifest(build,manifest,generated=True)
 def exercise_lifecycle(self,mutation):
  # Exact real source preparation before mocking only native orchestration.
  build=self.top/'prepared';manifest=l.prepare(REPO,build)
  out=self.top/'native';u=str(uuid.uuid4()).upper();name='DuoArchive-'+str(uuid.uuid4())
  host=l.module(REPO,'ci/archive-live-host-draft/host.py')
  class Lease:
   def __init__(self):self.udid=None;self.name=name
   def create(self):self.udid=u;return u
   def cleanup(self):return dict(cleanupConfirmed=True,created=True,udid=u)
  host.DeviceLease=Lease;actual_module=l.module;calls=[]
  def module(repo,name):return host if name=='ci/archive-live-host-draft/host.py' else actual_module(repo,name)
  commands=l.build_commands(build,u)
  def mock_run(args,cwd,**kw):
   self.assertEqual((cwd,args),commands[len(calls)]);self.assertTrue(kw['check']);self.assertEqual(kw['timeout'],720)
   calls.append(args)
   if len(calls)==2:
    self.generate_fixture(build)
    if mutation=='pre-extra':self.put(build/'Config/unknown.plist',b'extra')
   if len(calls)==4 and mutation=='post-change':self.put(build/'Config/Reader.plist',self.audit.canonical(self.audit.EXPECTED['Config/Reader.plist'])+b'\n')
  with patch.object(l.platform,'system',return_value='Darwin'),patch.object(l.platform,'machine',return_value='arm64'),patch.object(l,'command',side_effect=['Xcode 27.3\nBuild version 27C47','27.3']),patch.object(l,'module',side_effect=module),patch.object(l,'prepare',return_value=manifest),patch.object(l.sp,'run',side_effect=mock_run),patch.object(l,'artifacts',side_effect=StopBeforeArtifacts('synthetic stop before artifacts')) as artifact:
   expected=StopBeforeArtifacts if mutation is None else ValueError
   with self.assertRaises(expected):l.diagnostic(REPO,build,out)
   self.assertEqual(artifact.call_count,1 if mutation is None else 0)
  self.assertEqual(len(calls),2 if mutation=='pre-extra' else 4)
  self.assertTrue(json.loads((out/'cleanup.json').read_bytes())['cleanupConfirmed'])
  self.assertEqual((out/g.BEFORE).exists(),mutation!='pre-extra')
  self.assertEqual((out/g.AFTER).exists(),mutation is None)
  if mutation is not None:self.assertIn('GENERATED_SCOPE_FAIL',(out/'build.log').read_text())
  else:
   source=s.sha((out/'source-manifest.json').read_bytes());before=g.validate((out/g.BEFORE).read_bytes(),g.BEFORE,source)
   g.validate((out/g.AFTER).read_bytes(),g.AFTER,source,before)
 def test_correct_boundary(self):self.exercise_lifecycle(None)
 def test_pre_generation_extra_prevents_build(self):self.exercise_lifecycle('pre-extra')
 def test_post_mutation_prevents_artifacts(self):self.exercise_lifecycle('post-change')
 def test_failure_prefix_and_receiver_binding(self):
  build=self.small_fixture();source=self.manifest();before=self.stage(build,g.BEFORE,source)
  stream=io.BytesIO();m=s.pack_stream(self.out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertIn(g.BEFORE,m['files']);self.assertIn(g.AFTER,m['missing']);stream.seek(0);self.assertEqual(s.check_tar(stream,'1','a'*40)['result'],'fail')
  self.stage(build,g.AFTER,source,before)
  life_orig=(self.out/'lifecycle.json').read_bytes()
  self.put(self.out/'lifecycle.json',s.canonical(dict(udid=self.created['udid'],name=self.created['name'],events=[],diagnosticCompleted=False)))
  wronglife=io.BytesIO();m=s.pack_stream(self.out,wronglife,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertTrue(set(g.STAGES)<=set(m['missing']))
  self.put(self.out/'lifecycle.json',life_orig)
  after_orig=(self.out/g.AFTER).read_bytes();wrong=json.loads(after_orig);wrong['stageEpoch']=before['stageEpoch']-1
  self.put(self.out/g.AFTER,g.canonical(wrong));bad=io.BytesIO();m=s.pack_stream(self.out,bad,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertIn(g.BEFORE,m['files']);self.assertIn(g.AFTER,m['missing'])
  self.put(self.out/g.AFTER,after_orig)
  both=io.BytesIO();m=s.pack_stream(self.out,both,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertTrue(set(g.STAGES)<=set(m['files']))
  self.put(self.out/'source-manifest.json',b'{"new":true}')
  stale=io.BytesIO();m=s.pack_stream(self.out,stale,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertTrue(set(g.STAGES)<=set(m['missing']));self.assertIn('source-manifest.json',m['files'])
  both.seek(0);members={}
  with tarfile.open(fileobj=both,mode='r:') as t:
   for e in t:members[e.name]=t.extractfile(e).read()
  for name,mutation in (('source-manifest.json',b'{"new":true}'),('lifecycle.json',s.canonical(dict(udid=self.created['udid'],name=self.created['name'],events=[],diagnosticCompleted=False)))):
   changed=dict(members);forged=json.loads(changed['manifest.json']);changed[name]=mutation;forged['files'][name]={'bytes':len(mutation),'sha256':s.sha(mutation)}
   changed['manifest.json']=s.canonical(forged);stream=io.BytesIO()
   with tarfile.open(fileobj=stream,mode='w') as t:
    for n,b in changed.items():item=tarfile.TarInfo(n);item.size=len(b);t.addfile(item,io.BytesIO(b))
   stream.seek(0)
   with self.assertRaises(ValueError):s.check_tar(stream,'1','a'*40)
 def test_positive_requires_both_and_report(self):
  build=self.small_fixture();source=self.manifest();before=self.stage(build,g.BEFORE,source);self.stage(build,g.AFTER,source,before)
  for n in s.ALLOW:
   if n not in ('structural.json','source-manifest.json','lifecycle.json',g.BEFORE,g.AFTER):self.put(self.out/n,b'synthetic only')
  raw={n:(self.out/n).read_bytes() for n in g.STAGES}
  life=(self.out/'lifecycle.json').read_bytes();audit=s.generated_prefix({'source-manifest.json':{'sha256':source},'lifecycle.json':{'bytes':len(life),'sha256':s.sha(life)}},raw,lifecycle_raw=life)
  report=dict(version=s.VERSION,case=s.CASE,commit='a'*40,scope='structural-native-only',visualReview='pending',generatedPlists=audit)
  stream=io.BytesIO();m=s.pack_stream(self.out,stream,'1','a'*40,report=report);self.assertEqual(m['result'],'native-pass');stream.seek(0);self.assertEqual(s.check_tar(stream,'1','a'*40)['semanticReplay'],'required')
  bad=copy.deepcopy(report);bad['generatedPlists']={}
  with self.assertRaises(ValueError):s.pack_stream(self.out,io.BytesIO(),'1','a'*40,report=bad)
  (self.out/g.AFTER).unlink()
  with self.assertRaises(ValueError):s.pack_stream(self.out,io.BytesIO(),'1','a'*40,report=report)
 def test_v4_failure_diagnostic_binding_preserved_with_v5_prefix(self):
  build=self.small_fixture();source=self.manifest();before=self.stage(build,g.BEFORE,source)
  self.put(self.out/'cleanup.json',s.canonical({'cleanupConfirmed':True,'created':True}))
  try:raise ValueError('synthetic actual exception')
  except ValueError as exc:s.record_exception(REPO,self.out,'native-lifecycle-exception',exc)
  valid=io.BytesIO();m=s.pack_stream(self.out,valid,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertIn(g.BEFORE,m['files']);self.assertIn(s.FAILURE_FILE,m['files']);valid.seek(0);self.assertEqual(s.check_tar(valid,'1','a'*40)['result'],'fail')
  self.put(self.out/'lifecycle.json',s.canonical(dict(udid=self.created['udid'],name=self.created['name'],events=[],diagnosticCompleted=False)))
  stale=io.BytesIO();m=s.pack_stream(self.out,stale,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertIn(g.BEFORE,m['missing']);self.assertIn(s.FAILURE_FILE,m['missing']);self.assertIn('cleanup.json',m['files']);stale.seek(0);self.assertEqual(s.check_tar(stale,'1','a'*40)['result'],'fail')
 def test_v4_v5_receiver_no_relabel_and_wrapper_requires_audit(self):
  p=REPO/'ci/archive-live-integrated-v4-draft/structural.py';old=types.ModuleType('old_v4_receiver');old.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),old.__dict__)
  self.put(self.out/'lifecycle.json',b'{"synthetic":true}')
  for sender,other in ((old,s),(s,old)):
   stream=io.BytesIO();sender.pack_stream(self.out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
   stream.seek(0);self.assertEqual(sender.check_tar(stream,'1','a'*40)['result'],'fail');stream.seek(0)
   with self.assertRaises(ValueError):other.check_tar(stream,'1','a'*40)
  scratch=self.top/'scratch';scratch.mkdir(mode=0o700);transfer=self.top/'transfer';transfer.mkdir(mode=0o700);age=self.top/'age';age.write_text('not actual age')
  commit=subprocess.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()
  for version,allow in (('D10-ARCHIVE-4',s.ALLOW),(r.VERSION,{})):
   from unittest.mock import Mock
   life=types.SimpleNamespace(diagnostic=Mock())
   sender=types.SimpleNamespace(VERSION=version,KIND=r.KIND,CASE=r.CASE,RECIPIENT=r.RECIPIENT,FAIL_ONLY=r.FAIL_ONLY,ALLOW=allow)
   with patch.object(r,'load',side_effect=[life,sender]):
    with self.assertRaises(ValueError):r.run(REPO,scratch,transfer/'object.age',age,'1',commit)
   life.diagnostic.assert_not_called()
 def test_exact_new_pins_and_old_commands(self):
  old=types.ModuleType('old_v4_lifecycle');p=REPO/'ci/archive-live-integrated-v4-draft/lifecycle.py';old.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),old.__dict__)
  u=str(uuid.uuid4()).upper();build=self.top/'build'
  self.assertEqual(old.build_commands(build,u),l.build_commands(build,u))
  self.assertEqual(s.PINS[FOLDER+'/lifecycle.py'],g.sha((HERE/'lifecycle.py').read_bytes()))
  self.assertEqual(r.PINS[FOLDER+'/structural.py'],g.sha((HERE/'structural.py').read_bytes()))
  self.assertEqual(s.GENERATED_SHA,g.sha((HERE/'generated.py').read_bytes()))
  self.assertEqual(s.VERSION,r.VERSION);self.assertEqual(s.VERSION,'D10-ARCHIVE-5')
if __name__=='__main__':unittest.main(verbosity=2)
