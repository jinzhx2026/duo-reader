import copy,hashlib,json,os,pathlib,shutil,subprocess as sp,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
SOURCE=pathlib.Path(sys.argv.pop(1)).resolve()
BASE='816e5a55be785d58fbbc37e69ed9b46c3b039bc6'
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=pathlib.Path(cls.tmp.name)/'repo'
        sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.root)],check=True);sp.run(['git','-C',str(cls.root),'checkout','-q','--detach',BASE],check=True)
        dest=cls.root/'ci/a03-geometry-host-draft';dest.mkdir();shutil.copyfile(HERE/'capture.py',dest/'capture.py')
        cls.adapter=dest/'capture.py'
        import importlib.util
        spec=importlib.util.spec_from_file_location('isolated_capture',cls.adapter);cls.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.m)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_generated_test_only_capture_handshake_and_exact_case(self):
        m=self.m;raw=(m.DRAFT/'A03GeometryTests.swift').read_text();s=m.generate(raw)
        self.assertEqual(s.count('try signal(folder, clip, "start")'),1);self.assertEqual(s.count('try signal(folder, clip, "end")'),1)
        self.assertIn('let view=viewport(app,fixture)\n        let clip',s)
        self.assertLess(s.index('try signal(folder, clip, "start")'),s.index('let dot=margin'))
        self.assertLess(s.index('flowAnchor(margin(app,"flow-restore",view,fixture.safe)),original)'),s.index('try signal(folder, clip, "end")'))
        self.assertEqual(s.count('let folder = try captureFolder()'),2);self.assertEqual(s.count('try exercise('),4)
        self.assertEqual(s.count('A03_CAPTURE_CASE'),2)
        for x in ('coordinate(','.swipe','adjust(toNormalizedSliderPosition','import-fixture'):
            self.assertNotIn(x,s)
        with self.assertRaises(RuntimeError):m.generate(raw+'\n')
        print('Generated test SHA256',hashlib.sha256(s.encode()).hexdigest())
    def test_actual_ordered_prepare_and_recorder_scope(self):
        r=sp.run([sys.executable,'-I','-B',str(self.adapter),'prepare'],cwd=self.root,text=True,capture_output=True)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('A03_CAPTURE_EXPERIMENT',r.stdout)
        changed=sp.check_output(['git','-C',str(self.root),'diff','--name-only','HEAD','--'],text=True).splitlines()
        self.assertEqual(set(changed),{f'DuoReader/{x}.swift' for x in self.m.POST}|{'ci/record_shelf76.py','ci/phone_decode.swift'})
        test=(self.root/'DuoReaderUITests/A03GeometryTests.swift').read_text()
        self.assertEqual(test,self.m.generate((self.m.DRAFT/'A03GeometryTests.swift').read_text()))
        rec=(self.root/'ci/record_shelf76.py').read_text();self.assertIn('codec="hevc"',rec);self.assertIn('"--codec=hevc"',rec)
        dec=(self.root/'ci/phone_decode.swift').read_text();self.assertIn('["01-ltr", "02-rtl"]',dec);self.assertIn('kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange',dec)
        self.assertNotIn('01-export',test);self.assertNotIn('02-import',test)
    def test_arm_order_wrong_case_duplicate_timestamp_negatives(self):
        m=self.m;case=m.CASES['phone'];rows='A03_CAPTURE_CASE '+case+'\n'+''.join(f'A03_CAPTURE_ARM {clip} {phase} {i}.0\n' for i,(clip,phase) in enumerate([(a,b) for a in m.CLIPS for b in ('start','end')],1))
        self.assertEqual(len(m.arm_rows(rows,case)),4)
        for bad in (rows.replace(case,m.CASES['fold']),rows+'A03_CAPTURE_ARM 02-rtl end 5.0\n',rows.replace('3.0','2.0'),rows.replace('3.0','nan'),rows.replace('01-ltr start','01-ltr end'),rows.replace('A03_CAPTURE_ARM 01-ltr start 1.0\n','')):
            with self.assertRaises(RuntimeError):m.arm_rows(bad,case)
    def test_actual_original_gate_synthetic_metadata_negatives(self):
        m=self.m;d09,_,_,original=m.modules()
        from test_d09_original_gate import make_fixture,MAP,UDID
        for bad in ('','cleanup','wrong-case','wrong-encoded-dimensions','omit-pts','stale-manifest','arm-mismatch'):
            with tempfile.TemporaryDirectory() as folder:
                prev=m.OUT;m.OUT=pathlib.Path(folder)
                try:
                    case=m.CASES['phone'];identity=dict(uuid=UDID.lower(),runtime='com.apple.CoreSimulator.SimRuntime.iOS-27-3',experiment=m.EXPERIMENT)
                    report={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
                    if bad=='cleanup':report['steps']['shutdown']='TimeoutExpired';report['cleanupConfirmed']=False
                    def put(name,value): (m.OUT/name).write_text(value if isinstance(value,str) else json.dumps(value))
                    put('toolchain.txt','\n'.join(original.TOOLCHAIN)+'\n');put('displays.txt',MAP)
                    put('phone.json',dict(case=m.CASES['fold'] if bad=='wrong-case' else case,model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',runtime=identity['runtime'],ios='27.3',state='Booted',pixels=original.PIXELS,display='1',udid=UDID))
                    put('summary.json',dict(result='Passed',totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0,devicesAndConfigurations=[dict(device=dict(deviceId=UDID,osVersion='27.3',platform='iOS Simulator'))]))
                    log=['A03_CAPTURE_EXPERIMENT '+m.EXPERIMENT+' '+m.GENERATED_SHA,'A03_CREATED '+json.dumps(identity),'A03_BOOT '+json.dumps({'stage':'boot-freshness'}),'A03_CAPTURE_CASE '+case];events=[];pts=[]
                    for i,clip in enumerate(m.CLIPS):
                        movie=m.OUT/(clip+'.mp4');make_fixture(movie,[0,.25,.5],[2622,1206] if bad=='wrong-encoded-dimensions' else original.PIXELS,order=[0,300,150]);base=100+i*10
                        start=base-.1;end=base+2.9
                        log.extend([f'A03_CAPTURE_ARM {clip} start {start}',f'A03_CAPTURE_ARM {clip} end {end+(1 if bad=="arm-mismatch" else 0)}'])
                        events.extend(dict(clip=clip,phase=phase,epoch=base+j,**fields) for j,(phase,fields) in enumerate([('request',dict(runner=start,display='1',codec='hevc')),('ready',{}),('released',{}),('result',dict(runner=end)),('stop',dict(alive=True,exit=0,size=movie.stat().st_size)),('original',dict(sha256=d09.movie_digest(movie)))]))
                        pts.extend([f'{clip} 0 0.0',f'{clip} 1 0.25']+([] if bad=='omit-pts' else [f'{clip} 2 0.5'])+[f'DECODED {clip} {2 if bad=="omit-pts" else 3} maxGap 0.25'])
                    log.append('A03_CLEANUP '+json.dumps(dict(identity,report=report)))
                    put('run.log','\n'.join(log)+'\n');put('clips.jsonl','\n'.join(json.dumps(e) for e in events));put('pts.txt','\n'.join(pts))
                    if bad=='stale-manifest':put('manifest.json',{})
                    if bad:
                        with self.subTest(bad=bad),self.assertRaises(RuntimeError):m.gate('phone')
                    else:m.gate('phone')
                finally:m.OUT=prev
    def test_runner_cleanup_before_original_and_no_transport(self):
        script=(HERE/'run.sh').read_text();sp.run(['bash','-n'],input=script,text=True,check=True)
        self.assertIn('readonly PHONE_UDID',script);self.assertIn('record "$mode" "$1"',script)
        self.assertLess(script.rindex('cleanup "$PHONE_UDID"'),script.index('gate "$mode"'))
        for forbidden in ('upload-artifact','age --encrypt','simctl openurl','Donor','workflow_dispatch'):
            self.assertNotIn(forbidden,script)
if __name__=='__main__':unittest.main()
