"""Synthetic source/observation controls only — no actual simulator, no native claim."""
import copy,json,math,os,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import run as r
REPO=Path(sys.argv.pop(1)).resolve()
SESSION='duo-pose-12345678-9ABC-4DEF-8012-3456789ABCDE'
PREVIOUS={'phase':'closed-before','end':{'post':[{'epoch':120},{'epoch':121}]}}
def item(i,n,t,u,a=0,**d):
 raw=json.dumps(dict(seq=i,stage=n,epoch=t,uptime=u,attempt=a,details=d),sort_keys=True,separators=(',',':'))
 return dict(name=f'opened-stage-{i:04d}.json',raw=raw,sha256=r.sha(raw.encode()))
def start_member(row):
 raw=json.dumps(row,sort_keys=True);return dict(name='opened.start.json',raw=raw,sha256=r.sha(raw.encode()))
def envelope(markers=None,**kw):
 return dict(version='DUO-OPEN-STAGES-1',phase='opened',session=SESSION,testSince=100,closedEndEpoch=121,waitStartEpoch=125,waitEndEpoch=400,captureEndEpoch=401,elapsedBeforeWait=25,elapsedAtWaitEnd=300,globalLimit=300,waitError='TimeoutError',processExit=None,processPollEpoch=400.1,markers=[] if markers is None else markers,startMarker=None,captureError=None,**kw)
def fixed():
 return [item(0,'phase-enter',122,10),item(1,'from-call',122.1,10.1),item(2,'from-return',122.2,10.2,radians=0),item(3,'set-call',122.3,10.3,targetRadians=math.pi),item(4,'set-return',122.4,10.4),item(5,'verify-call',122.5,10.5),item(6,'verify-return',122.6,10.6,radians=math.pi),item(7,'stable-enter',122.7,10.7,limitUptime=40.7)]
def sample(rows,a,t,u,good=True):
 w,h=(669,951) if good else (466,678)
 rows.extend([item(len(rows),'sample-frame-call',t,u,a),item(len(rows)+1,'sample-angle-call',t+.01,u+.01,a,width=w,height=h),item(len(rows)+2,'sample-state-call',t+.02,u+.02,a,radians=math.pi),item(len(rows)+3,'sample-result',t+.03,u+.03,a,foreground=True,accepted=good,sampleEpoch=t+.025 if good else None)])
 return None if not good else dict(epoch=t+.025,radians=math.pi,width=w,height=h)
class Tests(unittest.TestCase):
 def test_exact_v6_adapter_and_unchanged_native_scope(self):
  old,text=r.previous(REPO);new=r.derive(text)
  expected="                else:start=wait_marker(test,directory,phase+'.start.json',since,deadline,out/'run.log')"
  a=new.index("                else:\n                    if phase=='opened':")
  b=new.index("\n                r=parse(regular(start,8192)",a)
  reverted=(new[:a]+expected+new[b:]).replace(r.KIND,r.OLD_KIND).replace(r.FIX,r.OLD_FIX)
  self.assertEqual(reverted,text)
  native=r.load(REPO);self.assertEqual(native.SOURCE_SHA,r.FIX);self.assertEqual(native.DIR,r.HERE);self.assertEqual(native.PHASES,('closed-before','opened','closed-after'))
  cwd=Path.cwd()
  try:os.chdir(REPO);native.check()
  finally:os.chdir(cwd)
  fixture=(r.HERE/'DuoPoseMappingUITests.swift').read_text()
  prior=(REPO/'ci/duo-pose-mapping-preflight-draft/DuoPoseMappingUITests.swift').read_text()
  self.assertEqual(fixture.count('hinge.angle = target'),prior.count('hinge.angle = target'))
  self.assertEqual(fixture.count('app.frame'),prior.count('app.frame'))
  self.assertEqual(fixture.count('app.state'),prior.count('app.state'))
  self.assertEqual(fixture.count('hinge.angle'),prior.count('hinge.angle'))
  for x in ('systemUptime + 30','systemUptime + 55','systemUptime + 20','abs(angle - (open ? Double.pi : 0)) <= 0.05','abs(min(f.width, f.height) - 669) <= 2','abs(max(f.width, f.height) - 951) <= 2','abs(f.width - 466) <= 2','abs(f.height - 678) <= 2','XCTAssertNotNil(sample(open)', 'let post = try stable(open)'):
   self.assertEqual(fixture.count(x),prior.count(x),x)
  self.assertIn('deadline=time.monotonic()+300',new);self.assertIn('pose_query(v2,strict_inventory_run',new)
 def test_transition_prefixes_and_post_wait_stage_not_causal(self):
  markers=fixed()
  for i in range(len(markers)+1):
   result=r.verify_observation(envelope(markers[:i]),PREVIOUS)
   self.assertEqual(result['cause'],'not-established')
   self.assertEqual(result['lastObservedStage'],None if not i else r.parse(markers[i-1]['raw'])['stage'])
  later=copy.deepcopy(markers[:4]);later[-1]=item(3,'set-call',400.5,288.5,targetRadians=math.pi)
  result=r.verify_observation(envelope(later),PREVIOUS)
  self.assertEqual(result['lastObservedStage'],'set-call');self.assertEqual(result['lastObservedByWaitEnd'],'from-return')
 def test_real_sample_predicate_consecutive_and_marker_binding(self):
  rows=fixed();good1=sample(rows,1,123,11);sample(rows,2,124,12,False);good2=sample(rows,3,125,13);good3=sample(rows,4,126,14)
  # Prior valid but interrupted sample must not count toward the settled pair.
  rows.append(item(len(rows),'stable-return',126.1,14.1,count=2))
  rows.append(item(len(rows),'marker-write-call',126.2,14.2))
  rows.append(item(len(rows),'marker-write-return',126.3,14.3))
  marker=dict(phase='opened',requestEpoch=122.2,fromRadians=0,toRadians=math.pi,pre=[good2,good3])
  o=envelope(rows);o['startMarker']=start_member(marker)
  result=r.verify_observation(o,PREVIOUS);self.assertEqual(result['completedSamples'],4);self.assertEqual(result['acceptedSamples'],3);self.assertTrue(result['startMarkerObserved'])
  bad=copy.deepcopy(o);bad['startMarker']=start_member(dict(marker,pre=[good1,good3]))
  with self.assertRaises(RuntimeError):r.verify_observation(bad,PREVIOUS)
  bad=copy.deepcopy(o);bad['startMarker']=None
  with self.assertRaises(RuntimeError):r.verify_observation(bad,PREVIOUS)
  interrupted=fixed();sample(interrupted,1,123,11);sample(interrupted,2,124,12,False);sample(interrupted,3,125,13)
  interrupted.append(item(len(interrupted),'stable-return',125.1,13.1,count=2))
  with self.assertRaises(RuntimeError):r.verify_observation(envelope(interrupted),PREVIOUS)
 def test_wrong_assertion_timeout_and_malformed_records(self):
  wrong=fixed()[:7];wrong[-1]=item(6,'verify-return',122.6,10.6,radians=0)
  self.assertEqual(r.verify_observation(envelope(wrong),PREVIOUS)['lastObservedStage'],'verify-return')
  with self.assertRaises(RuntimeError):r.verify_observation(envelope(wrong+[fixed()[-1]]),PREVIOUS)
  rows=fixed();sample(rows,1,123,11,False)
  rows.append(item(len(rows),'stable-timeout',153,40.7))
  self.assertEqual(r.verify_observation(envelope(rows),PREVIOUS)['lastObservedStage'],'stable-timeout')
  for bad in ('gap','duplicate','digest','early','bad-sample','timeout','wrong-deadline','bad-poll'):
   o=envelope(copy.deepcopy(rows))
   if bad=='gap':o['markers'].pop(1)
   elif bad=='duplicate':o['markers'].insert(1,o['markers'][0])
   elif bad=='digest':o['markers'][0]['sha256']='0'*64
   elif bad=='early':o['elapsedAtWaitEnd']=299
   elif bad=='bad-sample':
    i=11;s=r.parse(o['markers'][i]['raw']);o['markers'][i]=item(i,'sample-result',s['epoch'],s['uptime'],1,foreground=True,accepted=True,sampleEpoch=s['epoch'])
   elif bad=='timeout':o['markers'][-1]=item(12,'stable-timeout',124,12)
   elif bad=='wrong-deadline':o['globalLimit']=301
   else:o['processPollEpoch']=399
   with self.assertRaises((RuntimeError,ValueError)):r.verify_observation(o,PREVIOUS)
 def test_actual_read_only_collector_mock_and_unsafe_prefix(self):
  with tempfile.TemporaryDirectory() as t:
   folder=Path(t).resolve()/SESSION;folder.mkdir();markers=fixed()[:4]
   for x in markers:(folder/x['name']).write_text(x['raw'])
   proc=types.SimpleNamespace(poll=lambda:None)
   with patch.object(r.time,'time',side_effect=[400,400.1,401]),patch.object(r.time,'monotonic',return_value=500):
    o=r.collect_opened(folder,proc,100,121,500,125,225,TimeoutError('native marker deadline'))
   self.assertEqual(o['markers'],markers);self.assertEqual(r.verify_observation(o,PREVIOUS)['lastObservedStage'],'set-call')
   self.assertEqual(len(list(folder.iterdir())),4)
   (folder/markers[1]['name']).unlink()
   with patch.object(r.time,'time',side_effect=[400,400.1,401]),patch.object(r.time,'monotonic',return_value=500):
    o=r.collect_opened(folder,proc,100,121,500,125,225,TimeoutError())
   self.assertEqual(o['captureError'],'invalid-stage-files');self.assertEqual(o['markers'],[])
   self.assertIsNone(r.verify_observation(o,PREVIOUS)['lastObservedStage'])
if __name__=='__main__':unittest.main()
