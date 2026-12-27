"""Synthetic exact command-prefix and private receipt tests; no native commands."""
import copy,io,json,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import boot_trace as t,receipt as r
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
UID='12345678-9ABC-4DEF-8012-3456789ABCDE';NAME='DuoA03Normal-abcdef12-9abc-4def-8012-3456789abcde';RUN='52000000001';SOURCE='/tmp/private/build-source'
def life(ref):
 return dict(version='A03-NORMAL-LIFECYCLE-1',case=r.CASE,commit=ref,diagnosticCompleted=False,acceptance='not-evaluated',events=[dict(event='created',epoch=1,udid=UID,name=NAME),dict(event='built',epoch=2)])
def build(ref):return dict(version='A03-NORMAL-BUILD-1',commit=ref,sourceRoot=SOURCE)
def command_rows(root,ref,fail_at=None,partial=False):
 j=t.Journal(root,ref,UID,NAME);calls=[]
 def invoke(args,timeout):
  calls.append((args,timeout))
  if len(calls)-1==fail_at:
   raise sp.TimeoutExpired(args,timeout,output=None if partial else b'actual timeout stdout\xff',stderr=None)
  if args==[*t.SIM,'getenv',UID,'SIMULATOR_RUNTIME_VERSION']:return '27.3'
  if args==[*t.SIM,'getenv',UID,'SIMULATOR_MODEL_IDENTIFIER']:return 'iPhone18,3'
  return 'actual fixture'
 for label,args,timeout in t.expected_commands(UID,SOURCE):
  try:j.command(label,invoke,args,timeout)
  except sp.TimeoutExpired:break
 return (root/t.FILE).read_bytes(),calls
def file(root,n,b):
 p=root/n;p.write_bytes(b);p.chmod(0o600)
class Tests(unittest.TestCase):
 def test_exact_source_adapter_no_native(self):
  raw=t.exact(REPO,REF,t.SENDER,t.SENDER_SHA);derived=t.derive(raw);m=t.adapter(REPO,REF);m.modules(REPO,REF)
  self.assertIn("journal.command('boot',life.command,[*SIM,'boot',u],90)",derived)
  self.assertIn("journal.command('bootstatus',life.command,[*SIM,'bootstatus',u,'-b'],240)",derived)
  self.assertEqual(derived.count("journal.command('boot',"),1);self.assertEqual(derived.count('test-without-building'),raw.decode().count('test-without-building'))
  self.assertIn("native.preflight()",derived);self.assertIn("cleanup.cleanup(owned)",derived)
  self.assertIn("sender.run()",derived);self.assertIn("life.decode(repo,out,dbfolder",derived)
 def test_actual_timeout_and_bounded_prefix(self):
  for fail in (0,1,2,8,13):
   with tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve();raw,calls=command_rows(root,REF,fail,partial=fail==1)
    self.assertEqual(calls,[(args,timeout) for _,args,timeout in t.expected_commands(UID,SOURCE)[:fail+1]])
    result=t.verify(raw,life(REF),build(REF),REF)
    self.assertEqual(result['lastCompleted'],t.expected_commands(UID,SOURCE)[fail][0]);self.assertEqual(result['lastStatus'],'timeout');self.assertEqual(result['cause'],'not-established')
    last=t.parse(raw.splitlines()[-1]);self.assertTrue(last['exceptionArgvMatches']);self.assertEqual(last['exception'],'TimeoutExpired')
    self.assertIsNone(last['stdout']) if fail==1 else self.assertEqual(t.unpayload(last['stdout']),b'actual timeout stdout\xff')
    with self.assertRaises(ValueError):t.verify(raw,life(REF),build(REF),REF,positive=True)
    rows=[t.parse(x) for x in raw.splitlines()];rows[-1]['argv']=['wrong']
    bad=b'\n'.join(t.canonical(x) for x in rows)+b'\n'
    with self.assertRaises(ValueError):t.verify(bad,life(REF),build(REF),REF)
    prefix=b'\n'.join(raw.splitlines()[:-1])+b'\n';self.assertEqual(t.verify(prefix,life(REF),build(REF),REF)['enteredWithoutExit'],result['lastCompleted'])
  big=b'a'*(t.MAX_PREFIX+1);p=t.payload(big);self.assertTrue(p['truncated']);self.assertEqual(len(t.unpayload(p)),t.MAX_PREFIX)
 def test_journal_io_failure_does_not_retry_native(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d).resolve()
   with patch.object(t.os,'open',side_effect=OSError('synthetic denied')):j=t.Journal(root,REF,UID,NAME)
   calls=[];self.assertEqual(j.command('boot',lambda a,b:(calls.append((a,b)) or 'actual fixture'),[*t.SIM,'boot',UID],90),'actual fixture')
   self.assertEqual(calls,[([*t.SIM,'boot',UID],90)])
 def test_complete_trace_no_new_native_and_output_binding(self):
  with tempfile.TemporaryDirectory() as d:
   raw,calls=command_rows(Path(d).resolve(),REF);self.assertEqual(len(calls),15)
   rows=[t.parse(x) for x in raw.splitlines()]
   v=life(REF);v['diagnosticCompleted']=True
   v['events'] += [dict(event='booted',epoch=rows[27]['epoch']),dict(event='test-exit',epoch=rows[28]['epoch'])]
   files={n:b'actual fixture' for n in ('boot-inventory.json','fresh-apps.txt','displays.txt')}
   report=t.bind_success(raw,v,build(REF),REF,files);self.assertTrue(report['complete'])
   files['displays.txt']=b'wrong'
   with self.assertRaises(ValueError):t.bind_success(raw,v,build(REF),REF,files)
 def test_retry_exact_scope_and_outcomes(self):
  for mode in ('first-ok','retry-ok','second-timeout','unconfirmed','wrong-timeout','nonzero','stderr'):
   with self.subTest(mode=mode),tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve();j=t.Journal(root,REF,UID,NAME);calls=[];clock=[10.]
    def strict(args,*,timeout,**kw):
     calls.append((args,timeout));clock[0]+=timeout
     if mode=='unconfirmed':raise RuntimeError('owned inventory child exit unconfirmed')
     if mode=='wrong-timeout':raise sp.TimeoutExpired(['wrong'],timeout)
     if mode=='nonzero':return sp.CompletedProcess(args,2,b'',b'error')
     if mode=='stderr':return sp.CompletedProcess(args,0,b'actual fixture',b'warning')
     if mode=='second-timeout' or (mode=='retry-ok' and len(calls)==1):raise sp.TimeoutExpired(args,timeout)
     return sp.CompletedProcess(args,0,b'actual fixture',b'')
    with patch.object(t.time,'monotonic',side_effect=lambda:clock[0]):
     for label,args,timeout in t.expected_commands(UID,SOURCE)[:2]:j.command(label,lambda a,b:'actual fixture',args,timeout)
     if mode in ('first-ok','retry-ok'):
      self.assertEqual(j.boot_inventory(strict),'actual fixture')
      for label,args,timeout in t.expected_commands(UID,SOURCE)[3:]:
       j.command(label,lambda a,b:'27.3' if label=='native-runtime-version' else 'iPhone18,3' if label=='native-model' else 'actual fixture',args,timeout)
     else:
      with self.assertRaises(Exception):j.boot_inventory(strict)
    raw=(root/t.FILE).read_bytes();rows=[t.parse(x) for x in raw.splitlines()]
    self.assertEqual(calls,[(t.INVENTORY,60)]+([(t.INVENTORY,120)] if mode in ('retry-ok','second-timeout') else []))
    if mode in ('first-ok','retry-ok'):
     v=life(REF);v['diagnosticCompleted']=True
     v['events'] += [dict(event='booted',epoch=rows[-3]['epoch']),dict(event='test-exit',epoch=rows[-2]['epoch'])]
     files={n:b'actual fixture' for n in ('boot-inventory.json','fresh-apps.txt','displays.txt')}
     result=t.bind_success(raw,v,build(REF),REF,files);self.assertEqual(result['inventoryRetryAttempted'],mode=='retry-ok')
     if mode=='retry-ok':
      for change in ('reap','short','argv','third','old-version'):
       invalid=copy.deepcopy(rows)
       if change=='reap':invalid[5]['ownedChildExitConfirmed']=False
       elif change=='short':invalid[5]['uptime']=invalid[4]['uptime']+1
       elif change=='argv':invalid[6]['argv']=['wrong']
       elif change=='third':invalid[8:8]=invalid[6:8]
       else:invalid[0]['version']='A03-NORMAL-BOOT-COMMANDS-1'
       with self.assertRaises((ValueError,KeyError)):t.bind_success(b'\n'.join(t.canonical(x) for x in invalid)+b'\n',v,build(REF),REF,files)
    elif mode!='wrong-timeout':
     result=t.verify(raw,life(REF),build(REF),REF);self.assertEqual(result['inventoryRetryAttempted'],mode=='second-timeout')
     with self.assertRaises(ValueError):t.verify(raw,life(REF),build(REF),REF,positive=True)
 def test_real_local_strict_reaped_timeout(self):
  # Same frozen helper, real disposable Python command (not simctl/Mac).
  # It must return the exact timeout only after direct child exit/reap.
  raw=t.exact(REPO,REF,t.AFTER,t.AFTER_SHA);m=type(sys)('strict_fixture');exec(compile(raw,t.AFTER,'exec'),m.__dict__)
  strict=m.strict_bounded(t.exact(REPO,REF,t.CLEAN,t.CLEAN_SHA));args=[sys.executable,'-c','import time; time.sleep(10)']
  with patch.object(sp,'Popen',wraps=sp.Popen) as pop:
   # track actual constructed child explicitly, not private pid lookup.
   children=[];original=pop._mock_wraps
   def capture(*a,**kw):
    q=original(*a,**kw);children.append(q);return q
   pop.side_effect=capture
   with self.assertRaises(sp.TimeoutExpired) as x:strict(args,timeout=.1,check=False,capture_output=True,text=True)
  self.assertEqual((x.exception.cmd,x.exception.timeout),(args,.1));self.assertEqual(len(children),1);self.assertIsNotNone(children[0].returncode)
 def test_distinct_failure_receipt_and_ephemeral_age(self):
  with tempfile.TemporaryDirectory() as d:
   base=Path(d).resolve();root=base/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True,timeout=120)
   t.git(root,'checkout','-q','--detach',REF);p=root/r.FOLDER
   names=('boot_trace.py','receipt.py','pack_worker.py','run.py','README.md','test_trace.py')
   if p.exists():
    self.assertTrue(p.is_dir() and p.resolve()==p)
    self.assertEqual({x.name for x in p.iterdir()},set(names))
    for name in names:
     f=p/name;self.assertTrue(f.is_file() and f.resolve()==f)
     self.assertEqual(f.read_bytes(),(HERE/name).read_bytes())
     self.assertEqual(t.git(root,'show',REF+':'+r.FOLDER+'/'+name),f.read_bytes())
    ref=REF
   else:
    p.mkdir()
    for name in names:shutil.copyfile(HERE/name,p/name)
    t.git(root,'add',r.FOLDER);t.git(root,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','isolated boot-trace source fixture')
    ref=t.git(root,'rev-parse','HEAD').decode().strip()
   out=base/'proof';out.mkdir(mode=0o700);raw,_=command_rows(out,ref,1,partial=True)
   file(out,'lifecycle.json',t.canonical(life(ref)));file(out,'build-evidence.json',t.canonical(build(ref)));r.failure(out,'lifecycle-incomplete',ValueError())
   packet=io.BytesIO();manifest=r.pack(out,packet,RUN,ref,reason='lifecycle-incomplete');self.assertEqual(manifest['result'],'fail')
   data=packet.getvalue()
   age=os.environ.get('A03_TEST_AGE');keygen=os.environ.get('A03_TEST_AGE_KEYGEN')
   if age and keygen:
    key=base/'ephemeral-fixture-age.key';sp.run([keygen,'-o',str(key)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=30)
    recipient=sp.check_output([keygen,'-y',str(key)],text=True,timeout=30).strip()
    cipher=sp.check_output([age,'--encrypt','--recipient',recipient],input=data,timeout=30)
    self.assertEqual(sp.check_output([age,'--decrypt','-i',str(key)],input=cipher,timeout=30),data)
   actual=r.replay(root,io.BytesIO(data),RUN,ref);self.assertEqual(actual['result'],'fail');self.assertEqual(actual['bootTrace']['lastCompleted'],'bootstatus');self.assertEqual(actual['bootTrace']['lastStatus'],'timeout')
   self.assertEqual(actual['bootTrace']['cause'],'not-established')
   # Previous receipt identity must not match this new trace envelope.
   old=r.VERSION;r.VERSION='A03-NORMAL-1'
   try:
    with self.assertRaises(ValueError):r.check(io.BytesIO(data),RUN,ref)
   finally:r.VERSION=old
if __name__=='__main__':unittest.main()
