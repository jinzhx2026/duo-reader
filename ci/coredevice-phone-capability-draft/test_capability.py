"""Synthetic exact source, identity/primary rejection, private failure-media replay. No native."""
import copy,io,json,os,struct,subprocess as sp,tempfile,unittest
from pathlib import Path
import diagnostic as d,receipt
REPO=Path.cwd().resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()
UID='12345678-9ABC-4DEF-8012-3456789ABCDE';DISPLAY='12345678-9ABC-4DEF-8012-3456789ABCD1'
def movie():
 def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
 def full(k,v):return box(k,b'\0'*4+v)
 v=bytearray(78);struct.pack_into('>HH',v,24,1206,2622)
 stsd=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',v));stsz=full(b'stsz',struct.pack('>II',1,2));stts=full(b'stts',struct.pack('>III',1,2,150));mdhd=full(b'mdhd',struct.pack('>IIII',0,0,600,300)+b'\0'*4);hdlr=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12)
 return box(b'mdat',b'xx')+box(b'moov',box(b'trak',box(b'mdia',mdhd+hdlr+box(b'minf',box(b'stbl',stsd+stsz+stts)))))
def put(root,n,b):
 p=root/n;p.write_bytes(b);p.chmod(0o600)
def help_info(leaf):return 'USAGE: devicectl device info '+leaf+' --device <uuid|ecid|serial_number|udid|name|dns_name> [--verbose] [--json-output <path>]\n  -d, --device <uuid|ecid|serial_number|udid|name|dns_name>  Identifier.\n  -j, --json-output <path>  JSON result path.'
def envelope(leaf,argv,result):return dict(info=dict(arguments=argv[1:],commandType='devicectl.device.info.'+leaf,environment={},jsonVersion=6,outcome='success',version='699.4'),result=result)
class Fake:
 def __init__(self,s,out,mode='good'):
  self.s=s;self.out=out;self.mode=mode;self.rows=[]
 def command(self,label,argv,timeout):
  if label=='xcode':raw='\n'.join(d.SDK[:2])
  elif label=='sdk':raw=d.SDK[2]
  elif label=='recorder-help':raw='USAGE: devicectl device capture screenrecording [options]\n--device --display-unique-id --destination MP4 --codec hevc --mask-policy ignored --duration <seconds> --timeout <seconds> --json-output --no-wake-display primary'
  elif label in ('details-help','displays-help'):raw=help_info(label[:-5])
  elif label=='runtimes':raw=json.dumps(dict(runtimes=[dict(identifier=d.RUNTIME,version='27.3',buildversion='24C64',isAvailable=True)]))
  elif label=='types':raw=json.dumps(dict(devicetypes=[dict(identifier=d.TYPE,name='iPhone 17')]))
  elif label=='before-create':raw=json.dumps(dict(devices={d.RUNTIME:[]}))
  elif label=='create':raw=UID
  elif label=='after-boot':raw=json.dumps(dict(devices={d.RUNTIME:[dict(udid=UID,name=d.NAME,state='Booted',isAvailable=True,deviceTypeIdentifier=d.TYPE)]}))
  elif label=='model':raw=d.MODEL
  elif label=='runtime-version':raw='27.3'
  elif label.endswith('native-panel'):raw='(1) LCD:\n Screen Type: Integrated\n Screen ID: 1\n Pixel Size: {1206, 2622}\n'
  else:raw=''
  r=dict(label=label,argv=argv,timeoutSeconds=timeout,status='returned',code=0,stdout=raw,stderr='',jsonState='not-requested',json=None);self.rows.append(r);return r
 def query(self,label,leaf,uid,timeout):
  argv=d.DEV+[leaf,'--device',uid,'--json-output','/tmp/coredevice-phone-'+leaf+'-synthetic'+str(len(self.rows))+'/output.json']
  if leaf=='details':
   hw=dict(cpuType={},deviceType='iPhone',hardwareModel='synthetic',marketingName='iPhone 17',osPlatform='iOS',platform='iOS',productFamily='synthetic',productType=d.MODEL,reality='simulated',supportedCPUTypes=[],udid=UID)
   v=dict(bootState='booted',ddiServicesAvailable=True,hasInternalOSBuild=False,name=d.NAME,osBuildUpdate='24C64',osVersionNumber='27.3',provider=self.s.v.PROVIDER)
   c={k:'synthetic' for k in self.s.v.CONNECTION_KEYS-{'isMobileDeviceOnly','potentialHostnames'}};c.update(isMobileDeviceOnly=False,potentialHostnames=[])
   result=dict(_deprecationNotice={},capabilities=[],connectionProperties=c,deviceProperties=v,hardwareProperties=hw,identifier=UID,properties={},propertyDisplayNames=None,visibilityClass='synthetic')
   if self.mode=='wrong-id':result['hardwareProperties']['udid']=DISPLAY
  else:
   disp=dict(backlightState='activeOn',bounds=[[0,0],d.PIXELS],chromeIdentifier='synthetic',currentOrientation='rot0',displayId=1,framebufferMaskIdentifier=UID,name='LCD',nativeOrientation='rot0',nativeSize=d.PIXELS,physicalSize=[1206/400,2622/400],pointScale=3,primary=True,type={'integrated':{}},uniqueId=DISPLAY)
   if self.mode=='secondary':disp['primary']=False
   if self.mode=='unknown-schema':disp['unknown']=True
   if self.mode=='changed-after' and label.startswith('after'):disp['uniqueId']=UID
   result=dict(backlightState='activeOn',displays=[disp],orientation=dict(currentDeviceNonFlatOrientation='portrait',currentDeviceOrientation='portrait',currentDeviceOrientationLocked=False))
  raw=json.dumps(envelope(leaf,argv,result));r=dict(label='coredevice-'+label,argv=argv,timeoutSeconds=timeout,status='returned',code=0,stdout='',stderr='',jsonState='observed',json=dict(raw=raw,bytes=len(raw.encode()),sha256=d.sha(raw.encode())),timing=dict(hostStartEpoch=100.+len(self.rows)*10,hostEndEpoch=101.+len(self.rows)*10,hostStartMonotonic=10.+len(self.rows)*10,hostEndMonotonic=11.+len(self.rows)*10))
  self.rows.append(r);return r
 def capture(self,uid,primary):
  self.assert_uid=(uid,primary);argv=d.capture_argv(uid,primary,'/tmp/owned/citation-proof/'+d.ORIGINAL,'/tmp/coredevice-phone-capture-synthetic/output.json')
  put(self.out,d.ORIGINAL,movie());r=dict(label='capture',argv=argv,status='returned',code=0,stdout='synthetic status not readiness',stderr='',spawnPid=1,hostStart=dict(epoch=100.+len(self.rows)*10,monotonic=10.+len(self.rows)*10),hostEnd=dict(epoch=116.+len(self.rows)*10,monotonic=26.+len(self.rows)*10),ownedGroupAbsent=True,readinessEstablished=False,termination='normal-auto-stop',jsonState='absent',json=None)
  if self.mode=='capture-failed':r['code']=1
  d.capture_row(r,uid,primary);self.rows.append(r);return r
 def cleanup(self,uid):return copy.deepcopy(self.s.old.STRICT) if self.mode!='cleanup-failed' else dict(self.s.old.STRICT,cleanupConfirmed=False)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.s=d.source(REPO,REF);cls.r=receipt.configure(REPO,REF)
 def produce(self,tmp,mode):
  out=Path(tmp).resolve()/'citation-proof';out.mkdir(mode=0o700);f=Fake(self.s,out,mode);r=d.plan(self.s,f,True,out);put(out,'checks.json',d.canon(r));put(out,'run.log',b''.join(d.canon(x)+b'\n' for x in f.rows)+d.canon({'phoneCapability':r})+b'\n');put(out,'toolchain.txt',('\n'.join(d.SDK)+'\n').encode());self.r.failure(out,'lifecycle-incomplete',ValueError('synthetic'));return out,r,f
 def test_schema_negatives_and_no_capture(self):
  for mode in ('wrong-id','secondary','unknown-schema'):
   with self.subTest(mode=mode),tempfile.TemporaryDirectory() as t:
    out,r,f=self.produce(t,mode);self.assertFalse(r['recordingAttempted']);self.assertTrue(r['cleanupConfirmed']);self.assertFalse((out/d.ORIGINAL).exists());self.assertFalse(any(x['label']=='capture' for x in f.rows));stream=io.BytesIO();m=self.r.pack(out,stream,'1',REF,reason='lifecycle-incomplete');self.assertEqual(m['result'],'fail');stream.seek(0);self.assertFalse(self.r.replay(REPO,stream,'1',REF)['capabilityPass'])
 def test_actual_shape_synthetic_capture_and_red_retention(self):
  for mode in ('good','capture-failed','changed-after','cleanup-failed'):
   with self.subTest(mode=mode),tempfile.TemporaryDirectory() as t:
    out,r,f=self.produce(t,mode);self.assertTrue(r['recordingAttempted']);self.assertFalse(r['readinessEstablished']);self.assertFalse(r['capabilityPass']);self.assertEqual(f.assert_uid,(UID,DISPLAY));self.assertEqual(r['original']['raw']['sha256'],d.sha(movie()));self.assertEqual(r['original']['table']['count'],2)
    stream=io.BytesIO();m=self.r.pack(out,stream,'1',REF,reason='lifecycle-incomplete');self.assertEqual(m['files'][d.ORIGINAL],r['original']['raw']);stream.seek(0);x=self.r.replay(REPO,stream,'1',REF);self.assertFalse(x['capabilityPass']);self.assertEqual(x['original']['raw'],r['original']['raw'])
 def test_real_synthetic_age_worker_fail_only(self):
  age=os.environ.get('PHONE_CAP_TEST_AGE');keygen=os.environ.get('PHONE_CAP_TEST_AGE_KEYGEN')
  if not age or not keygen:self.skipTest('local synthetic age unavailable')
  with tempfile.TemporaryDirectory() as t,tempfile.TemporaryDirectory() as k:
   out,r,f=self.produce(t,'good');folder=Path(k).resolve();key=folder/'synthetic.key';cipher=folder/'red.age'
   sp.run([keygen,'-o',str(key)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);recipient=sp.check_output([keygen,'-y',str(key)],text=True).strip();old=self.r.RECIPIENT;mask=os.umask(0o077);self.r.RECIPIENT=recipient
   try:
    self.assertEqual(self.r.seal(REPO,out,cipher,'1',REF,age=Path(age),native_failed=True),'fail')
    with tempfile.TemporaryFile() as clear:
     sp.run([age,'-d','-i',str(key),str(cipher)],stdout=clear,stderr=sp.DEVNULL,check=True);clear.seek(0);self.assertFalse(self.r.replay(REPO,clear,'1',REF)['capabilityPass'])
   finally:self.r.RECIPIENT=old;os.umask(mask)
 def test_wrong_command_and_ready_fabrication(self):
  with tempfile.TemporaryDirectory() as t:
   out,r,f=self.produce(t,'good');row=next(x for x in f.rows if x['label']=='capture');bad=copy.deepcopy(row);bad['readinessEstablished']=True
   with self.assertRaises(ValueError):d.capture_row(bad,UID,DISPLAY)
   bad=copy.deepcopy(row);bad['argv'][bad['argv'].index('--display-unique-id')+1]=UID
   with self.assertRaises(ValueError):d.capture_row(bad,UID,DISPLAY)
   with self.assertRaises(ValueError):self.r.pack(out,io.BytesIO(),'1',REF,report=r)
if __name__=='__main__':unittest.main()
