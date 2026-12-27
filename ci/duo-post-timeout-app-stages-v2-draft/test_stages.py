"""Source-only V1 exact fixture and V2 passive diagnostic replay."""
import base64,copy,plistlib,sys,types,unittest
from pathlib import Path
import diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()
UID='12345678-9ABC-4DEF-8012-3456789ABCDE'
TEST='ci/duo-post-timeout-app-capability-draft/test_probe.py';TEST_SHA='910c65e32d549bba74461cc4ee57b0ff09a2d9984ead49906539f2e80f020b7c'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  old,text,stage=d.previous(REPO,REF);cls.n=d.load(REPO,REF);cls.m=cls.n.modules(REPO,REF);cls.a=cls.n.app;cls.stage=stage;cls.old=old
  p=REPO/TEST;raw=p.read_bytes();d.need(d.sha(raw)==TEST_SHA and raw==d.git(REPO,'show',d.FREEZE+':'+TEST),'exact prior synthetic fixture')
  t=d.once(raw.decode(),'import diagnostic as d\n','');t=d.once(t,"REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
  m=types.ModuleType('exact_v1_timeout_app_fixture');m.__file__=str(p);m.__dict__.update(d=old,REPO=REPO,REF=REF);exec(compile(t,str(p),'exec'),m.__dict__);m.Tests.setUpClass();cls.oldfixture=m.Tests()
 def stage_snapshot(self,data,phase,variant):
  a=self.a;stage=self.stage
  before=phase=='before-launch';rows={n:dict(status='absent',raw=None) for n in stage.PHASES}
  field={
    'did-finish-enter':{},'arguments-observed':dict(argCount=3,flagCount=1,flagIndex=1,trailingCount=0,shapedCandidate=a.nonce(UID),acceptedNonce=a.nonce(UID)),
    'did-finish-return':{},'active-enter':dict(state='active',noncePresent=True,bundleMatches=True),'active-guard-passed':{},'marker-write-return':dict(result='succeeded')}
  if variant=='trailing':
   field['arguments-observed'].update(argCount=4,trailingCount=1,acceptedNonce=None);field['active-enter']['noncePresent']=False
  if variant=='inactive':field['active-enter']['state']='inactive'
  if variant=='write-failed':field['marker-write-return']['result']='failed'
  phases=stage.PHASES if variant in ('complete','write-failed') else stage.PHASES[:4] if variant in ('trailing','inactive') else ()
  if not before:
   for i,tag in enumerate(phases):
    row=dict(version='DUO-BOOT-STAGES-1',phase=tag,pid=42,bundle=a.BUNDLE,epoch=20+i,uptime=120+i,fields=field[tag]);rows[tag]=dict(status='observed',raw=a.blob(a.canon(row)))
  return dict(phase=phase,container=str(data),captureStartEpoch=10 if before else 40,captureEndEpoch=11 if before else 41,captureStartMonotonic=110 if before else 140,captureEndMonotonic=111 if before else 141,files=rows)
 def fixture(self,variant='empty',boot='timeout',cleanup=True,scene=False):
  n=self.n;a=self.a
  old,rows,tool=self.oldfixture.fixture(boot=boot,cleanup=cleanup);rows=copy.deepcopy(rows);out=[]
  raw={'CFBundleIdentifier':a.BUNDLE,'CFBundleExecutable':a.NAME}
  if scene:raw['UIApplicationSceneManifest']={}
  info=plistlib.dumps(raw);config=dict(status='observed',raw=base64.b64encode(info).decode(),bytes=len(info),sha256=a.sha(info))
  data=None
  for row in rows:
   if 'argv' in row:
    row['argv']=[x.replace(self.old.NAME,d.NAME) for x in row['argv']];row['stdout']=row['stdout'].replace(self.old.NAME,d.NAME)
   if row.get('json') is not None:
    x=row['json']['raw'].replace(self.old.NAME,d.NAME).encode();row['json']=a.blob(x)
   if 'appWork' in row:row['appWork']['sourceSHA']={k:d.sha((d.HERE/k).read_bytes()) for k in ('AppDelegate.swift','project.yml')}
   if 'appArtifact' in row:row['appArtifact']['metadata']['infoSHA256']=a.sha(info)
   if row.get('label')=='probe-data-container':data=Path(row['stdout'].strip())
   if row.get('appMarker',{}).get('wait') is True and variant!='complete':
    row['appMarker']['evidence'].update(status='absent',marker=None)
   out.append(row)
   if row.get('appArtifact',{}).get('label')=='installed':out.append({'appLifecycleConfig':config})
   if 'appMarker' in row:out.append({'appStages':self.stage_snapshot(data,'after-original-marker-wait' if row['appMarker']['wait'] else 'before-launch',variant)})
  seed=dict(udid=UID,deviceCreated=True,cleanupReport=old['cleanupReport']);driver=n.Replay(out,seed)
  report=n.plan(self.m,driver,True);self.assertEqual(driver.i,len(out))
  return report,out,tool
 def test_exact_v1_scope_and_unmodified_foreground_gate(self):
  old,text,_=d.previous(REPO,REF);s=d.derive(text)
  for token in ("end=time.monotonic()+10","SIM+['launch',uid,BUNDLE,'--duo-boot-probe-nonce',nonce(uid)]","SIM+['install',uid,str(p)],60","marker_value(marker,data,uid,pid)","need(all(built[k]==installed[k]"):
   if token.startswith('marker_value(marker'):self.assertIn(token,s)
   else:self.assertEqual(s.count(token),text.count(token),token)
  original=(REPO/'ci/duo-post-timeout-app-capability-draft/AppDelegate.swift').read_text();new=(d.HERE/'AppDelegate.swift').read_text()
  self.assertIn('i + 1 == args.count - 1',new);self.assertEqual(new.count('application.applicationState'),original.count('application.applicationState'))
  self.assertIn('"version": "DUO-BOOT-PROBE-1"',new);self.assertIn('guard observedState == .active, let nonce',new);self.assertNotIn('sleep(',new)
 def test_partial_stages_never_promote_marker_or_cause(self):
  for variant in ('empty','trailing','inactive','write-failed'):
   r,rows,tool=self.fixture(variant,scene=variant=='inactive');x=self.n.replay(self.m,r,rows,tool)
   self.assertFalse(x['postTimeoutProbeAppForegroundObserved']);self.assertFalse(x['bootstatusSucceeded']);self.assertFalse(x['productAppReadiness']);self.assertTrue(x['appLaunchReturnedPID']);self.assertTrue(x['strictCleanup']);self.assertEqual(x['causeOfMissingForegroundMarker'],'not-established')
   self.assertEqual(x['appStageObservation']['causeOfMissingForegroundMarker'],'not-established');self.assertEqual(x['lifecycleConfigObservation']['sceneManifestPresent'],variant=='inactive')
   if variant=='trailing':
    a=x['appStageObservation']['stageFields']['arguments-observed'];self.assertTrue(a['candidateMatchesOwnedNonce']);self.assertFalse(a['parserAcceptedOwnedNonce']);self.assertEqual(a['trailingCount'],1)
 def test_actual_marker_original_positive_and_cleanup_scope(self):
  for clean in (True,False):
   r,rows,tool=self.fixture('complete',cleanup=clean);x=self.n.replay(self.m,r,rows,tool)
   self.assertEqual(x['postTimeoutProbeAppForegroundObserved'],clean);self.assertFalse(x['productAppReadiness']);self.assertFalse(x['capabilityPass']);self.assertFalse(x['bootstatusSucceeded'])
  r,rows,tool=self.fixture(boot='success');x=self.n.replay(self.m,r,rows,tool);self.assertTrue(x['bootstatusSucceeded']);self.assertFalse(x['postTimeoutProbeAppForegroundObserved']);self.assertIsNone(x['appStageObservation']);self.assertFalse(any('appStages' in q for q in rows))
 def test_replay_stage_identity_parser_and_plist_tamper(self):
  r,rows,tool=self.fixture('trailing');a=self.a
  for mode in ('pid','nonce-accept','trailing','raw','stale','wrong-config','missing-stage','phase','clock','fake-marker'):
   rs=copy.deepcopy(rows);rr=copy.deepcopy(r)
   before=next(z['appStages'] for z in rs if z.get('appStages',{}).get('phase')=='before-launch')
   after=next(z['appStages'] for z in rs if z.get('appStages',{}).get('phase')=='after-original-marker-wait')
   args=after['files']['arguments-observed']
   if mode in ('pid','nonce-accept','trailing','phase','clock'):
    x=a.obj(args['raw']['raw'])
    if mode=='pid':x['pid']=43
    elif mode=='nonce-accept':x['fields']['acceptedNonce']=a.nonce(UID)
    elif mode=='trailing':x['fields']['trailingCount']=9
    elif mode=='phase':x['phase']='active-enter'
    else:x['uptime']=1
    args['raw']=a.blob(a.canon(x))
   elif mode=='raw':args['raw']['sha256']='0'*64
   elif mode=='stale':before['files']['arguments-observed']=copy.deepcopy(args)
   elif mode=='wrong-config':next(z['appLifecycleConfig'] for z in rs if 'appLifecycleConfig' in z)['sha256']='0'*64
   elif mode=='missing-stage':rs=[z for z in rs if z.get('appStages',{}).get('phase')!='after-original-marker-wait']
   elif mode=='fake-marker':rr['appForegroundMarkerObserved']=True
   with self.subTest(mode=mode),self.assertRaises((ValueError,RuntimeError,KeyError)):self.n.replay(self.m,rr,rs,tool)
if __name__=='__main__':unittest.main()
