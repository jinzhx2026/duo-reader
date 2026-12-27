"""Offline exact synthetic lifecycle, strict original samples and fail-only replay."""
import ast,base64,copy,io,json,os,shlex,struct,subprocess as sp,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
import control as c,receipt,live_start as live
REPO=Path.cwd().resolve();REF=c.git(REPO,'rev-parse','HEAD').decode().strip()
UID='12345678-9ABC-4DEF-8012-3456789ABCDE';ID='12345678-9ABC-4DEF-8012-3456789ABCD1';MASK='12345678-9ABC-4DEF-8012-3456789ABCD2'
def tick(x):return dict(epoch=float(x),ns=round(x*1e9))
def put(out,n,b):p=out/n;p.write_bytes(b);p.chmod(0o600)
def js(out,n,x):put(out,n,c.canon(x))
def movie(n=200,duplicate=False):
 def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
 def full(k,v):return box(k,b'\0'*4+v)
 visual=bytearray(78);struct.pack_into('>HH',visual,24,1206,2622)
 stsd=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',visual));stsz=full(b'stsz',struct.pack('>II',1,n));stts=full(b'stts',struct.pack('>III',1,n,150));mdhd=full(b'mdhd',struct.pack('>IIII',0,0,600,n*150)+b'\0'*4);hdlr=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12)
 ctts=full(b'ctts',struct.pack('>I',n)+b''.join(struct.pack('>Ii',1,-150 if i==1 else 0) for i in range(n))) if duplicate else b''
 return box(b'mdat',b'x'*n)+box(b'moov',box(b'trak',box(b'mdia',mdhd+hdlr+box(b'minf',box(b'stbl',stsd+stsz+stts+ctts)))))
def envelope(leaf,argv,result):return dict(info=dict(arguments=argv[1:],commandType=leaf,environment={},jsonVersion=6,outcome='success',version='699.4'),result=result)
def jrow(raw):
 b=json.dumps(raw);return dict(raw=b,bytes=len(b.encode()),sha256=c.sha(b.encode()))
MP='/tmp/Devices/'+UID+'/data/Containers/Data/Application/'+MASK+'/Documents/phone-layout-'+ID+'/'+c.STEM
def mark(kind,x):return dict(path=MP+'.'+kind,raw=str(float(x)),epoch=float(x),seen=tick(x+.1))
def acknowledge(m,x):return dict(path=m['path']+'.ack',before=tick(x),after=tick(x+.01))
def chunk(b,x):return dict(stream='stdout',bytesB64=base64.b64encode(b).decode(),epoch=float(x),monotonicNs=tick(x)['ns'])
class Fake:
 def __init__(self,d,s,out,mode):self.d=d;self.s=s;self.out=out;self.mode=mode;self.rows=[]
 def command(self,label,a,timeout):
  d=self.d;s=self.s
  if label=='xcode':raw='\n'.join(d.SDK[:2])
  elif label=='sdk':raw=d.SDK[2]
  elif label=='recorder-help':raw='USAGE: devicectl device capture screenrecording [options]\n--device --display-unique-id --destination MP4 --codec hevc --mask-policy ignored --duration <seconds> --timeout <seconds> --json-output --no-wake-display primary'
  elif label in ('details-help','displays-help'):raw='USAGE: devicectl device info '+label[:-5]+' --device <uuid|ecid|serial_number|udid|name|dns_name> [--verbose] [--json-output <path>]\n  -d, --device <uuid|ecid|serial_number|udid|name|dns_name>  Identifier.\n  -j, --json-output <path>  JSON result path.'
  elif label=='runtimes':raw=json.dumps(dict(runtimes=[dict(identifier=d.RUNTIME,version='27.3',buildversion='24C64',isAvailable=True,supportedDeviceTypes=[dict(identifier=d.TYPE)])]))
  elif label=='types':raw=json.dumps(dict(devicetypes=[dict(identifier=d.TYPE,name='iPhone 17')]))
  elif label=='before-create':raw=json.dumps(dict(devices={d.RUNTIME:[]}))
  elif label=='create':raw=UID
  elif label=='after-boot':raw=json.dumps(dict(devices={d.RUNTIME:[dict(udid=UID,name=d.NAME,state='Booted',isAvailable=True,deviceTypeIdentifier=d.TYPE,dataPath='/tmp/Devices/'+UID+'/data')]}))
  elif label=='model':raw=d.MODEL
  elif label=='runtime-version':raw='27.3'
  elif label.endswith('native-panel'):raw='(1) LCD:\n Screen Type: Integrated\n Screen ID: 1\n Name: LCD\n Device Name: primary\n Chrome ID: com.apple.dt.devicekit.chrome.phone11\n UI Orientation: Portrait\n Preferred UI Scale: 3\n Unique ID: '+ID+'\n Mask ID: '+MASK+'\n Pixel Size: {1206, 2622}\n'
  else:raw=''
  r=dict(label=label,argv=a,timeoutSeconds=timeout,status='returned',code=0,stdout=raw,stderr='',jsonState='not-requested',json=None);self.rows.append(r);return r
 def query(self,label,leaf,uid,timeout):
  d=self.d;s=self.s;a=d.DEV+[leaf,'--device',uid,'--json-output','/tmp/coredevice-phone-'+leaf+'-synthetic'+str(len(self.rows))+'/output.json']
  if leaf=='details':
   hw=dict(cpuType={},deviceType='iPhone',hardwareModel='synthetic',marketingName='iPhone 17',osPlatform='iOS',platform='iOS',productFamily='synthetic',productType=d.MODEL,reality='simulated',supportedCPUTypes=[],udid=UID)
   v=dict(bootState='booted',ddiServicesAvailable=True,hasInternalOSBuild=False,name=d.NAME,osBuildUpdate='24C64',osVersionNumber='27.3',provider=s.v.PROVIDER)
   co={k:'synthetic' for k in s.v.CONNECTION_KEYS-{'isMobileDeviceOnly','potentialHostnames'}};co.update(isMobileDeviceOnly=False,potentialHostnames=[])
   result=dict(_deprecationNotice={},capabilities=[],connectionProperties=co,deviceProperties=v,hardwareProperties=hw,identifier=UID,properties={},propertyDisplayNames=None,visibilityClass='synthetic')
  else:
   p=dict(backlightState='activeOn',bounds=[[0,0],d.PIXELS],chromeIdentifier='com.apple.dt.devicekit.chrome.phone11',currentOrientation='rot0',displayId=1,framebufferMaskIdentifier=MASK,name='LCD',nativeOrientation='rot0',nativeSize=d.PIXELS,physicalSize=[2.621739149093628,5.699999809265137],pointScale=3,primary=True,type={'integrated':{}},uniqueId=ID)
   if self.mode=='wrong-after' and label.startswith('after'):p['uniqueId']=MASK
   result=dict(backlightState='activeOn',displays=[p],orientation=dict(currentDeviceNonFlatOrientation='portrait',currentDeviceOrientation='unknown',currentDeviceOrientationLocked=False))
  x={'before-details':12,'before-displays':13,'before-details-after':14,'after-details':90,'after-displays':91,'after-details-after':92}[label]
  r=dict(label='coredevice-'+label,argv=a,timeoutSeconds=timeout,status='returned',code=0,stdout='',stderr='',jsonState='observed',json=jrow(envelope('devicectl.device.info.'+leaf,a,result)),timing=dict(hostStartEpoch=float(x),hostEndEpoch=x+.1,hostStartMonotonic=float(x),hostEndMonotonic=x+.1));self.rows.append(r);return r
 def prepare(self,uid):
  self.pre=dict(label='prepare-test',argv=c.test_argv('/tmp/build/RecorderTransport_iphonesimulator27.3-arm64.xctestrun',UID,Path('/tmp/citation-proof')),pid=1,spawn=tick(9),marker=mark('start',10),error=None);self.rows.append(self.pre)
 def capture(self,uid,id):
  d=self.d;r=capture_fixture(d);self.rows.append(r)
  if self.mode=='buffered':
   r['chunks']=[chunk(b''.join(base64.b64decode(x['bytesB64']) for x in r['chunks']),83)];r.update(preAckCount=0,preAck=None,startAck=None,endMarker=None,endAck=None,testExit=1,error='ValueError')
  n=120 if self.mode=='short' else 200;dup=self.mode=='duplicate';put(self.out,c.ORIGINAL,movie(n,dup));pts=[i*.25 for i in range(n-(1 if dup else 0))];put(self.out,'pts.txt',(''.join(f'{c.STEM} {i} {x}\n' for i,x in enumerate(pts))+f'DECODED {c.STEM} {len(pts)} maxGap 0.25\n').encode())
  c.need(c.capture_row(d,self.s,r,uid,id),'actual motion control did not complete');return r
 def cleanup(self,uid):return copy.deepcopy(self.s.old.STRICT)
def capture_fixture(d):
 a=c.argv(d,UID,ID,'/tmp/citation-proof/'+c.ORIGINAL,'/tmp/coredevice-motion-synthetic/output.json');dest=Path(a[a.index('--destination')+1]);header=live.START+b'\nDisplay: '+ID.encode()+b'\n'+live.HEADER+b'\n';tail=('Stopping recording...\nScreen recording saved to: '+str(dest)+'\nDuration: 68.0 seconds\nCodec: hevc\n').encode()
 return dict(label='capture',argv=a,status='returned',code=0,spawnPid=2,hostStart=dict(epoch=15.,monotonic=15.),hostEnd=dict(epoch=84.,monotonic=84.),captureSpawn=tick(15),captureExit=tick(84),ownedGroupAbsent=True,readinessEstablished=False,termination='normal-auto-stop',jsonState='observed',json=jrow(envelope('devicectl.device.capture.screenrecording',a,dict(codec='hevc',destination=dest.as_uri(),deviceIdentifier=UID,duration=68.))),chunks=[chunk(header[:10],16),chunk(header[10:],17),chunk(tail,83)],preAckCount=2,preAck=dict(epoch=17.1,monotonicNs=tick(17.1)['ns'],childAlive=True,ownedGroup=True,drained=True),startAck=acknowledge(mark('start',10),17.2),endMarker=mark('end',63),endAck=acknowledge(mark('end',63),84.1),testExit=0,testAbsent=True,error=None)
def produce(root,mode,d,tr,s):
 f=Fake(d,s,root,mode);r=d.plan(s,f,True,root);js(root,'checks.json',r);put(root,'device-ledger.jsonl',b''.join(c.canon(x)+b'\n' for x in f.rows)+c.canon({'phoneCapability':r})+b'\n')
 tool=('\n'.join(d.SDK)+'\n').encode();put(root,'toolchain.txt',tool)
 counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
 js(root,'summary.json',dict(result='Passed',totalTestCount=1,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=UID,deviceName=c.NAME,modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator'))]))
 js(root,'native-tests.json',dict(testNodes=[dict(nodeType='UI test bundle',name='RecorderTransportUITests',children=[dict(nodeType='Test Case',nodeIdentifier=c.CASE.split('/',1)[1]+'()',result='Passed')])]))
 js(root,'build-pins.json',{n:'a'*64 for n in ('app','plugin','runner','plan')})
 bind=json.dumps(dict(source_sha256=tr.DEC_POST,toolchain_sha256=c.sha(tool),binary_sha256='b'*64),sort_keys=True)
 times=(9.5,18.,23.,24.,34.,35.,40.,41.,51.,52.,57.,58.)
 log='\n'.join(['D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_OK '+bind,shlex.join(f.pre['argv']),*[f'TRANSPORT {name} {x} {x+100}' for name,x in zip(tr.MARKS,times)],'D09 PREFLIGHT_DECODER_EXECUTED '+bind]);put(root,'run.log',log.encode())
 put(root,'motion.jsonl',b''.join(c.canon(dict(event=name,epoch=e,uptime=e+100))+b'\n' for name,e in zip(('moving-a-start','moving-a-removed','moving-b-start','moving-b-removed'),(24.,34.,41.,51.))))
 report=c.evaluated(REPO,REF,root);js(root,'report.json',report);return report,r,f
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.d,cls.tr,cls.s=c.source(REPO,REF);cls.r=receipt.configure(REPO,REF)
 def test_exact_actual_derived_source_and_stage(self):
  with tempfile.TemporaryDirectory() as t:
   w=Path(t)/'stage';self.tr.stage(REPO,w);self.assertEqual(set(p.name for p in w.iterdir()),{'Surface.swift','TransportTests.swift','project.yml','ci','citation-proof'})
  self.assertEqual((live.DURATION,live.COMMAND_TIMEOUT,live.HOST_TIMEOUT),(65,85,95))
 def test_full_strict_original_analysis_and_independent_red(self):
  for mode in ('good','short','duplicate','buffered','wrong-after'):
   with self.subTest(mode=mode),tempfile.TemporaryDirectory() as t:
    out=Path(t).resolve();report,r,f=produce(out,mode,self.d,self.tr,self.s);self.assertEqual(report['transport'],'pass' if mode=='good' else 'fail',report)
    if mode in ('good','short','duplicate'):
     self.assertEqual(report['checks']['strictSpan'],mode!='short');self.assertEqual(report['checks']['strictSamples'],mode!='duplicate')
    self.assertFalse(report['framebufferReadiness']);self.assertEqual(report['productAcceptance'],'not-evaluated')
    self.r.failure(out,'lifecycle-incomplete',ValueError('synthetic'));ss=io.BytesIO();m=self.r.pack(out,ss,'1',REF,reason='lifecycle-incomplete');self.assertEqual(m['result'],'fail');self.assertIn(c.ORIGINAL,m['files']);ss.seek(0);self.assertEqual(self.r.replay(REPO,ss,'1',REF),report)
 def test_capture_tamper_rejected(self):
  for change in ('id','fake-ready','pre-ack','wrong-result','early-end-ack','wrong-dest'):
   r=capture_fixture(self.d)
   if change=='id':r['argv'][r['argv'].index('--display-unique-id')+1]=MASK
   if change=='fake-ready':r['readinessEstablished']=True
   if change=='pre-ack':r['preAckCount']=3
   if change=='wrong-result':
    j=json.loads(r['json']['raw']);j['result']['deviceIdentifier']=MASK;r['json']=jrow(j)
   if change=='early-end-ack':r['endAck']=acknowledge(r['endMarker'],64)
   if change=='wrong-dest':
    j=json.loads(r['json']['raw']);j['result']['destination']='/tmp/wrong.mp4';r['json']=jrow(j)
   with self.subTest(change=change),self.assertRaises(ValueError):c.capture_row(self.d,self.s,r,UID,ID)
 def test_real_local_pipe_adapter_live_and_buffered_no_ack(self):
  # No native commands. Actual direct child pipes and exact exclusive ACK
  # exercised using a tiny local synthetic producer and synthetic tester.
  real=sp.Popen
  for mode in ('live','buffered'):
   with self.subTest(mode=mode),tempfile.TemporaryDirectory() as t:
    work=Path(t).resolve();out=work/'citation-proof';out.mkdir(mode=0o700);root=work/'Devices'/UID/'data/Containers/Data/Application'/MASK/'Documents'/('phone-layout-'+ID);root.mkdir(parents=True)
    start=root/(c.STEM+'.start');end=root/(c.STEM+'.end');start.write_text(str(time.time()))
    test=real([sys.executable,'-c','import pathlib,sys,time; p=pathlib.Path(sys.argv[1]); end=time.monotonic()+8; exec("while not p.exists() and time.monotonic()<end: time.sleep(.01)");sys.exit(0 if p.exists() else 1)',str(end)+'.ack'],start_new_session=True)
    rows=[];driver=c.Driver(self.d,self.tr,self.s,work,out,None,rows.append);driver.repo=REPO;driver.test=test;driver.pre={'marker':c.marker(start)}
    child_code=r"""import pathlib,sys,time,json
mode,uid,display,dest,result,start,end,*issued=sys.argv[1:]
p=pathlib.Path(dest)
header='Recording started.\nDisplay: '+display+'\nRecording for 65.0 seconds. Press Ctrl+C to stop early and save the video.\n'
tail='Stopping recording...\nScreen recording saved to: '+dest+'\nDuration: 68.0 seconds\nCodec: hevc\n'
if mode=='buffered': print(header+tail,end='',flush=True);sys.exit(0)
print(header,end='',flush=True)
deadline=time.monotonic()+4
while not pathlib.Path(start+'.ack').exists() and time.monotonic()<deadline:time.sleep(.01)
if not pathlib.Path(start+'.ack').exists():sys.exit(2)
pathlib.Path(end).write_text(str(time.time()))
time.sleep(.25)
p.write_bytes(b'local synthetic bytes')
pathlib.Path(result).write_text(json.dumps(dict(info=dict(arguments=issued,commandType='devicectl.device.capture.screenrecording',environment={},jsonVersion=6,outcome='success',version='699.4'),result=dict(codec='hevc',destination=p.as_uri(),deviceIdentifier=uid,duration=68.))))
print(tail,end='',flush=True)
"""
    def popen(a,**kw):
     self.assertEqual(a[:5],self.d.CAPTURE);dest=a[a.index('--destination')+1];result=a[a.index('--json-output')+1]
     return real([sys.executable,'-c',child_code,mode,UID,ID,dest,result,str(start),str(end),*a[1:]],**kw)
    try:
     with patch.object(c.sp,'Popen',side_effect=popen),patch.object(c.sp,'check_output',return_value=b'{}'),patch.object(self.tr,'collect_motion',return_value=None):
      if mode=='live':
       row=driver.capture(UID,ID);self.assertIsNotNone(row['preAck']);self.assertTrue(row['ownedGroupAbsent']);self.assertTrue((Path(str(start)+'.ack')).exists());self.assertTrue((Path(str(end)+'.ack')).exists())
      else:
       with self.assertRaises(ValueError):driver.capture(UID,ID)
       self.assertFalse((Path(str(start)+'.ack')).exists());self.assertIsNone(rows[-1]['preAck']);self.assertTrue(rows[-1]['ownedGroupAbsent'])
    finally:c.reap(test)
 def test_early_native_host_failure_receipt(self):
  with tempfile.TemporaryDirectory() as t:
   with patch.object(c.sys,'platform','linux'):out,report=c.run_native(REPO,REF,Path(t)/'isolated',Path('/uninvoked'))
   self.assertEqual(report['transport'],'fail');self.assertFalse((out/c.ORIGINAL).exists());self.r.failure(out,'lifecycle-incomplete',ValueError('synthetic'));ss=io.BytesIO();self.r.pack(out,ss,'1',REF,reason='lifecycle-incomplete');ss.seek(0);self.assertEqual(self.r.replay(REPO,ss,'1',REF),report)
 def test_real_synthetic_age(self):
  age=os.environ.get('PHONE_CAP_TEST_AGE');keygen=os.environ.get('PHONE_CAP_TEST_AGE_KEYGEN')
  if not age or not keygen:self.skipTest('local ephemeral age unavailable')
  with tempfile.TemporaryDirectory() as t,tempfile.TemporaryDirectory() as k:
   out=Path(t).resolve();report,_,_=produce(out,'short',self.d,self.tr,self.s);self.r.failure(out,'lifecycle-incomplete',ValueError('synthetic'));key=Path(k)/'synthetic.key';cipher=Path(k)/'red.age';sp.run([keygen,'-o',str(key)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);recipient=sp.check_output([keygen,'-y',str(key)],text=True).strip();old=self.r.RECIPIENT;self.r.RECIPIENT=recipient
   try:
    self.assertEqual(self.r.seal(REPO,out,cipher,'1',REF,age=Path(age),native_failed=True),'fail')
    with tempfile.TemporaryFile() as clear:sp.run([age,'-d','-i',str(key),str(cipher)],stdout=clear,stderr=sp.DEVNULL,check=True);clear.seek(0);self.assertEqual(self.r.replay(REPO,clear,'1',REF),report)
   finally:self.r.RECIPIENT=old
if __name__=='__main__':unittest.main()
