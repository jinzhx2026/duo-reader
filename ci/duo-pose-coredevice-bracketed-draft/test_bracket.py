"""Exact source and synthetic native hinge + bracket replay; no native simulator."""
import copy,json,math,os,subprocess as sp,sys,types,unittest
from pathlib import Path
import diagnostic as d,run as runner
REPO=Path(sys.argv.pop(1)).resolve();REF=runner.git(REPO,'rev-parse','HEAD').decode().strip()
UID='12345678-9ABC-4DEF-8012-3456789ABCDE';SESSION='duo-pose-12345678-9ABC-4DEF-8012-3456789ABCD1'
V6_TEST='ci/duo-pose-query-window-v6-draft/test_window.py';V6_TEST_SHA='c523d7ecdc3058b84b1c975b410d941e021e113f63a1c896a10ec97710b0fbb1'
V4_TEST='ci/duo-coredevice-display-active-field-v4-draft/test_active.py';V4_TEST_SHA='ba53a51c90c622e26878407791df0febc353dbd949c834d4084e810244557ed1'
def load_fixtures():
 # Exact already-reviewed synthetic test data only, never actual raw.
 v6r=d.module('synthetic_v6_run',REPO/'ci/duo-pose-query-window-v6-draft/run.py')
 v6d=d.module('synthetic_v6_receiver',REPO/'ci/duo-pose-query-window-v6-draft/diagnostic.py')
 p=d.exact(REPO,REF,V6_TEST,V6_TEST_SHA,d.V6_FREEZE);text=p.read_text()
 text=runner.once(text,'import run as r,diagnostic as d\n','');text=runner.once(text,"REPO=Path(sys.argv.pop(1)).resolve();REF=r.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
 m=types.ModuleType('exact_v6_pose_synthetic');m.__file__=str(p);m.__dict__.update(r=v6r,d=v6d,REPO=REPO,REF=REF);exec(compile(text,str(p),'exec'),m.__dict__);m.Tests.setUpClass()
 core=d.module('synthetic_v4_wrapper',REPO/runner.CORE);q=d.exact(REPO,REF,V4_TEST,V4_TEST_SHA,runner.CORE_FREEZE)
 text=q.read_text();text=runner.once(text,'import diagnostic as d\n','');text=runner.once(text,"REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
 x=types.ModuleType('exact_v4_display_synthetic');x.__file__=str(q);x.__dict__.update(d=core,REPO=REPO,REF=REF);exec(compile(text,str(q),'exec'),x.__dict__);x.Tests.setUpClass();x.Tests.g['d'].NAME=runner.NAME
 return m.Tests(),x.Tests.g
def help(leaf):return 'USAGE: devicectl device info '+leaf+' --device <uuid|ecid|serial_number|udid|name|dns_name> [--verbose] [--json-output <path>]\n  -d, --device <uuid|ecid|serial_number|udid|name|dns_name>  Identifier.\n  -j, --json-output <path>  JSON result path.'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m,cls.native,cls.v,cls.rec,cls.v7,cls.stage=d.load(REPO);cls.br=cls.native.bracket;cls.core=cls.native.core;cls.f,cls.g=load_fixtures()
 def pack(self,report,rows):
  return {'checks.json':self.br.canon(report),'run.log':b'native diagnostic synthetic\n'+b''.join(self.br.canon(x)+b'\n' for x in rows+[{'diagnostic':report}]),'toolchain.txt':('\n'.join(self.native.SDK)+'\n').encode()}
 def replay(self,report,rows):return d.replay(self.pack(report,rows),self.m,self.native,self.v,self.rec,self.v7,self.stage)
 def fixture(self,runtime=False,retried=False,metal=False,active=True):
  old,raw=self.f.receipt(runtime,retried,metal);old=copy.deepcopy(old);records=[];br=self.br;n=self.native;core=self.core
  # Synthetic exact previous startup, not a fabricated real result.
  for x in raw:
   if 'diagnostic' in x or 'pose' in x or x.get('label','').startswith('pose-'):continue
   if x.get('label') in ('summary','exact-tests'):continue
   x=copy.deepcopy(x)
   if 'argv' in x:x['argv']=[n.NAME if a==runner.OLD_NAME else a for a in x['argv']]
   if 'stdout' in x:x['stdout']=x['stdout'].replace(runner.OLD_NAME,n.NAME)
   records.append(x)
   if x.get('label')=='sdk':
    for leaf in ('details','displays'):records.append(dict(label='coredevice-'+leaf+'-help',argv=core.DEV+[leaf,'--help'],code=0,stdout=help(leaf),stderr=''))
  deadline=1309;items=[];last=9
  for i,p in enumerate(old['rows']):
   phase=p['phase'];q0=p['queryStart'];m0=1000+q0
   start=br.start_record(phase,UID,SESSION,p['request'],br.canon(p['request']),q0,m0,deadline)
   records.append({'coredeviceBracketStart':start});events=[]
   for j,leaf in enumerate(br.LEAVES):
    actual='details' if leaf=='details-after' else leaf;argv=core.DEV+[actual,'--device',UID,'--json-output',f'/tmp/duo-coredevice-{leaf}-{i}synthetic/output.json']
    result=self.g['detail'](argv) if actual=='details' else self.g['displays'](argv)
    if actual=='displays' and active:
     # Synthetic state may vary independently from actual hinge markers.
     result['result']['displays'][0]['active']=(i!=1);result['result']['displays'][1]['active']=(i==1)
    rawj=br.canon(result);bw=q0+.25*j;bm=m0+.25*j
    timing=dict(hostStartEpoch=bw+.01,hostEndEpoch=bw+.2,hostStartMonotonic=bm+.01,hostEndMonotonic=bm+.2)
    q=dict(label='coredevice-'+leaf,argv=argv,timeoutSeconds=br.budget(p['request']['requestEpoch'],q0,m0,deadline,bw,bm),status='returned',code=0,stdout='',stderr='',jsonState='observed',json=dict(raw=rawj.decode(),bytes=len(rawj),sha256=br.sha(rawj)),timing=timing)
    event=dict(phase=phase,budgetEpoch=bw,budgetMonotonic=bm,row=q);events.append(event);records.append({'coredeviceBracketQuery':event})
   observed=br.validate_queries(core,start,events,set());self.assertEqual(observed['status'],'complete-bracketed-observation')
   item=dict(phase=phase,session=SESSION,request=p['request'],requestRaw=start['requestRaw'],queryStart=q0,queryStartMonotonic=m0,queryEnd=p['queryEnd'],queryEndMonotonic=1000+p['queryEnd'],bracket=observed,ackEpoch=p['ackEpoch'],ackMonotonic=1000+p['ackEpoch'],ackPublishedEpoch=p['ackEpoch']+.1,ackPublishedMonotonic=1000+p['ackEpoch']+.1,end=p['end'],endRaw=br.blob(br.canon(p['end'])))
   last,obs=br.complete_pose(n,core,item,start,events,set(),phase,UID,SESSION,last,deadline);items.append(item);records.append({'pose':item})
  for x in raw:
   if x.get('label') in ('summary','exact-tests'):
    x=copy.deepcopy(x);x['stdout']=x['stdout'].replace(runner.OLD_NAME,n.NAME);records.append(x)
  for k in ('closedBothBefore','closedBothAfter','portsConsistent'):old.pop(k)
  old.update(kind=runner.KIND,mappingObserved=False,nativeHingeAndBracketedDisplayObservations=True,rows=items,testSince=9,caseDeadlineMonotonic=deadline,testExitMonotonic=1058)
  return old,records
 def test_exact_v7_fixture_scope_and_original_caps(self):
  old,text,br,core=runner.previous(REPO);new=runner.derive(text)
  for token in ("cmd('bootstatus',SIM+['bootstatus',fresh,'-b'],180)",'ensure_runtime(cmd,jsoncmd,report)','ensure_metal(v2,strict_inventory_run,emit,report)','deadline=time.monotonic()+300','pose_window(r[\'requestEpoch\'],times[-1],q0,q1,acktime)','ack_fresh(test,r[\'requestEpoch\'],acktime,deadline)','collect_opened(directory,test,since,last,deadline,stage_wait_wall,stage_wait_mono,wait_error)','rec=module'):
   self.assertEqual(new.count(token),text.count(token),token)
  self.assertNotIn("SIM+['io',fresh,'enumerate']",new)
  self.assertIn('bracket.collect(core,start_record',new)
  self.assertEqual(self.native.DIR,REPO/'ci/duo-pose-open-stage-v7-draft')
  self.assertEqual((br.CAP,br.FRESH,br.GLOBAL,br.LEAF_CAP),(40,55,300,30))
  self.assertEqual(br.budget(100,105,200,500,105,200),30)
  self.assertEqual(br.budget(100,105,200,500,140,235),5)
  self.assertEqual(br.budget(100,140,200,500,150,210),5)
  self.assertEqual(br.budget(100,105,200,204.9,105,200),4)
  for bad in ((100,105,200,500,145,240),(100,140,200,500,155,215),(100,105,200,200.9,105,200),(100,105,200,500,104,200)):
   with self.assertRaises(ValueError):br.budget(*bad)
 def test_full_actual_shape_all_prior_runtime_metal_inventory_variants(self):
  for a in (False,True):
   for b in (False,True):
    for c in (False,True):
     r,rows=self.fixture(a,b,c,active=a);result=self.replay(r,rows)
     self.assertTrue(result['nativeHingeVerified']);self.assertTrue(result['nativeHingeAndBracketedDisplayObservations']);self.assertTrue(result['fullXCTestResultObserved']);self.assertFalse(result['mappingObserved']);self.assertFalse(result['capabilityPass']);self.assertFalse(result['productEvidence'])
     self.assertEqual(result['completedPoseRows'],3);self.assertEqual(set(result['observationsByPhase']),set(self.native.PHASES))
     self.assertTrue(all(x['deviceSelfIdentifying'] is False for x in result['observationsByPhase'].values()))
 def test_partial_closed_and_open_query_blocker_no_full_proof(self):
  r,rows=self.fixture();i=next(i for i,x in enumerate(rows) if x.get('coredeviceBracketStart',{}).get('phase')=='opened')
  # A genuine completed closed row, then actual opened pre + details + display
  # raw query fails schema. No ACK or completed opened row.
  partial=copy.deepcopy(rows[:i+3]);q=partial[-1]['coredeviceBracketQuery']['row'];j=self.br.obj(q['json']['raw']);j['result']['displays'][1]['unobserved']=True;rawj=self.br.canon(j);q['json']=dict(raw=rawj.decode(),bytes=len(rawj),sha256=self.br.sha(rawj))
  r.update(nativeHingeVerified=False,nativeHingeAndBracketedDisplayObservations=False,rows=r['rows'][:1],blocker='ValueError: actual CoreDevice bracket display-schema-review-required');r.pop('testExitMonotonic')
  result=self.replay(r,partial);self.assertEqual(result['completedPoseRows'],1);self.assertFalse(result['nativeHingeVerified']);self.assertEqual(result['pendingPhase']['status'],'display-schema-review-required');self.assertFalse(result['pendingPhase']['completePose'])
  # Exact prior opened stage journal when no opened marker exists.
  r2=copy.deepcopy(r);r2['blocker']='TimeoutError: native marker deadline';r2['openedObservation']=dict(version='DUO-OPEN-STAGES-1',phase='opened',session=SESSION,testSince=9,closedEndEpoch=17,waitStartEpoch=18,waitEndEpoch=309,captureEndEpoch=310,elapsedBeforeWait=9,elapsedAtWaitEnd=300,globalLimit=300,waitError='TimeoutError',processExit=None,processPollEpoch=309.1,markers=[],startMarker=None,captureError=None)
  x=self.replay(r2,rows[:i]);self.assertEqual(x['completedPoseRows'],1);self.assertFalse(x['fullXCTestResultObserved']);self.assertEqual(x['openedStageObservation']['cause'],'not-established')
  r2['openedObservation']['testSince']=8
  with self.assertRaises(ValueError):self.replay(r2,rows[:i])
 def test_no_ack_on_deadline_or_wrong_identity_and_raw_replay_negatives(self):
  r,rows=self.fixture();start=next(x['coredeviceBracketStart'] for x in rows if 'coredeviceBracketStart' in x);ev=[x['coredeviceBracketQuery'] for x in rows if x.get('coredeviceBracketQuery',{}).get('phase')=='closed-before']
  br=self.br;core=self.core
  bad=copy.deepcopy(ev);q=bad[0]['row'];v=br.obj(q['json']['raw']);v['result']['identifier']='12345678-9ABC-4DEF-8012-3456789ABCD0';raw=br.canon(v);q['json']=dict(raw=raw.decode(),bytes=len(raw),sha256=br.sha(raw))
  self.assertEqual(br.validate_queries(core,start,bad[:1],set())['status'],'details-identity-or-schema-rejected')
  with self.assertRaises(ValueError):br.validate_queries(core,start,bad,set())
  q=copy.deepcopy(ev[:1]);q[0]['row']['timing']['hostEndMonotonic']=start['queryStartMonotonic']+41
  self.assertEqual(br.validate_queries(core,start,q,set())['status'],'query-window-exceeded')
  for change in ('raw','wrong-uid','budget','duplicate','late-wall','late-mono','wrong-details','missing-after','fake-mapping','wrong-summary','fake-ack'):
   rr=copy.deepcopy(r);rs=copy.deepcopy(rows);i=next(i for i,x in enumerate(rs) if 'coredeviceBracketQuery' in x)
   if change=='raw':rs[i]['coredeviceBracketQuery']['row']['json']['sha256']='0'*64
   elif change=='wrong-uid':rs[i]['coredeviceBracketQuery']['row']['argv'][6]='12345678-9ABC-4DEF-8012-3456789ABCD0'
   elif change=='budget':rs[i]['coredeviceBracketQuery']['row']['timeoutSeconds']=31
   elif change=='duplicate':rs.insert(i,copy.deepcopy(rs[i]))
   elif change=='late-wall':rs[i]['coredeviceBracketQuery']['row']['timing']['hostEndEpoch']=100
   elif change=='late-mono':rs[i]['coredeviceBracketQuery']['row']['timing']['hostEndMonotonic']=5000
   elif change=='wrong-details':rs[i]['coredeviceBracketQuery']=copy.deepcopy(bad[0])
   elif change=='missing-after':rs.pop(i+2)
   elif change=='fake-mapping':rr['mappingObserved']=True
   elif change=='wrong-summary':next(x for x in rs if x.get('label')=='summary')['stdout']=next(x for x in rs if x.get('label')=='summary')['stdout'].replace(UID,'wrong')
   elif change=='fake-ack':
    rr['rows'][0]['ackPublishedEpoch']=100;next(x for x in rs if 'pose' in x)['pose']=copy.deepcopy(rr['rows'][0])
   with self.assertRaises((RuntimeError,ValueError,KeyError)):self.replay(rr,rs)
if __name__=='__main__':unittest.main()
