"""Offline exact isolated source, transport strict gate and encrypted red synthetic tests."""
import io,json,os,struct,tempfile,time,unittest,uuid,subprocess as sp
from pathlib import Path
from unittest.mock import patch
import control as c,receipt
REPO=Path.cwd().resolve();COMMIT=sp.check_output(['git','rev-parse','HEAD'],text=True).strip();R=receipt.configure(REPO,COMMIT)
def put(root,n,b):
    p=root/n;p.write_bytes(b);p.chmod(0o600)
def movie(n=169,duplicate=False):
    def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
    def full(k,v):return box(k,b'\0'*4+v)
    visual=bytearray(78);struct.pack_into('>HH',visual,24,1206,2622);stsd=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',visual));stsz=full(b'stsz',struct.pack('>II',1,n));stts=full(b'stts',struct.pack('>III',1,n,150));mdhd=full(b'mdhd',struct.pack('>IIII',0,0,600,n*150)+b'\0'*4);hdlr=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12);ctts=full(b'ctts',struct.pack('>I',n)+b''.join(struct.pack('>Ii',1,-150 if i==1 else 0) for i in range(n))) if duplicate else b''
    return box(b'mdat',b'x'*n)+box(b'moov',box(b'trak',box(b'mdia',mdhd+hdlr+box(b'minf',box(b'stbl',stsd+stsz+stts+ctts)))))
def fixture(root,short=False,duplicate=False):
    u=str(uuid.uuid4()).upper();js=lambda n,x:put(root,n,c.canonical(x));phone=dict(udid=u,case=c.CASE,model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',runtime='com.apple.CoreSimulator.SimRuntime.iOS-27-3',ios='27.3',state='Booted',pixels=[1206,2622],display='1');js('phone.json',phone);tool=b'Xcode 27.3\nBuild version 27C47\n27.3\n';put(root,'toolchain.txt',tool);put(root,'displays.txt',b'(1) LCD:\n Screen Type: Integrated\n Screen ID: 1\n Pixel Size: {1206, 2622}\n');counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0);js('summary.json',dict(result='Passed',totalTestCount=1,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=u,deviceName='PhoneLayout',modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator'))]));js('native-tests.json',dict(testNodes=[dict(nodeType='UI test bundle',name='RecorderTransportUITests',children=[dict(nodeType='Test Case',nodeIdentifier=c.CASE.split('/',1)[1]+'()',result='Passed')])]))
    js('boot.json',dict(uid=u,stage='boot-freshness',bootSteps=[dict(step=n,status='ok',code=0) for n in ('command','status','list','model','runtime','freshness')]));js('cleanup.json',dict(uid=u,cleanupConfirmed=True,cleanupBegins=58.));js('build-pins.json',{n:'a'*64 for n in ('app','plugin','runner','plan')})
    n=120 if short else 169;b=movie(n,duplicate);put(root,c.STEM+'.mp4',b);events=[dict(clip=c.STEM,phase=p,epoch=x,**k) for p,x,k in zip(('request','ready','released','result','stop','original'),(11.,12.,13.,55.,56.5,57.),(dict(runner=10.5,codec='hevc',display='1'),{},{},dict(runner=54.5),dict(alive=True,exit=0,size=len(b)),dict(sha256=c.sha(b))))];put(root,'clips.jsonl',b''.join(c.canonical(x)+b'\n' for x in events));put(root,c.STEM+'.log',b'Recording started');a=[]
    for p,x in zip(c.PHASES,(11.1,12.1,12.9,13.1,55.1,55.9,56.,56.2)):
        row=dict(phase=p,epoch=x,monotonic_ns=round(x*1e9),uid=u,display='1');
        if p=='exit':row['code']=0
        a.append(c.canonical(row)+b'\n')
    put(root,c.AUDIT,b''.join(a));npts=n-1 if duplicate else n;pts=[i*.25 for i in range(npts)];put(root,'pts.txt',(''.join(f'{c.STEM} {i} {x}\n' for i,x in enumerate(pts))+f'DECODED {c.STEM} {npts} maxGap 0.25\n').encode());bind=json.dumps(dict(source_sha256=c.DEC_POST,toolchain_sha256=c.sha(tool),binary_sha256='b'*64),sort_keys=True)
    log='\n'.join(['D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_OK '+bind,f'xcodebuild test-without-building -only-testing:{c.CASE} -destination "platform=iOS Simulator,id={u}" -parallel-testing-enabled NO -xctestrun RecorderTransport_iphonesimulator27.3-arm64.xctestrun -resultBundlePath Phone.xcresult',*[f'TRANSPORT {name} {x} {x+100}' for name,x in zip(c.MARKS,(10.,14.,19.,20.,30.,31.,36.,37.,47.,48.,53.,54.))],'D09 PREFLIGHT_DECODER_EXECUTED '+bind]);put(root,'run.log',log.encode());put(root,'motion.jsonl',b''.join(c.canonical(dict(event=name,epoch=e,uptime=e+100))+b'\n' for name,e in zip(('moving-a-start','moving-a-removed','moving-b-start','moving-b-removed'),(20.,30.,37.,47.))));result=c.analyze(REPO,root);js('diagnostic.json',result);return result
class Tests(unittest.TestCase):
    def test_exact_isolated_source_stage(self):
        f,rec,dec=c.source(REPO);self.assertEqual(set(f),{'Surface.swift','TransportTests.swift','project.yml'});self.assertEqual(c.sha(rec),c.REC_POST);self.assertEqual(c.sha(dec),c.DEC_POST);self.assertEqual(c.sha(c.clip_source(REPO)),c.CLIP_POST);self.assertNotIn(b'screenshot(',c.clip_source(REPO));self.assertEqual(c.clip_source(REPO).count(b'time.sleep(.8)'),2);self.assertIn(b'completionCriteria: .removed',f['Surface.swift']);self.assertNotIn(b'FilesRootTests',f['TransportTests.swift'])
        with tempfile.TemporaryDirectory() as d:
            w=Path(d)/'isolated';c.stage(REPO,w);self.assertEqual({p.name for p in w.iterdir()},{'Surface.swift','TransportTests.swift','project.yml','ci','citation-proof'});self.assertFalse((w/'DuoReader').exists())
    def test_static_motion_strict_pass_and_independent_red(self):
        for short,duplicate in ((False,False),(True,False),(False,True),(True,True)):
            with self.subTest(short=short,duplicate=duplicate),tempfile.TemporaryDirectory() as d:
                root=Path(d).resolve();r=fixture(root,short,duplicate);self.assertEqual(r['productAcceptance'],'not-evaluated');self.assertEqual(r['checks']['strictSpan'],not short);self.assertEqual(r['checks']['strictSamples'],not duplicate);self.assertEqual(r['transport'],'fail' if short or duplicate else 'pass')
                if r['transport']=='pass':s=io.BytesIO();R.pack(root,s,'1',COMMIT,report=R.evaluate(REPO,root,COMMIT));s.seek(0);self.assertEqual(R.replay(REPO,s,'1',COMMIT)['productAcceptance'],'not-evaluated')
                else:R.failure(root,'lifecycle-incomplete',ValueError('synthetic'));s=io.BytesIO();m=R.pack(root,s,'1',COMMIT,reason='lifecycle-incomplete');self.assertIn(c.STEM+'.mp4',m['files']);s.seek(0);self.assertEqual(R.replay(REPO,s,'1',COMMIT)['transport'],'fail')
    def test_invalid_motion_clock_and_wrong_device(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();fixture(root);raw=(root/'run.log').read_bytes();put(root,'run.log',raw.replace(b'motion-a-complete 30.0 130.0',b'motion-a-complete 22.0 122.0'))
            with self.assertRaises(ValueError):c.analyze(REPO,root)
            put(root,'run.log',raw);phone=json.loads((root/'phone.json').read_bytes());phone['pixels']=[1,2];put(root,'phone.json',c.canonical(phone))
            with self.assertRaises(RuntimeError):c.analyze(REPO,root)
    def test_native_lifecycle_exception_still_retains_private_red(self):
        # No native invocation: force actual production lifecycle handler's first subprocess to fail.
        with tempfile.TemporaryDirectory() as d:
            work=Path(d).resolve()/'isolated'
            with patch.object(c.sp,'check_output',side_effect=RuntimeError('synthetic first lifecycle command')), patch.object(c,'stage',wraps=lambda repo,w: self._isolated_failure_stage(w)):
                out,result=c.run_native(REPO,work,Path('/uninvoked-generator'))
            self.assertEqual(result['transport'],'fail');self.assertEqual(result['productAcceptance'],'not-evaluated');self.assertIn('lifecycle:RuntimeError',result['errors']);self.assertTrue((out/'diagnostic.json').exists())
            R.failure(out,'lifecycle-incomplete',ValueError('synthetic'));stream=io.BytesIO();m=R.pack(out,stream,'1',COMMIT,reason='lifecycle-incomplete');self.assertIn(receipt.RET,m['files']);self.assertNotIn(c.STEM+'.mp4',m['files']);stream.seek(0);self.assertEqual(R.replay(REPO,stream,'1',COMMIT)['transport'],'fail')
        with tempfile.TemporaryDirectory() as d:
            work=Path(d).resolve()/'isolated'
            with patch.object(c.sp,'check_output',side_effect=RuntimeError('synthetic lifecycle command')), patch.object(c,'stage',wraps=lambda repo,w: self._isolated_failure_stage(w,original=True)):
                out,result=c.run_native(REPO,work,Path('/uninvoked-generator'))
            self.assertEqual(result['transport'],'fail');original=(out/(c.STEM+'.mp4')).read_bytes();R.failure(out,'lifecycle-incomplete',ValueError('synthetic'));stream=io.BytesIO();m=R.pack(out,stream,'1',COMMIT,reason='lifecycle-incomplete');self.assertIn(c.STEM+'.mp4',m['files']);self.assertEqual((out/(c.STEM+'.mp4')).read_bytes(),original);stream.seek(0);self.assertEqual(R.replay(REPO,stream,'1',COMMIT)['transport'],'fail')
    def _isolated_failure_stage(self,work,original=False):
        work.mkdir(mode=0o700);out=work/'citation-proof';out.mkdir(mode=0o700)
        if original:put(out,c.STEM+'.mp4',movie())
        return out
    def test_actual_synthetic_age_red_worker_if_available(self):
        age=os.environ.get('EPUB16_TEST_AGE');keygen=os.environ.get('EPUB16_TEST_AGE_KEYGEN')
        if not age or not keygen:self.skipTest('local synthetic age unavailable')
        with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as k:
            root=Path(d).resolve();fixture(root,True,True);folder=Path(k).resolve();key=folder/'synthetic.key';cipher=folder/'red.age';sp.run([keygen,'-o',str(key)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);recipient=sp.check_output([keygen,'-y',str(key)],text=True).strip();old=R.RECIPIENT;R.RECIPIENT=recipient;mask=os.umask(0o077)
            try:
                R.failure(root,'lifecycle-incomplete',ValueError('synthetic'));self.assertEqual(R.seal(REPO,root,cipher,'1',COMMIT,age=Path(age),native_failed=True),'fail')
                with tempfile.TemporaryFile() as clear:
                    sp.run([age,'-d','-i',str(key),str(cipher)],check=True,stdout=clear,stderr=sp.DEVNULL);clear.seek(0);self.assertEqual(R.replay(REPO,clear,'1',COMMIT)['transport'],'fail')
            finally:R.RECIPIENT=old;os.umask(mask)
if __name__=='__main__':unittest.main()
