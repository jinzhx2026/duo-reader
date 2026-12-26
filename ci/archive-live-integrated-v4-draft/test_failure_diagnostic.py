import hashlib,io,json,os,pathlib,subprocess,sys,tarfile,tempfile,types,unittest
from unittest.mock import patch
import structural as s
import run as r
import cipher_sha as c
HERE=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.top=pathlib.Path(self.temp.name).resolve()
  self.repo=self.top/'repo';self.repo.mkdir();self.out=self.top/'native';self.out.mkdir(mode=0o700)
 def write(self,name,value):
  p=self.out/name;p.write_bytes(s.canonical(value));p.chmod(0o600)
 def actual_error(self):
  # Synthetic reproduction of source signature collision, not historical receipt.
  def event(name,**kw):pass
  try:event('created',name='synthetic')
  except TypeError as exc:return exc
  raise AssertionError('expected TypeError')
 def test_empty_events_actual_exception_no_inferred_cause(self):
  self.write('lifecycle.json',dict(events=[],diagnosticCompleted=False))
  self.write('cleanup.json',dict(cleanupConfirmed=True,created=True))
  exc=self.actual_error();s.record_exception(self.repo,self.out,'native-lifecycle-exception',exc)
  p=self.out/s.FAILURE_FILE;self.assertEqual(p.stat().st_mode&0o777,0o600)
  d=s.validate_failure_diagnostic(p.read_bytes())
  self.assertEqual(d['lifecycle']['lastEvent'],None);self.assertEqual(d['lifecycle']['eventCount'],0)
  self.assertFalse(d['lifecycle']['diagnosticCompleted']);self.assertTrue(d['cleanup']['cleanupConfirmed'])
  self.assertEqual(d['exceptions'][0]['errorType']['text'],'builtins.TypeError')
  self.assertIn('multiple values',d['exceptions'][0]['message']['text'])
  self.assertEqual(d['scope'],'actual-exception-diagnostic-only')
  self.assertEqual(d['lifecycle']['sha256'],hashlib.sha256((self.out/'lifecycle.json').read_bytes()).hexdigest())
  with self.assertRaises(ValueError):s.record_exception(self.repo,self.out,'native-lifecycle-exception',exc)
 def test_cleanup_context_and_missing_observation(self):
  self.write('cleanup.json',dict(cleanupConfirmed=False,error='RuntimeError'))
  try:
   try:raise ValueError('earlier actual failure')
   finally:raise RuntimeError('cleanup actual failure')
  except RuntimeError as exc:
   raw=s.exception_diagnostic(self.repo,self.out,'native-lifecycle-exception',exc)
  d=s.validate_failure_diagnostic(raw)
  self.assertEqual(d['lifecycle'],{'availability':'absent'})
  self.assertFalse(d['cleanup']['cleanupConfirmed']);self.assertEqual(d['cleanup']['reportedErrorType']['text'],'RuntimeError')
  self.assertEqual([r['relation'] for r in d['exceptions']],['caught','context'])
  self.assertEqual(d['exceptions'][1]['message']['text'],'earlier actual failure')
 def test_bounded_chain_and_trace(self):
  def deep(n):
   if n:deep(n-1)
   else:raise ValueError('\0'*20000+'🙂')
  try:deep(20)
  except ValueError as exc:
   raw=s.exception_diagnostic(self.repo,self.out,'native-structural-gate-exception',exc)
  d=s.validate_failure_diagnostic(raw);row=d['exceptions'][0]
  self.assertTrue(row['message']['truncated']);self.assertGreater(row['frameCount'],8)
  self.assertEqual(len(row['frames']),8);self.assertLessEqual(len(raw),64<<10)
  self.assertEqual(row['frames'][-1]['function']['text'],'deep')
  exc=subprocess.CalledProcessError(7,['actual-command'])
  d=s.validate_failure_diagnostic(s.exception_diagnostic(self.repo,self.out,'native-structural-gate-exception',exc))
  self.assertEqual(d['exceptions'][0]['exitCode'],7)
 def test_failure_only_pack_and_no_positive(self):
  self.write('lifecycle.json',dict(events=[],diagnosticCompleted=False))
  s.record_exception(self.repo,self.out,'native-lifecycle-exception',self.actual_error())
  stream=io.BytesIO();m=s.pack_stream(self.out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertIn(s.FAILURE_FILE,m['files']);stream.seek(0);self.assertEqual(s.check_tar(stream,'1','a'*40)['result'],'fail')
  report=dict(version=s.VERSION,case=s.CASE,commit='a'*40,scope='structural-native-only',visualReview='pending')
  with self.assertRaises(ValueError):s.pack_stream(self.out,io.BytesIO(),'1','a'*40,report=report)
  raw=json.loads((self.out/s.FAILURE_FILE).read_bytes());raw['scope']='fake-pass';self.write(s.FAILURE_FILE,raw)
  stream=io.BytesIO();m=s.pack_stream(self.out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete');stream.seek(0)
  self.assertIn(s.FAILURE_FILE,m['missing']);self.assertIn('lifecycle.json',m['files']);self.assertEqual(s.check_tar(stream,'1','a'*40)['result'],'fail')
 def test_wrapper_records_actual_exception_and_rejects_old(self):
  scratch=self.top/'scratch';scratch.mkdir(mode=0o700);transfer=self.top/'transfer';transfer.mkdir(mode=0o700);cipher=transfer/'object.age';age=self.top/'age';age.write_text('mock')
  def diagnostic(repo,build,out):
   out.mkdir(mode=0o700)
   def event(name,**kw):pass
   event('created',name='synthetic')
  def mockseal(repo,out,cipher,run,commit,**kw):
   self.assertTrue(kw['native_failed']);d=s.validate_failure_diagnostic((out/s.FAILURE_FILE).read_bytes())
   self.assertEqual(d['exceptions'][0]['errorType']['text'],'builtins.TypeError')
   cipher.write_bytes(c.HEADER+b'synthetic header test only');cipher.chmod(0o600);return 'fail'
  sender=types.SimpleNamespace(VERSION=r.VERSION,KIND=r.KIND,CASE=r.CASE,RECIPIENT=r.RECIPIENT,FAIL_ONLY=r.FAIL_ONLY,ALLOW=s.ALLOW,record_exception=s.record_exception,seal=mockseal)
  with patch.object(r.subprocess,'check_output',return_value='a'*40+'\n'),patch.object(r,'load',side_effect=[types.SimpleNamespace(diagnostic=diagnostic),sender]):
   self.assertEqual(r.run(self.repo,scratch,cipher,age,'1','a'*40),1)
  cipher.unlink();sender.VERSION='D10-ARCHIVE-3'
  with patch.object(r.subprocess,'check_output',return_value='a'*40+'\n'),patch.object(r,'load',side_effect=[types.SimpleNamespace(diagnostic=diagnostic),sender]):
   with self.assertRaises(ValueError):r.run(self.repo,scratch,cipher,age,'1','a'*40)
  self.assertFalse(cipher.exists())
 def test_structural_gate_exception_preserved_on_fail(self):
  transfer=self.top/'transfer';transfer.mkdir(mode=0o700);cipher=transfer/'object.age'
  class SyntheticAge:
   def __init__(self,args,stdin,stdout,stderr):
    self.stdin=io.BytesIO();stdout.write(c.HEADER+b'synthetic only')
   def wait(self,timeout):return 0
   def poll(self):return 0
  with patch.object(s,'evaluate',side_effect=RuntimeError('synthetic real gate exception')),patch.object(s,'capture_failure'),patch.object(s.sp,'Popen',side_effect=SyntheticAge):
   self.assertEqual(s.seal(self.repo,self.out,cipher,'1','a'*40), 'fail')
  d=s.validate_failure_diagnostic((self.out/s.FAILURE_FILE).read_bytes())
  self.assertEqual(d['phase'],'native-structural-gate-exception')
  self.assertEqual(d['exceptions'][0]['message']['text'],'synthetic real gate exception')
 def test_receiver_v3_v4_no_relabel(self):
  oldpath=pathlib.Path(os.environ.get('D10_REPO',HERE.parents[1]))/'ci/archive-live-structural-v3-draft/structural.py'
  if not oldpath.is_file():oldpath=HERE/'structural.before.py'
  raw=oldpath.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),'3b4401adf5bf5e0a807eed6df1fa33a75912270382f765bb9d3456c762931a8c')
  old=types.ModuleType('old_receiver');old.__file__=str(oldpath)
  exec(compile(raw,old.__file__,'exec'),old.__dict__)
  self.write('lifecycle.json',{'synthetic':True})
  for sender,other in ((old,s),(s,old)):
   stream=io.BytesIO();sender.pack_stream(self.out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
   stream.seek(0);self.assertEqual(sender.check_tar(stream,'1','a'*40)['result'],'fail');stream.seek(0)
   with self.assertRaises(ValueError):other.check_tar(stream,'1','a'*40)
 def test_sender_omits_stale_and_wrong_phase_receiver_rejects_forgery(self):
  self.write('lifecycle.json',dict(events=[],diagnosticCompleted=False))
  self.write('cleanup.json',dict(cleanupConfirmed=True,created=True))
  s.record_exception(self.repo,self.out,'native-lifecycle-exception',self.actual_error())
  valid=io.BytesIO();m=s.pack_stream(self.out,valid,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertIn(s.FAILURE_FILE,m['files'])
  wrong=io.BytesIO();m=s.pack_stream(self.out,wrong,'1','a'*40,report=None,reason='native-structural-gate-failed')
  self.assertIn(s.FAILURE_FILE,m['missing']);self.assertIn('lifecycle.json',m['files'])
  self.write('lifecycle.json',dict(events=[{'event':'created'}],diagnosticCompleted=False))
  stale=io.BytesIO();m=s.pack_stream(self.out,stale,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertIn(s.FAILURE_FILE,m['missing']);self.assertIn('cleanup.json',m['files']);stale.seek(0);self.assertEqual(s.check_tar(stale,'1','a'*40)['result'],'fail')
  valid.seek(0);members={}
  with tarfile.open(fileobj=valid,mode='r:') as t:
   for e in t:members[e.name]=t.extractfile(e).read()
  for change in ('reason','lifecycle','cleanup'):
   forged=dict(members);manifest=json.loads(forged['manifest.json'])
   if change=='reason':manifest['reason']='native-structural-gate-failed'
   else:
    name=change+'.json';forged[name]=b'{"tampered":true}'
    manifest['files'][name]={'bytes':len(forged[name]),'sha256':s.sha(forged[name])}
   forged['manifest.json']=s.canonical(manifest);stream=io.BytesIO()
   with tarfile.open(fileobj=stream,mode='w') as t:
    for n,b in forged.items():
     item=tarfile.TarInfo(n);item.size=len(b);t.addfile(item,io.BytesIO(b))
   stream.seek(0)
   with self.assertRaises(ValueError):s.check_tar(stream,'1','a'*40)
 def test_absent_unparsed_and_optional_mode(self):
  s.record_exception(self.repo,self.out,'native-lifecycle-exception',self.actual_error())
  self.write('lifecycle.json',dict(events=[],diagnosticCompleted=False))
  stream=io.BytesIO();m=s.pack_stream(self.out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
  self.assertIn(s.FAILURE_FILE,m['missing'])
  (self.out/s.FAILURE_FILE).unlink();(self.out/'lifecycle.json').write_bytes(b'invalid json')
  s.record_exception(self.repo,self.out,'native-lifecycle-exception',self.actual_error())
  d=s.validate_failure_diagnostic((self.out/s.FAILURE_FILE).read_bytes());self.assertEqual(d['lifecycle']['availability'],'unparsed')
  stream=io.BytesIO();m=s.pack_stream(self.out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete');self.assertIn(s.FAILURE_FILE,m['files']);stream.seek(0);self.assertEqual(s.check_tar(stream,'1','a'*40)['result'],'fail')
  (self.out/s.FAILURE_FILE).chmod(0o644)
  stream=io.BytesIO();m=s.pack_stream(self.out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete');self.assertIn(s.FAILURE_FILE,m['missing'])
 def test_positive_post_replay_race_rejected(self):
  transfer=self.top/'transfer';transfer.mkdir(mode=0o700);cipher=transfer/'object.age'
  for name in s.ALLOW:
   if name!='structural.json':self.write(name,{'synthetic':True})
  report=dict(version=s.VERSION,case=s.CASE,commit='a'*40,scope='structural-native-only',visualReview='pending')
  def evaluate(repo,out,commit,capture=False):
   if not capture:s.record_exception(self.repo,self.out,'native-structural-gate-exception',self.actual_error())
   return report
  class SyntheticAge:
   def __init__(self,args,stdin,stdout,stderr):self.stdin=io.BytesIO();stdout.write(c.HEADER+b'synthetic only')
   def wait(self,timeout):return 0
   def poll(self):return 0
  with patch.object(s,'evaluate',side_effect=evaluate),patch.object(s.sp,'Popen',side_effect=SyntheticAge):
   with self.assertRaisesRegex(ValueError,'exception appeared'):s.seal(self.repo,self.out,cipher,'1','a'*40)
  self.assertFalse(cipher.exists())
 def test_cipher_digest_only_and_unsafe_paths(self):
  p=self.out/'object.age';raw=c.HEADER+b'not actual encryption; synthetic test';p.write_bytes(raw);p.chmod(0o600)
  self.assertEqual(c.digest(p),hashlib.sha256(raw).hexdigest())
  result=subprocess.run([sys.executable,'-I','-B',str(HERE/'cipher_sha.py'),str(p)],capture_output=True,text=True)
  self.assertEqual(result.stdout,hashlib.sha256(raw).hexdigest()+'\n');self.assertEqual(result.stderr,'')
  link=self.out/'alias';link.symlink_to(p)
  with self.assertRaises(ValueError):c.digest(link)
  p.chmod(0o644)
  result=subprocess.run([sys.executable,'-I','-B',str(HERE/'cipher_sha.py'),str(p)],capture_output=True,text=True)
  self.assertEqual(result.returncode,2);self.assertEqual(result.stdout,'');self.assertEqual(result.stderr,'')
  p.chmod(0o600);os.link(p,self.out/'hard')
  with self.assertRaises(ValueError):c.digest(p)
if __name__=='__main__':unittest.main(verbosity=2)
