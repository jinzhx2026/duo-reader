import hashlib,importlib.util,io,json,os,pathlib,shutil,subprocess as sp,sys,tarfile,tempfile,unittest,zipfile
from unittest.mock import patch
HERE=pathlib.Path(__file__).resolve().parent
REPO=pathlib.Path(sys.argv.pop(1)).resolve()
RUN='987';COMMIT='a'*40
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=pathlib.Path(cls.tmp.name)/'repo';cls.root.mkdir()
        sp.run(['tar','-x','-C',str(cls.root)],input=sp.check_output(['git','-C',str(REPO),'archive','e3f0872bf09d988410641219b8a4d01973b7eb23']),check=True)
        host=cls.root/'ci/a03-geometry-host-draft'
        if not host.is_dir():raise RuntimeError('exact committed host draft missing')
        dest=cls.root/'ci/a03-geometry-receipt-draft';dest.mkdir();shutil.copyfile(HERE/'receipt.py',dest/'receipt.py')
        spec=importlib.util.spec_from_file_location('a03_receipt_test',dest/'receipt.py');cls.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.m)
        cls.cap,cls.d09,cls.original=cls.m.native_modules()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):self.tmp2=tempfile.TemporaryDirectory();self.out=pathlib.Path(self.tmp2.name)
    def tearDown(self):self.tmp2.cleanup()
    def put(self,name,value):
        (self.out/name).write_text(value if isinstance(value,str) else json.dumps(value))
    def fixture(self,mode='phone',bad=None):
        from test_d09_original_gate import make_fixture,MAP,UDID
        m=self.m;case=m.CASES[mode];uid=dict(uuid=UDID.lower(),runtime='com.apple.CoreSimulator.SimRuntime.iOS-27-3',experiment=m.EXPERIMENT)
        report={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
        if bad=='cleanup':report['steps']['shutdown']='TimeoutExpired';report['cleanupConfirmed']=False
        boot={'stage':'boot-freshness','bootSteps':[dict(step=x,status='ok') for x in ('command','status','list','model','runtime','freshness')]}
        if bad=='boot':boot['bootSteps'].pop()
        self.put('toolchain.txt','\n'.join(self.original.TOOLCHAIN)+'\n');self.put('displays.txt',MAP)
        self.put('phone.json',dict(case=case,model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',runtime=uid['runtime'],ios='27.3',state='Booted',pixels=self.original.PIXELS,display='1',udid=UDID))
        self.put('summary.json',dict(result='Failed' if bad=='summary' else 'Passed',totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0,devicesAndConfigurations=[dict(device=dict(deviceId=UDID,osVersion='27.3',platform='iOS Simulator'))]))
        checks=dict(experiment=m.EXPERIMENT,case=case,syntheticGeometry=True,sensorEvidence=False,filesIngressEvidence=False,strictCleanup=True)
        if bad=='sensor':checks['sensorEvidence']=True
        self.put('checks.json',checks)
        log=['A03_CAPTURE_EXPERIMENT '+m.EXPERIMENT+' '+m.GENERATED,'A03_CREATED '+json.dumps(uid),'A03_BOOT '+json.dumps(boot),'A03_CAPTURE_CASE '+case];events=[];pts=[]
        for i,clip in enumerate(m.CLIPS):
            movie=self.out/(clip+'.mp4');make_fixture(movie,[0,.25,.5],[2622,1206] if bad=='dimensions' else self.original.PIXELS,order=[0,300,150]);base=100+i*10
            start=base-.1;end=base+2.9
            log.extend([f'A03_CAPTURE_ARM {clip} start {start}',f'A03_CAPTURE_ARM {clip} end {end+(1 if bad=="arm" else 0)}'])
            events.extend(dict(clip=clip,phase=phase,epoch=base+j,**fields) for j,(phase,fields) in enumerate([('request',dict(runner=start,display='1',codec='hevc')),('ready',{}),('released',{}),('result',dict(runner=end)),('stop',dict(alive=True,exit=0,size=movie.stat().st_size)),('original',dict(sha256=self.d09.movie_digest(movie)))]))
            pts.extend([f'{clip} 0 0.0',f'{clip} 1 0.25']+([] if bad=='pts' else [f'{clip} 2 0.5'])+[f'DECODED {clip} {2 if bad=="pts" else 3} maxGap 0.25'])
        log.append('A03_CLEANUP '+json.dumps(dict(uid,report=report)))
        gate=dict(experiment=m.EXPERIMENT,case=case,originals={clip:dict(count=3,timescale=600,codec='hvc1') for clip in m.CLIPS})
        if bad=='gate':gate['originals'][m.CLIPS[0]]['count']=4
        log.append('A03 ORIGINAL SAMPLE GATE OK '+json.dumps(gate))
        if bad=='duplicate-gate':log.append(log[-1])
        self.put('run.log','\n'.join(log)+'\n');self.put('clips.jsonl','\n'.join(json.dumps(x) for x in events));self.put('pts.txt','\n'.join(pts))
    def packed(self,result='pass',mode='phone'):
        out=io.BytesIO();self.m.pack(self.out,out,result,mode,RUN,COMMIT);return out.getvalue()
    def members(self,raw):
        with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as tar:return [(a,tar.extractfile(a).read()) for a in tar]
    def tamper(self,raw,fn):
        members=fn(self.members(raw));out=io.BytesIO()
        with tarfile.open(fileobj=out,mode='w') as tar:
            for info,data in members:
                info.size=len(data);tar.addfile(info,io.BytesIO(data))
        return out.getvalue()
    def manifest_change(self,raw,key,value):
        def f(rows):
            out=[]
            for a,b in rows:
                if a.name=='manifest.json':
                    obj=json.loads(b);obj[key]=value;b=json.dumps(obj).encode()
                out.append((a,b))
            return out
        return self.tamper(raw,f)
    def test_synthetic_pass_binding_both_exact_cases(self):
        for mode in ('phone','fold'):
            self.fixture(mode);raw=self.packed(mode=mode)
            self.assertEqual(self.m.check_bundle(io.BytesIO(raw),mode,RUN,COMMIT),'pass')
            manifest=json.loads(self.members(raw)[-1][1]);self.assertEqual(manifest['version'],'A03-GEO-1');self.assertEqual(manifest['case'],self.m.CASES[mode]);self.assertEqual(set(manifest['files']),self.m.ALLOWED);self.assertFalse(manifest['native']['sensorEvidence'])
            for m,r,c in (('fold' if mode=='phone' else 'phone',RUN,COMMIT),(mode,'988',COMMIT),(mode,RUN,'b'*40)):
                with self.assertRaises(self.m.ReceiptError):self.m.check_bundle(io.BytesIO(raw),m,r,c)
    def test_strict_native_negatives_and_fail_receipts(self):
        for bad in ('cleanup','boot','summary','sensor','dimensions','arm','pts','gate','duplicate-gate'):
            self.fixture(bad=bad)
            with self.subTest(bad=bad),self.assertRaises((RuntimeError,ValueError)):self.packed()
            raw=self.packed('fail');self.assertEqual(self.m.check_bundle(io.BytesIO(raw),'phone',RUN,COMMIT),'fail')
    def test_partial_failure_and_no_historical_relabel(self):
        self.put('run.log','synthetic failure only');raw=self.packed('fail')
        self.assertEqual(self.m.check_bundle(io.BytesIO(raw),'phone',RUN,COMMIT),'fail')
        for key,value in [('version','D09-1'),('result','pass'),('native',{}),('missing',[]),('case',self.m.CASES['fold'])]:
            with self.assertRaises(self.m.ReceiptError):self.m.check_bundle(io.BytesIO(self.manifest_change(raw,key,value)),'phone',RUN,COMMIT)
        with self.assertRaises(self.m.ReceiptError):self.packed()
    def test_tar_hash_duplicate_extra_and_unsafe(self):
        self.put('run.log','synthetic failure');raw=self.packed('fail')
        def add(rows,name,type=tarfile.REGTYPE):
            a=tarfile.TarInfo(name);a.type=type;return rows+[(a,b'x')]
        for transform in (lambda rows:add(rows,'../key'),lambda rows:add(rows,'01-export.mp4'),lambda rows:add(rows,'run.log'),lambda rows:add(rows,'phone.json',tarfile.SYMTYPE),lambda rows:[(a,b'bad' if a.name=='run.log' else b) for a,b in rows]):
            with self.assertRaises(self.m.ReceiptError):self.m.check_bundle(io.BytesIO(self.tamper(raw,transform)),'phone',RUN,COMMIT)
        for bad in (raw+b'private trailing content',raw+b'\0'*10240,raw[:-1]+b'x'):
            with self.assertRaises(self.m.ReceiptError):self.m.check_bundle(io.BytesIO(bad),'phone',RUN,COMMIT)
        (self.out/'phone.json').symlink_to(self.out/'run.log')
        with self.assertRaises(OSError):self.packed('fail')
    def test_actual_zip_validator_and_mocked_authentication_no_key(self):
        self.put('run.log','synthetic failed diagnostic');raw=self.packed('fail')
        cipher=b'age-encryption.org/v1\n-> X25519 synthetic'
        z=self.out/'test.zip'
        with zipfile.ZipFile(z,'w') as ar:ar.writestr('object.age',cipher)
        args=(z,self.m.sha(z.read_bytes()),self.m.sha(cipher),'phone',RUN,COMMIT,'unused-no-key','unused-age')
        def fake(args,**kwargs):kwargs['stdout'].write(raw);return sp.CompletedProcess(args,0)
        with patch.object(self.m.sp,'run',side_effect=fake) as invoke:
            self.assertEqual(self.m.verify_zip(*args),'fail');self.assertEqual(invoke.call_count,1)
            with self.assertRaises(ValueError):self.m.verify_zip(z,'0'*64,*args[2:])
        with patch.object(self.m.sp,'run',return_value=sp.CompletedProcess([],1)):
            with self.assertRaises(self.m.ReceiptError):self.m.verify_zip(*args)
    def test_shell_exact_recipient_and_no_cleartext_archive(self):
        raw=(HERE/'seal.sh').read_text();sp.run(['bash','-n'],input=raw,text=True,check=True)
        self.assertEqual(raw.count(self.m.RECIPIENT),1);self.assertIn('--encrypt -r "$recipient"',raw);self.assertIn('os.link(',raw);self.assertNotIn('tar -',raw);self.assertNotIn('age-keygen',raw)
if __name__=='__main__':unittest.main()
