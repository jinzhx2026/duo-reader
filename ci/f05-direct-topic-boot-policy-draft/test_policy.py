"""Actual source transform and isolated synthetic pre-phone phase replay."""
import ast,copy,os,subprocess as sp,sys,tempfile,textwrap,types,unittest
from pathlib import Path
from unittest.mock import patch,Mock
import boot_policy as b
ROOT=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
UID='12345678-1234-1234-1234-123456789ABC';NAME='DuoF05Direct-12345678-1234-1234-1234-123456789abc'
SIM=['xcrun','simctl'];BUNDLE='com.jin.duoreader'
class Clock:
 def __init__(self):self.now=1000.
 def tick(self,x=1):self.now+=x
class Adapter:
 def __init__(self,clock,results=('ok',),fail=None):
  self.clock=clock;self.results=list(results);self.fail=fail;self.calls=[];self.installed=False;self.invs=0;self.status_calls=[];self.phone=None
 def inventory(self):
  self.invs+=1;self.clock.tick();return [('runtime',dict(state='Shutdown' if self.invs==1 else 'Booted',isAvailable=True))]
 def own_row(self,rows,name,u):
  assert name==NAME and u==UID
  return rows[0][1]
 def command(self,args,timeout=60):
  self.calls.append((args,timeout));stage=args[2]
  if stage==self.fail:self.clock.tick(timeout);raise sp.TimeoutExpired(args,timeout)
  self.clock.tick()
  if stage=='install':self.installed=True
  return 'display-map' if stage=='io' else ''
 def panel(self,mapping):assert mapping=='display-map';return '1'
 def native_class(self,repo,h):
  assert h is self and self.installed
  def ctor(lease,since,binaries,plugin):
   assert lease.udid==UID and since==self.clock.now
   self.clock.tick();return types.SimpleNamespace(preflight=lambda:self.clock.tick())
  return ctor
 def store(self,out,path,raw,limit):path.write_bytes(raw);path.chmod(0o600)
 def save(self,name,value):assert name=='phone.json';self.phone=value;self.clock.tick()
 def owned_status(self,args,r,label,timeout):
  self.status_calls.append((args,label,timeout));s=self.results.pop(0);unreap_timeout=s=='unreaped-timeout';s='unreaped' if unreap_timeout else s
  self.clock.tick(timeout if s in ('timeout','unreaped') else 1)
  row=dict(step=label,status=s,seconds=timeout if s in ('timeout','unreaped') else 1,**({'ownedGroupReaped':True} if s in ('ok','timeout','nonzero') else {}))
  if s in ('ok','nonzero'):row['code']=0 if s=='ok' else 7
  r.setdefault('bootSteps',[]).append(row)
  if s=='timeout':raise sp.TimeoutExpired(args,timeout)
  if s=='nonzero':raise sp.CalledProcessError(7,args)
  if s=='unreaped':
   if unreap_timeout:raise sp.TimeoutExpired(args,10)
   raise RuntimeError('owned bootstatus group still present')
  if s=='error':raise RuntimeError('synthetic')
class Tests(unittest.TestCase):
 def run_fake(self,results=('ok',),fail=None):
  clock=Clock();a=Adapter(clock,results,fail);lease=types.SimpleNamespace(issued=True,name=NAME,udid=UID)
  with tempfile.TemporaryDirectory() as d,patch.object(b.time,'time',side_effect=lambda:clock.now),patch.object(b.time,'monotonic',side_effect=lambda:clock.now):
   out=Path(d).resolve();error=None
   try:
    native,display,phone=b.prephone(ROOT,out,a,lease,{BUNDLE:Path('/synthetic/app')},{BUNDLE:'hash','runner':'hash'},'plugin',a.command,a.panel,a.save,a.native_class,SIM,BUNDLE,b.CASE,helper=a)
    self.assertEqual((display,phone),('1',a.phone));self.assertIs(phone,a.phone)
   except Exception as ex:error=ex
   raw=(out/b.JOURNAL).read_bytes();self.assertEqual((out/b.JOURNAL).stat().st_mode&0o777,0o600)
  life=dict(case=b.CASE,name=NAME,udid=UID,events=[dict(event='created',epoch=999.,udid=UID,name=NAME)],diagnosticCompleted=error is None)
  if error is None:life['events'].append(dict(event='record-request',epoch=clock.now+1))
  return a,raw,life,error
 def test_exact_source_and_untouched_lifecycle_suffix(self):
  m=b.modules(ROOT,REF);old=m['runner'].lifecycle_source(ROOT);new=b.derive(old)
  self.assertEqual(b.sha(new),b.NEW_LIFE_SHA)
  self.assertEqual(new,old.replace(b.OLD_BLOCK.encode(),b.NEW_BLOCK.encode(),1))
  # Exact old local values referenced after the replacement must all
  # remain defined. This catches phone-object loss before original gate.
  def local_names(text,context):
   code=ast.parse('def candidate():\n'+text)
   return {n.id for n in ast.walk(code) if isinstance(n,ast.Name) and isinstance(n.ctx,context)}
  _,suffix=old.decode().split(b.OLD_BLOCK,1)
  # The remaining diagnostic suffix starts inside the try; parse its
  # existing body by prefixing the same function/try indentation.
  suffix_tree=ast.parse('def candidate():\n try:\n'+suffix)
  used={n.id for n in ast.walk(suffix_tree) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load)}
  live=local_names(b.OLD_BLOCK,ast.Store)&used
  self.assertEqual(live,{'native','display','phone'})
  self.assertTrue(live<=local_names(b.NEW_BLOCK,ast.Store))
  self.assertEqual(m['lifecycle'].CASE,b.CASE);self.assertIs(m['lifecycle'].prephone,b.prephone)
  self.assertIn(b'original.verify_samples',new);self.assertIn(b'decode_precompiled',new);self.assertIn(b'lease.cleanup()',new);self.assertIn(b'checkpoints=9',new);self.assertIn(b'host.run()',new)
  with self.assertRaises(ValueError):b.derive(old+b'\n')
  with self.assertRaises(ValueError):b.modules(ROOT,'0'*40)
 def test_exact_derived_phone_variable_reaches_original_structural_call(self):
  m=b.modules(ROOT,REF);new=b.derive(m['runner'].lifecycle_source(ROOT));tree=ast.parse(new)
  calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='structural' and n.func.attr=='actual_tests']
  self.assertEqual(len(calls),1)
  self.assertEqual([n.id for n in calls[0].args if isinstance(n,ast.Name)],['actual','summary','phone'])
  clock=Clock();a=Adapter(clock);lease=types.SimpleNamespace(issued=True,name=NAME,udid=UID);structural=Mock()
  with tempfile.TemporaryDirectory() as d,patch.object(b.time,'time',side_effect=lambda:clock.now),patch.object(b.time,'monotonic',side_effect=lambda:clock.now):
   ns=dict(repo=ROOT,out=Path(d).resolve(),h=a,lease=lease,paths={BUNDLE:Path('/synthetic/app')},binaries={BUNDLE:'hash','runner':'hash'},plugin='plugin',command=a.command,panel=a.panel,save=a.save,fhost=types.SimpleNamespace(native_class=a.native_class),SIM=SIM,BUNDLE=BUNDLE,CASE=b.CASE,prephone=lambda *args:b.prephone(*args,helper=a),structural=structural,actual=b'synthetic-test-report',summary={'synthetic':'result'})
   # Execute the actual exact replacement assignment and actual unchanged
   # downstream call. The very object published must survive in this scope.
   exec(compile(textwrap.dedent(b.NEW_BLOCK),'<derived-prephone-assignment>','exec'),ns)
   eval(compile(ast.fix_missing_locations(ast.Expression(calls[0])),'<actual-structural-call>','eval'),ns)
   self.assertIs(ns['phone'],a.phone)
   self.assertIs(structural.actual_tests.call_args.args[2],a.phone)
   structural.actual_tests.assert_called_once_with(ns['actual'],ns['summary'],a.phone)
 def test_full_normal_and_bounded_same_uuid_retry(self):
  for outcomes,retry in ((('ok',),False),(('timeout','ok'),True)):
   a,raw,life,error=self.run_fake(outcomes);self.assertIsNone(error)
   report=b.verify(raw,life,a.phone,positive=True);self.assertIs(report['retryUsed'],retry);self.assertEqual(report['uid'],UID)
   self.assertEqual([x[2] for x in a.status_calls],[240,180] if retry else [240])
   self.assertTrue(all(x[0]==[*SIM,'bootstatus',UID,'-b'] for x in a.status_calls))
   self.assertEqual([x[0][2] for x in a.calls],['boot','listapps','install','io'])
   self.assertEqual(b.verify(raw,life,a.phone)['outcome'],'ready')
   self.assertNotIn(b'/synthetic/app',raw);self.assertNotIn(b'display-map',raw)
 def test_red_exact_phase_and_no_retry_on_other_failures(self):
  for outcomes,fail,phase,expected,n in (
   (('ok',),'boot','boot-command','timeout',0),
   (('nonzero',),None,'bootstatus','nonzero',1),
   (('unreaped',),None,'bootstatus','error',1),
   (('unreaped-timeout',),None,'bootstatus','error',1),
   (('timeout','timeout'),None,'bootstatus-retry','timeout',2),
   (('ok',),'listapps','listapps-fresh','timeout',1),
   (('ok',),'install','install','timeout',1),
  ):
   with self.subTest(outcomes=outcomes,fail=fail):
    a,raw,life,error=self.run_fake(outcomes,fail);self.assertIsNotNone(error);self.assertEqual(len(a.status_calls),n)
    report=b.verify(raw,life,a.phone);self.assertEqual((report['phase'],report['outcome']),(phase,expected))
    with self.assertRaises(ValueError):b.verify(raw,life,a.phone,positive=True)
    if phase=='bootstatus' and expected=='error':self.assertIn(b'"ownedOutcome":"unreaped"',raw);self.assertIn(b'"ownedGroupReaped":false',raw)
 def test_replay_mutation_partial_boundary_and_no_invented_ready(self):
  a,raw,life,error=self.run_fake(('timeout','ok'));self.assertIsNone(error)
  import json
  rows=[json.loads(x) for x in raw.splitlines()]
  def encode(r):return b''.join(b.canonical(x)+b'\n' for x in r)
  for stage,key,value in (('bootstatus','seconds',1),('bootstatus','ownedGroupReaped',False),('bootstatus','ownedOutcome','error'),('boot-command','exitCode',7),('bootstatus-retry','observedTimeout',180),('install','stage','bootstatus-retry')):
   changed=copy.deepcopy(rows);r=next(x for x in changed if x.get('kind')=='end' and x.get('stage')==stage);r[key]=value
   with self.assertRaises(ValueError):b.verify(encode(changed),life,a.phone,positive=True)
  wrong=copy.deepcopy(rows);wrong[0]['udid']='AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA'
  with self.assertRaises(ValueError):b.verify(encode(wrong),life,a.phone,positive=True)
  with self.assertRaises(ValueError):b.verify(raw+raw,life,a.phone,positive=True)
  with self.assertRaises(ValueError):b.verify(raw,life,None,positive=True)
  with self.assertRaises(ValueError):b.verify(encode(rows[:-1]),life,a.phone,positive=True)
  i=next(i for i,x in enumerate(rows) if x.get('kind')=='begin' and x.get('stage')=='install')
  partial=copy.deepcopy(life);partial['diagnosticCompleted']=False;partial['events']=partial['events'][:1]
  self.assertEqual(b.verify(encode(rows[:i+1]),partial)['outcome'],'incomplete')
  self.assertEqual(b.verify(encode(rows[:i+1]),partial)['phase'],'install')
 def test_actual_local_owned_status_only_then_reap(self):
  helper=b.status_helper(ROOT);report={}
  with patch.object(helper,'FIRST',.05):
   with self.assertRaises(sp.TimeoutExpired):helper.owned_status([sys.executable,'-c','import time; time.sleep(30)'],report,'status',.05)
  self.assertEqual(report['bootSteps'][0]['status'],'timeout');self.assertIs(report['bootSteps'][0]['ownedGroupReaped'],True)
if __name__=='__main__':unittest.main()
