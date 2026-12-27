"""Synthetic V7 receiver boundaries; no actual V7 or native evidence."""
import copy,math,subprocess as sp,sys,types,unittest
from pathlib import Path
import diagnostic as p
REPO=Path(sys.argv.pop(1)).resolve()
OLD_TEST_SHA='c523d7ecdc3058b84b1c975b410d941e021e113f63a1c896a10ec97710b0fbb1'
OLD_RUN_SHA='215106d4476a08e9fd0cd62fe360b69ddd64bb37bf1dc7ba5566169dc442980e'
def checked(folder,name,sha,ref):
 path=REPO/folder/name;raw=path.read_bytes()
 p.need(raw==p.git(REPO,'show',ref+':'+folder+'/'+name) and p.sha(raw)==sha,'exact synthetic fixture input')
 return path,raw
def module(name,path,raw):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m=p.load(REPO);r=module('v7_synthetic_v6_run',*checked(p.OLD,'run.py',OLD_RUN_SHA,p.OLD_FREEZE));d=module('v7_synthetic_v6_diag',*checked(p.OLD,'diagnostic.py',p.OLD_SHA,p.OLD_FREEZE))
  path,raw=checked(p.OLD,'test_window.py',OLD_TEST_SHA,p.OLD_FREEZE);text=raw.decode()
  text=p.once(text,'import run as r,diagnostic as d\n','')
  text=p.once(text,"REPO=Path(sys.argv.pop(1)).resolve();REF=r.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
  old=types.ModuleType('v7_prior_synthetic_fixture');old.__file__=str(path);old.__dict__.update(r=r,d=d,REPO=REPO,REF=p.git(REPO,'rev-parse','HEAD').decode().strip());exec(compile(text,old.__file__,'exec'),old.__dict__)
  old.Tests.setUpClass();cls.f=old.Tests();cls.old=d.load(REPO)
  cls.stage=p.module('v7_exact_stage_test_run',REPO/p.SOURCE/'run.py')
  path,raw=checked(p.SOURCE,'test_stage.py',p.SOURCE_SHA['test_stage.py'],p.FREEZE)
  text=p.once(raw.decode(),'import run as r\n','');text=p.once(text,'REPO=Path(sys.argv.pop(1)).resolve()\n','')
  f=types.ModuleType('v7_exact_stage_test_fixture');f.__file__=str(path);f.__dict__.update(r=cls.stage,REPO=REPO);exec(compile(text,str(path),'exec'),f.__dict__);cls.s=f
 def pack(self,a,b):
  b[-1]['diagnostic']=copy.deepcopy(a);return self.f.rawfixture.pack(a,b)
 def replay(self,a,b):
  return self.m.positive(self.pack(a,b),*self.m.sources(REPO))
 def full(self):
  a,b=self.f.receipt(True,False,True);a['kind']=p.KIND;return a,b
 def partial(self,both=True):
  a,b=self.full();first=a['rows'][0]
  if both:first['raw']+=a['rows'][1]['raw'];first['ports']['LCD-1']='3'
  a['rows']=[first]
  for k in ('closedBothBefore','closedBothAfter','portsConsistent'):a.pop(k)
  a.update(nativeHingeVerified=False,mappingObserved=False,blocker='TimeoutError: native marker deadline')
  cut=next(i for i,x in enumerate(b) if 'pose' in x)
  b[cut-1]['stdout']=first['raw'];b[cut]['pose']=copy.deepcopy(first);b=b[:cut+1]+[{'diagnostic':copy.deepcopy(a)}]
  o=self.s.envelope(self.s.fixed()[:4]);o.update(testSince=9,closedEndEpoch=first['end']['post'][-1]['epoch'])
  a['openedObservation']=o
  return a,b
 def start(self,from_=0):
  return self.s.start_member(dict(phase='opened',requestEpoch=122.2,fromRadians=from_,toRadians=math.pi,pre=[dict(epoch=123,radians=math.pi,width=669,height=951),dict(epoch=124,radians=math.pi,width=669,height=951)]))
 def test_full_v6_gate_unchanged_and_observation_excluded(self):
  a,b=self.full();new=self.replay(a,b)
  prior,rows=self.f.receipt(True,False,True);old=self.old.positive(self.pack(prior,rows),*self.old.sources(REPO))
  self.assertEqual(new,old);self.assertTrue(new['mappingObserved']);self.assertFalse(new['productEvidence'])
  a['openedObservation']=self.s.envelope()
  with self.assertRaises(ValueError):self.replay(a,b)
  prior,rows=self.f.receipt(True,False,True)
  with self.assertRaises(ValueError):self.replay(prior,rows)
 def test_partial_with_both_or_single_active_lcd_and_observed_timestamp(self):
  for both in (False,True):
   a,b=self.partial(both);result=self.replay(a,b)
   self.assertEqual(result['classification'],'authenticated-closed-before-row-opened-stage-observation-failed')
   self.assertIs(result['closedBeforeBothLCDObserved'],both);self.assertEqual(result['completedPoseRows'],1)
   self.assertFalse(any(result[k] for k in ('openedObserved','closedAfterObserved','nativeHingeVerified','mappingObserved','pairedMappingPrerequisiteObserved','fullXCTestResultObserved','productEvidence','recordingAttempted')))
   stage=result['openedStageObservation'];self.assertEqual(stage['lastObservedStage'],'set-call');self.assertEqual(stage['lastStageWithRecordedEpochAtOrBeforeWaitEnd'],'set-call')
   self.assertEqual(stage['fileAvailabilityAtWaitEnd'],'not-established');self.assertEqual(stage['cause'],'not-established')
  a,b=self.partial();a['openedObservation']['markers'][-1]=self.s.item(3,'set-call',400.5,288.5,targetRadians=math.pi)
  v=self.replay(a,b)['openedStageObservation'];self.assertEqual(v['lastObservedStage'],'set-call');self.assertEqual(v['lastStageWithRecordedEpochAtOrBeforeWaitEnd'],'from-return')
 def test_start_marker_terminal_and_from_readback_contradictions(self):
  a,b=self.partial();o=a['openedObservation'];o['markers']=self.s.fixed()[:7];o['markers'][-1]=self.s.item(6,'verify-return',122.6,10.6,radians=0);o['startMarker']=self.start()
  with self.assertRaises(ValueError):self.replay(a,b)
  a,b=self.partial();o=a['openedObservation'];rows=self.s.fixed();self.s.sample(rows,1,123,11,False);rows.append(self.s.item(len(rows),'stable-timeout',153,40.7));o['markers']=rows;o['startMarker']=self.start()
  with self.assertRaises(ValueError):self.replay(a,b)
  a,b=self.partial();o=a['openedObservation'];o['markers'][2]=self.s.item(2,'from-return',122.2,10.2,radians=.01);o['startMarker']=self.start(0)
  with self.assertRaises(ValueError):self.replay(a,b)
  o['startMarker']=self.start(.01);result=self.replay(a,b);self.assertTrue(result['openedStartMarkerObserved']);self.assertFalse(result['openedObserved']);self.assertFalse(result['mappingObserved'])
  # Valid marker may exist after best-effort journal stopped earlier.
  a,b=self.partial();o=a['openedObservation'];o['markers']=o['markers'][:2];o['startMarker']=self.start();result=self.replay(a,b)
  self.assertTrue(result['openedStartMarkerObserved']);self.assertFalse(result['fullXCTestResultObserved'])
 def test_partial_rejects_raw_ledger_mutations_and_prior_v6(self):
  for bad in ('different-port','wrong-device','wrong-blocker','bad-stage-digest','wrong-closed-epoch','cleanup','full-flag','extra-pose','duplicate-query','wrong-invocation','report-log','wrong-kind'):
   a,b=self.partial();o=a['openedObservation'];q=next(x for x in b if x.get('label')=='pose-closed-before');row=next(x for x in b if 'pose' in x)
   if bad=='different-port':a['rows'][0]['ports']['LCD-1']='8';row['pose']=copy.deepcopy(a['rows'][0])
   elif bad=='wrong-device':q['argv'][3]='other'
   elif bad=='wrong-blocker':a['blocker']='RuntimeError: different'
   elif bad=='bad-stage-digest':o['markers'][0]['sha256']='0'*64
   elif bad=='wrong-closed-epoch':o['closedEndEpoch']+=1
   elif bad=='cleanup':a['cleanupConfirmed']=False
   elif bad=='full-flag':a['nativeHingeVerified']=True
   elif bad=='extra-pose':a['rows'].append(copy.deepcopy(a['rows'][0]))
   elif bad=='duplicate-query':b.insert(b.index(q),copy.deepcopy(q))
   elif bad=='wrong-invocation':next(x for x in b if 'exactInvocation' in x)['exactInvocation'][-1]='wrong'
   elif bad=='wrong-kind':a['kind']=p.OLD_KIND
   with self.subTest(bad=bad),self.assertRaises((RuntimeError,ValueError,KeyError)):
    if bad=='report-log':
     contents=self.pack(a,b);contents['checks.json']=contents['checks.json'].replace(b'TimeoutError: native marker deadline',b'TimeoutError: different')
     self.m.positive(contents,*self.m.sources(REPO))
    else:self.replay(a,b)
  # V6 historical activation is never a V7 source-bound receipt.
  with self.assertRaises((ValueError,sp.SubprocessError)):p.classify(Path('/never/read'), '52063429338',p.OLD_ACT,REPO)
 def test_empty_capture_and_ordinary_blocked_no_promotion(self):
  a,b=self.partial();a['openedObservation'].update(markers=[],startMarker=None,captureError='invalid-stage-files')
  result=self.replay(a,b);self.assertEqual(result['openedStageObservation']['captureError'],'invalid-stage-files');self.assertFalse(result['mappingObserved'])
  a,b=self.partial();a.pop('openedObservation');result=self.replay(a,b)
  self.assertEqual(result['classification'],'blocked-or-incomplete-no-pose-proof')
if __name__=='__main__':unittest.main()
