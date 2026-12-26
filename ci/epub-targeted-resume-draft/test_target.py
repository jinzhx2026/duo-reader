"""Offline source and synthetic timing regressions only."""
import hashlib,json,os,plistlib,struct,uuid,subprocess as sp,tempfile,unittest
from pathlib import Path
import target as t
REPO=Path.cwd().resolve()
class Tests(unittest.TestCase):
    def test_exact_clip_scope_and_unchanged_route(self):
        raw=t.transform_test(REPO);self.assertEqual(t.sha(raw),t.TEST_POST);text=raw.decode()
        self.assertEqual(text.count('try signal('),2);self.assertNotIn('try signal("01-export"',text);self.assertNotIn('try signal("02-import"',text)
        self.assertIn('testExportEPUBSpineAndTargetedReopen()',text);self.assertIn('try signal("01-epub16-return", "start")',text)
        self.assertLess(text.index('mark("epub-spine-order")'),text.index('try signal("01-epub16-return", "start")'))
        self.assertLess(text.index('mark("epub-target-before")'),text.index('tap(reader.buttons["owned-tools"]'))
        self.assertLess(text.index('mark("epub-nonzero-reopened")'),text.index('try signal("01-epub16-return", "end")'))
        for token in ('paragraph(0, mayScroll: false)','paragraph(7, mayScroll: true)','paragraph(8, mayScroll: true)','paragraph(15, mayScroll: true)','paragraph(15, mayScroll: false)','pick(reader, "reader", returned: owned)','returnStage(reader)','XCTAssertFalse(visible(reader.staticTexts["owned-ink-0"]))','XCTAssertFalse(reader.staticTexts["owned-ink-16"].exists)'):
            self.assertIn(token,text)
        self.assertEqual(t.sha(t.decoder_source(REPO)),t.DECODER_POST);self.assertIn(b'for stem in ["01-epub16-return"]',t.decoder_source(REPO));self.assertNotIn(b'02-import',t.decoder_source(REPO))
        script=t.run_source(REPO);self.assertEqual(t.sha(script),t.RUNNER_POST);sp.run(['bash','-n'],input=script,check=True)
        self.assertIn(b'target.py collect',script);self.assertIn(b'get test-results tests',script)
        self.assertLess(script.index(b'target.py compile'),script.index(b'PHONE_UDID=$('));self.assertLess(script.index(b'target.py record'),script.index(b'target.py decode'))
    def test_real_preparation_clean_disposable(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()/'repo';sp.run(['git','clone','--shared','--no-checkout',str(REPO),str(root)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            head=sp.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip();sp.run(['git','-C',str(root),'checkout','--detach',head],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            before=Path.cwd();os.chdir(root)
            try:t.prepare(root)
            finally:os.chdir(before)
            for n,digest in (('DuoReaderUITests/EPUBRootTests.swift',t.TEST_POST),('ci/record_shelf76.py',t.RECORDER_POST),('ci/phone_decode.swift',t.DECODER_POST)):
                self.assertEqual(t.sha((root/n).read_bytes()),digest)
            self.assertEqual(t.sha((root/'ci/d09/Donor/PocketOrbit.epub').read_bytes()),'c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a')
            self.assertFalse((root/'citation-proof').exists())
    def fixture(self):
        times=[10.,20.,25.,30.,40.,41.,50.,51.,52.,60.,61.,62.,66.,67.]
        rows=list(zip(t.STAGES,times));events=[dict(clip=t.STEM,phase=p,epoch=x,**k) for p,x,k in zip(('request','ready','released','result','stop','original'),(43.,44.,45.,71.,72.,73.),(dict(runner=42.),{},{},dict(runner=70.),{},{}))]
        return rows,events,[0.,27.]
    def test_actual_window_not_late_or_short(self):
        rows,events,pts=self.fixture();self.assertEqual(t.interval(rows,events,pts)['visualReview'],'pending')
        for bad in ([0.,.5],[2.,29.],[0.,400.]):
            with self.assertRaisesRegex(ValueError,'span'):t.interval(rows,events,bad)
        events[2]['epoch']=53.
        with self.assertRaisesRegex(ValueError,'outside'):t.interval(rows,events,pts)
        rows,events,pts=self.fixture();events[-2]['epoch']=400.;events[-1]['epoch']=401.
        with self.assertRaisesRegex(ValueError,'bounded'):t.interval(rows,events,pts)
    def test_exact_full_marks_and_old_gate_not_relabelled(self):
        rows,events,pts=self.fixture();raw='\n'.join(f'D09 {n} {x}' for n,x in rows).encode();self.assertEqual(t.marks(raw),rows)
        for bad in (raw.replace(b'D09 epub-return-stage-ready 60.0\n',b''),raw.replace(b'epub-nonzero-reopened 67.0',b'epub-nonzero-reopened 63.0'),raw.replace(b'epub-tools 51.0',b'epub-tools 51.0\nD09 epub-tools 51.5')):
            with self.assertRaises(ValueError):t.marks(bad)
        g=t.module_gate(REPO);self.assertEqual(g.CLIPS,t.CLIPS);self.assertEqual(g.CASES,{t.CASE})
        # The reused decoder row check independently rejects duplicate/missing raw, not just a PASS marker.
        with self.assertRaises(RuntimeError):g.decoder_rows(b'01-epub16-return 0 0.0\n01-epub16-return 1 0.0\nDECODED 01-epub16-return 2 maxGap 0.0\n')
        with self.assertRaises(RuntimeError):g.decoder_rows(b'01-export 0 0.0\n01-export 1 0.5\nDECODED 01-export 2 maxGap 0.5\n')
    def test_full_target_evaluator_synthetic_raw_state_samples_and_cleanup(self):
        def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
        def full(k,v):return box(k,b'\0'*4+v)
        def metadata(n,duplicate=False):
            visual=bytearray(78);struct.pack_into('>HH',visual,24,1206,2622)
            stsd=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',visual));stsz=full(b'stsz',struct.pack('>II',1,n));stts=full(b'stts',struct.pack('>III',1,n,150))
            mdhd=full(b'mdhd',struct.pack('>IIII',0,0,600,n*150)+b'\0'*4);hdlr=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12)
            # Explicit duplicate composition for the unmodified raw sample-table gate.
            ctts=full(b'ctts',struct.pack('>I',n)+b''.join(struct.pack('>Ii',1,150 if i==0 else 0) for i in range(n))) if duplicate else b''
            return box(b'mdat',b'x'*n)+box(b'moov',box(b'trak',box(b'mdia',mdhd+hdlr+box(b'minf',box(b'stbl',stsd+stsz+stts+ctts)))))
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder).resolve()
            def put(name,raw):
                p=out/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o600)
            def js(name,value):put(name,json.dumps(value,sort_keys=True,separators=(',',':')).encode())
            e=t.load(REPO,'ci/epub-d09/epub_d09.py');data='target-state/'
            put(data+'Library/Application Support/Collection/'+e.DIGEST+'.epub',e.fixture())
            js(data+'Library/Application Support/Collection/index.json',dict(volumes=[dict(id=e.DIGEST,title=e.TITLE,author=e.AUTHOR,file=e.DIGEST+'.epub')]))
            prefs=data+'Library/Preferences/com.jin.duoreader.plist';put(prefs,plistlib.dumps({'owned.'+e.DIGEST+'.paragraph':13}))
            for n,b in (('selected',b'single-match'),('handoff',b'\x01'),('created',b'\x01'),('dismissed',b'\x01'),('epub-close-anchor',b'\x0d'),('epub-restored-anchor',b'\x0d')):put(data+'tmp/d09-'+n,b)
            checks=t.state_replay(REPO,out);js('checks.json',checks)
            u=str(uuid.uuid4()).upper();phone=dict(udid=u,case=t.CASE,model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',runtime='com.apple.CoreSimulator.SimRuntime.iOS-27-3',ios='27.3',state='Booted',pixels=[1206,2622],display='1');js('phone.json',phone)
            toolchain=b'Xcode 27.3\nBuild version 27C47\n27.3\n';put('toolchain.txt',toolchain);put('displays.txt',b'(1) LCD:\n Screen Type: Integrated\n Screen ID: 1\n Pixel Size: {1206, 2622}\n')
            counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
            js('summary.json',dict(result='Passed',totalTestCount=1,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=u,deviceName='PhoneLayout',modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator'))]))
            js('native-tests.json',dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=t.CASE.split('/',1)[1]+'()',result='Passed')])]))
            rows,events,_=self.fixture();n=109;pts=[i*.25 for i in range(n)];movie=metadata(n);put(t.STEM+'.mp4',movie)
            def event_file(m):
                events[0].update(codec='hevc',display='1');events[-2].update(alive=True,exit=0,size=len(m));events[-1]['sha256']=t.sha(m);put('clips.jsonl',''.join(json.dumps(x)+'\n' for x in events).encode())
            event_file(movie)
            put('pts.txt',(''.join(f'{t.STEM} {i} {p}\n' for i,p in enumerate(pts))+f'DECODED {t.STEM} {n} maxGap 0.25\n').encode())
            binding=json.dumps(dict(source_sha256=t.DECODER_POST,toolchain_sha256=t.sha(toolchain),binary_sha256='a'*64),sort_keys=True)
            log='\n'.join(['D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_OK '+binding,f'xcodebuild test-without-building -only-testing:{t.CASE} -destination "platform=iOS Simulator,id={u}" -parallel-testing-enabled NO -xctestrun DuoReader_iphonesimulator27.3-arm64.xctestrun -resultBundlePath Phone.xcresult',*[f'D09 {x} {v}' for x,v in rows],'D09 PREFLIGHT_DECODER_EXECUTED '+binding,'D09_CLEANUP '+json.dumps(dict(udid=u,cleanupConfirmed=True,cleanupBegins=74.))])
            put('run.log',log.encode());report=t.evaluate(REPO,out);self.assertEqual(report['samples']['count'],109);self.assertEqual(report['visualReview'],'pending');self.assertEqual(t.cleanup(REPO,out)['udid'],u)
            wrong=metadata(n,True);put(t.STEM+'.mp4',wrong);event_file(wrong)
            with self.assertRaisesRegex(RuntimeError,'duplicate original encoded'):t.evaluate(REPO,out)
            put(t.STEM+'.mp4',movie);event_file(movie)
            put(prefs,plistlib.dumps({'owned.'+e.DIGEST+'.paragraph':12}))
            with self.assertRaises(RuntimeError):t.evaluate(REPO,out)
            put(prefs,plistlib.dumps({'owned.'+e.DIGEST+'.paragraph':13}))
            put('run.log',log.replace('"cleanupConfirmed": true','"cleanupConfirmed": false').encode())
            with self.assertRaisesRegex(ValueError,'cleanup'):t.cleanup(REPO,out)
if __name__=='__main__':unittest.main()
