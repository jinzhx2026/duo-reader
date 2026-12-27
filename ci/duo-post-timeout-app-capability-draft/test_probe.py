"""Synthetic exact historical V4 prefix and independent new app lifecycle replay."""
import copy,sys,types,unittest
from pathlib import Path
import diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()
FIX='ci/duo-coredevice-display-active-field-v4-draft/test_active.py';FIX_SHA='ba53a51c90c622e26878407791df0febc353dbd949c834d4084e810244557ed1'
UID='12345678-9ABC-4DEF-8012-3456789ABCDE'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  old,_,app=d.previous(REPO,REF);cls.n=d.load(REPO,REF);cls.m=cls.n.modules(REPO,REF);cls.app=app
  p=REPO/FIX;raw=p.read_bytes();d.need(d.sha(raw)==FIX_SHA and raw==d.git(REPO,'show',d.FREEZE+':'+FIX),'exact prior synthetic test')
  text=d.once(raw.decode(),'import diagnostic as d\n','');text=d.once(text,"REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
  m=types.ModuleType('exact_v4_synthetic');m.__file__=str(p);m.__dict__.update(d=old,REPO=REPO,REF=REF);exec(compile(text,str(p),'exec'),m.__dict__);m.Tests.setUpClass();cls.f=m.Tests()
  cls.g=m.Tests.g
 def command(self,label,argv,t,stdout='',status='returned',code=0):
  return dict(label=label,argv=argv,timeoutSeconds=t,status=status,code=code,stdout=stdout,stderr='',jsonState='not-requested',json=None)
 def fixture(self,boot='timeout',cleanup=True,append=True):
  n=self.n;a=self.app
  old,rows,*_=self.f.synthetic('active',boot=boot,cleanup=cleanup)
  result=[]
  for x in rows:
   if x['label']=='displays-help':continue
   if x['label'] in ('coredevice-displays','coredevice-details-after'):break
   if boot!='timeout' and x['label']=='after-boot':break
   x=copy.deepcopy(x)
   x['argv']=[s.replace(d.OLD_NAME,d.NAME) for s in x['argv']]
   x['stdout']=x['stdout'].replace(d.OLD_NAME,d.NAME)
   if x.get('json') is not None:
    raw=x['json']['raw'].replace(d.OLD_NAME,d.NAME).encode()
    x['json']=dict(raw=raw.decode(),bytes=len(raw),sha256=d.sha(raw))
   result.append(x)
  if boot=='timeout' and append:
   work='/tmp/post-timeout-app-work';built=a.built_app(work)
   root=f'/Users/runner/Library/Developer/CoreSimulator/Devices/{UID}/data/Containers'
   installed=Path(root+'/Bundle/Application/12345678-9ABC-4DEF-8012-3456789ABCD1/'+a.APP)
   data=Path(root+'/Data/Application/12345678-9ABC-4DEF-8012-3456789ABCD2')
   info=lambda p:dict(path=str(p),infoSHA256='a'*64,binarySHA256='b'*64,binaryBytes=1024,bundle=a.BUNDLE,executable=a.NAME)
   mark=lambda wait,status,value:{'appMarker':dict(wait=wait,evidence=dict(markerPath=str(data/'Library/Caches'/a.MARKER),status=status,marker=value))}
   result.extend([self.command('fresh-apps',a.SIM+['listapps',UID],45,'{}'),
    {'appWork':dict(path=work,sourceSHA={k:d.sha((d.HERE/k).read_bytes()) for k in ('AppDelegate.swift','project.yml')})},
    self.command('probe-generate',['xcodegen','generate','--spec',work+'/project.yml'],30),
    self.command('probe-build',a.build_args(work),180),
    {'appArtifact':dict(label='built',metadata=info(built))},
    self.command('probe-install',a.SIM+['install',UID,str(built)],60),
    self.command('probe-installed-container',a.SIM+['get_app_container',UID,a.BUNDLE,'app'],30,str(installed)+'\n'),
    {'appArtifact':dict(label='installed',metadata=info(installed))},
    self.command('probe-data-container',a.SIM+['get_app_container',UID,a.BUNDLE,'data'],30,str(data)+'\n'),
    mark(False,'absent',None),
    self.command('probe-launch',a.SIM+['launch',UID,a.BUNDLE,'--duo-boot-probe-nonce',a.nonce(UID)],45,a.BUNDLE+': 42\n'),
    mark(True,'observed',a.blob(a.canon(dict(version='DUO-BOOT-PROBE-1',bundle=a.BUNDLE,nonce=a.nonce(UID),pid=42,state='active'))))])
  # Reconstruct report solely from synthetic raw row replay.
  seed=dict(udid=UID,deviceCreated=True,cleanupReport=old['cleanupReport']);driver=n.Replay(result,seed)
  report=n.plan(self.m,driver,True);self.assertEqual(driver.i,len(result),'entire actual-like synthetic ledger')
  return report,result,('\n'.join(n.SDK)+'\n').encode()
 def test_preserved_exact_boot_and_identity_gates(self):
  _,old,_=d.previous(REPO,REF);new=d.derive(old)
  for token in ("driver.command('bootstatus',SIM+['bootstatus',uid,'-b'],180)","m.after.afterboot(m.clean,inventory_run,lambda _:None,report)","boot_identity(m,raw,uid)","details_evidence(row,uid,NAME)","report['cleanupConfirmed']=canon(clean)==canon(STRICT)"):
   self.assertEqual(old.count(token),new.count(token),token)
  self.assertNotIn("driver.query('displays'",new);self.assertIn("app.lifecycle(driver,cmd,report,uid)",new)
  for boot in ('success','nonzero','unknown'):
   r,rows,tool=self.fixture(boot);x=self.n.replay(self.m,r,rows,tool)
   self.assertFalse(x['postTimeoutProbeAppForegroundObserved']);self.assertFalse(any('appWork' in q for q in rows));self.assertEqual(x['bootstatusSucceeded'],boot=='success')
 def test_actual_like_timeout_app_foreground_and_strict_cleanup(self):
  for cleaned in (True,False):
   r,rows,tool=self.fixture(cleanup=cleaned);x=self.n.replay(self.m,r,rows,tool)
   self.assertEqual(x['postTimeoutProbeAppForegroundObserved'],cleaned)
   self.assertFalse(x['bootstatusSucceeded']);self.assertFalse(x['productAppReadiness']);self.assertFalse(x['productEvidence']);self.assertFalse(x['nativeHingeVerified']);self.assertFalse(x['mappingObserved'])
   self.assertTrue(x['appForegroundMarkerObserved']);self.assertEqual(x['strictCleanup'],cleaned)
 def test_lifecycle_replay_rejects_nonce_pid_install_identity_and_missing_marker(self):
  r,rows,tool=self.fixture();a=self.app
  for bad in ('nonce','pid','wrong-bundle','stale','artifact','data-container','install-rc','launch-rc','identity','bootstatus','missing-marker','bad-source'):
   rs=copy.deepcopy(rows);rr=copy.deepcopy(r)
   if bad in ('nonce','pid','wrong-bundle'):
    e=rs[-1]['appMarker']['evidence'];v=a.obj(e['marker']['raw']);v[{'nonce':'nonce','pid':'pid','wrong-bundle':'bundle'}[bad]]='wrong' if bad!='pid' else 43;e['marker']=a.blob(a.canon(v))
   elif bad=='stale':rs[-3]['appMarker']['evidence']=copy.deepcopy(rs[-1]['appMarker']['evidence'])
   elif bad=='artifact':next(z for z in rs if z.get('appArtifact',{}).get('label')=='installed')['appArtifact']['metadata']['binarySHA256']='c'*64
   elif bad=='data-container':next(z for z in rs if z.get('label')=='probe-data-container')['stdout']=next(z for z in rs if z.get('label')=='probe-data-container')['stdout'].replace(UID,'12345678-9ABC-4DEF-8012-3456789ABCD0')
   elif bad in ('install-rc','launch-rc'):next(z for z in rs if z.get('label')=='probe-'+bad.split('-')[0])['code']=1
   elif bad=='identity':
    q=next(z for z in rs if z.get('label')=='coredevice-details');j=a.obj(q['json']['raw']);j['result']['identifier']='12345678-9ABC-4DEF-8012-3456789ABCD0';q['json']=a.blob(a.canon(j))
   elif bad=='bootstatus':next(z for z in rs if z.get('label')=='bootstatus').update(status='returned',code=0)
   elif bad=='missing-marker':rs.pop()
   elif bad=='bad-source':next(z for z in rs if 'appWork' in z)['appWork']['sourceSHA']['AppDelegate.swift']='0'*64
   with self.subTest(bad=bad),self.assertRaises((ValueError,RuntimeError,KeyError)):self.n.replay(self.m,rr,rs,tool)
 def test_owned_path_and_launch_scope(self):
  a=self.app
  for p in ('/tmp/target','/Users/runner/Library/Developer/CoreSimulator/Devices/'+UID+'/data/Containers/Data/Application/bad','/Users/runner/Library/Developer/CoreSimulator/Devices/'+UID+'/data/Containers/Bundle/Application/12345678-9ABC-4DEF-8012-3456789ABCD1/'+a.APP):
   with self.assertRaises(ValueError):a.owned_container(p,UID,'data')
  self.assertNotIn('Metal',str(a.build_args('/tmp/post-timeout-app-work')))
if __name__=='__main__':unittest.main()
