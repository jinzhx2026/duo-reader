"""Exact committed source prep and synthetic failure-only binding tests; no native."""
import io,json,os,pathlib,plistlib,subprocess as sp,sys,tempfile,unittest,shutil
from unittest.mock import patch
import capture as c
import receipt as r
P=pathlib.Path;REPO=P(sys.argv.pop(1)).resolve();HERE=P(__file__).resolve().parent
BASE=c.git(REPO,'rev-parse','HEAD').decode().strip()
def test_log(cap=c):
    enc=lambda x:cap.canonical(x).decode()
    d={'source_sha256':cap.DECODER,'toolchain_sha256':'a'*64,'binary_sha256':'b'*64}
    lines=['D04_CAPTURE_EXPERIMENT '+cap.EXPERIMENT+' '+cap.GENERATED,'D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_OK '+enc(d),'D04_CREATED {}','D04_GENERATED {}','D04_BOOT {}','D04_CAPTURE_CASE '+cap.CASE,'D04_CAPTURE_ARM 01-archive-B start 100']+[f'D04_UI_STAGE {s} {101+i}' for i,s in enumerate(cap.STAGES[:4])]+['D04_CAPTURE_ARM 01-archive-B end 105','D04_CAPTURE_ARM 02-collapse-A start 110']+[f'D04_UI_STAGE {s} {111+i}' for i,s in enumerate(cap.STAGES[4:])]+['D04_CAPTURE_ARM 02-collapse-A end 113','D04_BUILD_UNCHANGED '+('c'*64),'D09 PREFLIGHT_DECODER_EXECUTED '+enc(d),'D04_CLEANUP {}']
    return '\n'.join(lines)+'\n'
def load_old():
    import importlib.util
    p=REPO/'ci/d04-native-runner-draft/capture.py'
    assert c.sha(p.read_bytes())=='3ec5a9e1d6a29f86d9ee73239db593279fca268c75e4c6b6eab2560b3ff4cb44'
    spec=importlib.util.spec_from_file_location('old_d04_producer_capture',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def raw_proof(root,changed):
    lists={};targets={}
    for target,prefix in (('DuoReader','DuoReader/'),('DuoReaderUITests','DuoReaderUITests/')):
        names=[os.fsencode(str(root/n)) for n in changed if n.startswith(prefix)]
        raw=b'\n'.join(sorted(names))+b'\n';digest=c.sha(raw)
        lists[target]=dict(required=len(names),matchingFileSHA256=[digest]);targets[target]={digest:c.file_blob(raw)}
    return lists,dict(buildRoot=str(root),targets=targets)
def synthetic(proof,cap,scenario=None,old=False):
    import importlib.util
    spec=importlib.util.spec_from_file_location('synthetic_metadata_only',REPO/'ci/test_d09_original_gate.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    uid='AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA';screen='1';runtime='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
    def put(n,v): (proof/n).write_bytes(cap.canonical(v))
    def digest(n):return cap.sha((proof/n).read_bytes())
    put('source-manifest.json',cap.expected_source(REPO,BASE))
    generated={'plists':{'Config/Reader.plist':'d'*64,'Config/Share.plist':'e'*64},'pbxSHA256':'f'*64}
    build=dict(version='D04-BUILD-1' if old else 'D04-BUILD-2',case=cap.CASE,sourceSHA256=digest('source-manifest.json'),generated=generated,binaries={n:'a'*64 for n in ('com.jin.duoreader','com.jin.duoreader.uitests.xctrunner','com.jin.duoreader.uitests','com.jin.duoreader.share')},planSHA256='b'*64,swiftFileLists={'DuoReader':['c'*64],'DuoReaderUITests':['c'*64]})
    if not old:
        changed=set(cap.expected_source(REPO,BASE)['combined35'])|{cap.FIXTURE};root=proof/'native-checkout';lists,raw=raw_proof(root,changed);build['swiftFileLists']=lists;put('filelists.json',raw)
    put('build-pins.json',build)
    (proof/'toolchain.txt').write_text('Xcode 27.3\nBuild version 27C47\n27.3\n');(proof/'displays.txt').write_text(m.MAP)
    put('phone.json',dict(udid=uid,runtime=runtime,ios='27.3',model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',state='Booted',display=screen,pixels=[1206,2622],case=cap.CASE))
    counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0);device=dict(deviceId=uid,deviceName='PhoneLayout',modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator')
    put('summary.json',dict(result='Passed',totalTestCount=1,startTime=99,finishTime=115,**counts,devicesAndConfigurations=[dict(device=device,**counts)]))
    put('native-tests.json',{'testNodes':[{'nodeType':'UI test bundle','name':'DuoReaderUITests','children':[{'nodeType':'Test Case','nodeIdentifier':cap.CASE.split('/',1)[1]+'()','result':'Passed'}]}]})
    events=[];rows=[]
    for clip,start,end,pts in ((cap.CLIPS[0],100,105,[i/4 for i in range(21)]),(cap.CLIPS[1],110,113,[i/4 for i in range(13)])):
        if clip==cap.CLIPS[0] and scenario in ('short','late'):pts=[0,.25,.5]
        if clip==cap.CLIPS[0] and scenario=='shifted':pts=[2+i/4 for i in range(21)]
        movie=proof/(clip+'.mp4');m.make_fixture(movie,pts,[1206,2622]);rows += [f'{clip} {i} {t}' for i,t in enumerate(pts)]+[f'DECODED {clip} {len(pts)} maxGap 0.25']
        for phase,epoch,fields in [('request',start+.1,dict(display=screen,codec='hevc',runner=start)),('ready',start+.4,{}),('released',(start+2.9 if scenario=='short' else end-.5) if scenario in ('short','late') and clip==cap.CLIPS[0] else start+.5,{}),('result',end+.1,dict(runner=end)),('stop',end+.9,dict(alive=True,exit=0,size=movie.stat().st_size)),('original',120,dict(sha256=digest(movie.name)))]:events.append(dict(clip=clip,phase=phase,epoch=epoch,**fields))
    (proof/'clips.jsonl').write_bytes(b'\n'.join(cap.canonical(e) for e in events)+b'\n');(proof/'pts.txt').write_text('\n'.join(rows)+'\n')
    ident=dict(uuid=uid.lower(),runtime=runtime,experiment=cap.EXPERIMENT);cleanup={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True};boot=dict(stage='boot-freshness',bootSteps=[dict(step=x,status='ok') for x in ('command','status','list','model','runtime','freshness')])
    log=test_log(cap).replace('D04_CREATED {}','D04_CREATED '+cap.canonical(ident).decode()).replace('D04_CLEANUP {}','D04_CLEANUP '+cap.canonical(dict(ident,report=cleanup)).decode()).replace('D04_GENERATED {}','D04_GENERATED '+cap.canonical(generated).decode()).replace('D04_BOOT {}','D04_BOOT '+cap.canonical(boot).decode()).replace('D04_BUILD_UNCHANGED '+('c'*64),'D04_BUILD_UNCHANGED '+digest('build-pins.json')).replace('a'*64,digest('toolchain.txt'))
    (proof/'run.log').write_text(log);return log
class Offline(unittest.TestCase):
    def test_exact_transforms_and_no_consumer_capture(self):
        raw=(REPO/c.DRAFT/'D04RemovalFocusUITests.swift').read_bytes();out=c.generate(raw)
        self.assertEqual(c.sha(out),c.GENERATED);self.assertEqual(c.sha(c.record_source((REPO/'ci/record_shelf76.py').read_bytes())),c.RECORDER);self.assertEqual(c.sha(c.decode_source((REPO/'ci/phone_decode.swift').read_bytes())),c.DECODER)
        self.assertIn(b'if removeSelected { folder = nil } else { folder = try captureFolder() }',out)
        self.assertEqual(out.count(b'try signal(folder,'),4);self.assertEqual(out.count(b'D04_CAPTURE_CASE'),1)
        self.assertNotIn(b'"-orbitService"',out)
    def test_actual_mark_order_and_negatives(self):
        raw=test_log();self.assertEqual([s for s,_ in c.marks(raw)['stages']],list(c.STAGES))
        for bad in (raw.replace('D04_UI_STAGE last-B-archived 102\n',''),raw.replace('D04_UI_STAGE last-B-archived 102','D04_UI_STAGE last-B-archived 100'),raw.replace('D04_CAPTURE_ARM 02-collapse-A start 110','D04_CAPTURE_ARM 01-archive-B start 110'),raw+'D04_CLEANUP {}\n',raw.replace(c.CASE,'wrong'),raw.replace(c.DECODER,'f'*64,1),raw.replace('D04_GENERATED {}\n','')):
            with self.subTest(bad=bad[-60:]),self.assertRaises(ValueError):c.marks(bad)
    def test_shell_lifecycle_order(self):
        text=(HERE/'run.sh').read_text();self.assertLess(text.index('decoder compile'),text.index('record_phone_layout.py create'));self.assertLess(text.index('decoder decode'),text.index('uid=$PHONE_UDID'));self.assertLess(text.index('cleanup "$uid"'),text.index('"$adapter" gate'))
        self.assertEqual(text.count('record_phone_layout.py create'),1);self.assertIn('"xcresulttool","get","test-results","tests"',text)
        self.assertNotIn('ffmpeg',text);self.assertNotIn('simctl erase',text)
        for n in ('run.sh','seal.sh'):sp.run(['bash','-n',str(HERE/n)],check=True)
    def test_actual_source_prepare_and_transport_failure_only(self):
        with tempfile.TemporaryDirectory() as td:
            root=P(td)/'repo';sp.run(['git','clone','--shared','--no-checkout',str(REPO),str(root)],check=True,stdout=sp.DEVNULL);sp.run(['git','-C',str(root),'checkout','--detach',BASE],check=True,stdout=sp.DEVNULL)
            proof=root/c.OUT;proof.mkdir(mode=0o700)
            # Use exact real source preparation; no xcodegen, build or simulator.
            sp.run([sys.executable,'-I','-B',str(HERE/'capture.py'),'prepare'],cwd=root,check=True,timeout=180)
            self.assertEqual(c.parse((proof/'source-manifest.json').read_bytes()),c.expected_source(root,BASE));self.assertEqual(c.sha((root/c.FIXTURE).read_bytes()),c.GENERATED)
            self.assertEqual(c.sha((root/'DuoReader/LibraryView.swift').read_bytes()),'34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1')
            c.verify_scope(root,BASE,False)
            p=root/'DuoReader/CollectionStore.swift';old=p.read_bytes();p.write_bytes(old+b'\n')
            with self.assertRaises(ValueError):c.verify_scope(root,BASE,False)
            p.write_bytes(old)
            # Existing A03 tar transport is loaded under a separate D04 identity;
            # fail receipt has no native binding, cannot become pass with missing media.
            cap=root/'ci/d04-producer-v2-draft'
            if cap.exists():
                self.assertEqual(c.sha((cap/'capture.py').read_bytes()),r.CAPTURE_SHA)
            else:
                cap.mkdir();shutil.copy(HERE/'capture.py',cap/'capture.py')
            transport,_=r.transport(root,BASE,True)
            self.assertEqual(transport.VERSION,r.VERSION);self.assertEqual(transport.ALLOWED,c.REQUIRED)
            (proof/'run.log').write_text('synthetic preparation failure only\n')
            out=io.BytesIO();transport.pack(proof,out,'fail',r.MODE,'123',BASE);out.seek(0);self.assertEqual(transport.check_bundle(out,r.MODE,'123',BASE),'fail')
            with self.assertRaises(ValueError):transport.pack(proof,io.BytesIO(),'pass',r.MODE,'123',BASE)
            out.seek(0)
            with self.assertRaises(ValueError):transport.check_bundle(out,r.MODE,'124',BASE)
    def test_synthetic_full_binding_replay_not_native(self):
        import contextlib
        with tempfile.TemporaryDirectory() as td:
            proof=P(td);log=synthetic(proof,c);receiver=io.StringIO()
            with contextlib.redirect_stdout(receiver):bound=c.binding(REPO,proof,BASE,complete=False)
            self.assertTrue(bound['strictCleanup']);self.assertEqual(bound['nativeTest'],c.CASE.split('/',1)[1]+'()')
            original=log+receiver.getvalue();(proof/'run.log').write_text(original)
            self.assertEqual(c.binding(REPO,proof,BASE,complete=True),bound)
            (proof/'run.log').write_text(original.replace('D04_UI_STAGE last-A-archived 111','D04_UI_STAGE last-A-archived 110.3'))
            with self.assertRaises(ValueError):c.binding(REPO,proof,BASE,complete=True)
    def test_old_full_gate_short_and_shifted_accept_v2_rejects(self):
        import contextlib
        old=load_old()
        for scenario in ('short','late','shifted'):
            with self.subTest(scenario=scenario),tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
                op=P(a);np=P(b);synthetic(op,old,scenario,old=True);synthetic(np,c,scenario)
                with contextlib.redirect_stdout(io.StringIO()):self.assertTrue(old.binding(REPO,op,BASE,complete=False)['strictCleanup'])
                reason={'short':'does not cover','late':'release beyond tolerance','shifted':'initial/ordered PTS'}[scenario]
                with self.assertRaisesRegex(ValueError,reason):c.binding(REPO,np,BASE,complete=False)
    def test_actual_old_build_artifacts_substring_false_accept_and_v2_reject(self):
        old=load_old()
        with tempfile.TemporaryDirectory() as td:
            root=P(td).resolve()
            # Synthetic binaries/plan only; real pinned helper verifies their actual path schema.
            for n in ('ci/knowledge-two-files-lifecycle-draft/prepare_build.py','ci/combined35-compile-draft/manifest.json','ci/strict-swift-filelist-draft/filelist.py'):
                p=root/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(REPO/n,p)
            (root/c.OUT).mkdir();(root/c.OUT/'source-manifest.json').write_bytes(c.canonical(c.expected_source(root,BASE)))
            product=root/'build/Build/Products';debug=product/'Debug-iphonesimulator';app=debug/'DuoReader.app';runner=debug/'DuoReaderUITests-Runner.app';plugin=runner/'PlugIns/DuoReaderUITests.xctest'
            for name,p in (('com.jin.duoreader',app),('com.jin.duoreader.uitests.xctrunner',runner),('com.jin.duoreader.uitests',plugin),('com.jin.duoreader.share',app/'PlugIns/BookShare.appex')):
                p.mkdir(parents=True,exist_ok=True);(p/'Info.plist').write_bytes(plistlib.dumps(dict(CFBundleIdentifier=name,CFBundleExecutable='binary')));(p/'binary').write_bytes(b'synthetic binary')
            (product/'DuoReader_iphonesimulator27.3-arm64.xctestrun').write_bytes(plistlib.dumps(dict(TestConfigurations=[dict(TestTargets=[dict(TestHostPath=str(runner),UITargetAppPath=str(app),TestBundlePath=str(plugin))])])))
            changed=set(c.expected_source(root,BASE)['combined35'])|{c.FIXTURE}
            inter=root/'build/Build/Intermediates.noindex';paths={}
            for target,prefix in (('DuoReader','DuoReader/'),('DuoReaderUITests','DuoReaderUITests/')):
                p=inter/(target+'.build')/'Objects-normal/arm64/Inputs.SwiftFileList';p.parent.mkdir(parents=True)
                vals=[str(root/n).encode() for n in changed if n.startswith(prefix)]
                p.write_bytes(b'\n'.join(sorted(v+b'.disabled' for v in vals))+b'\n');paths[target]=(p,vals)
            generated=dict(plists={},pbxSHA256='x')
            original_check=sp.check_output
            def command(args,*aa,**kw):
                return 'arm64\n' if args[:3]==['xcrun','lipo','-archs'] else original_check(args,*aa,**kw)
            with patch.object(old,'verify_scope',return_value=generated),patch.object(c,'verify_scope',return_value=generated),patch.object(sp,'check_output',side_effect=command):
                self.assertEqual(set(old.build_artifacts(root,BASE)[0]['swiftFileLists']),set(paths))
                with self.assertRaisesRegex(RuntimeError,'missing exact compiler input records'):c.build_artifacts(root,BASE)
                for p,vals in paths.values():p.write_bytes(b'\n'.join(sorted(vals))+b'\n')
                pins,_,raw=c.build_artifacts(root,BASE)
                self.assertTrue(c.replay_filelists(root,c.expected_source(root,BASE),pins['swiftFileLists'],raw))
                target='DuoReader';rows=raw['targets'][target];d=next(iter(rows));blob=c.unblob(rows.pop(d),2<<20);first=blob.splitlines()[0];wrong=blob.replace(first,first+b'.disabled',1);wd=c.sha(wrong);rows[wd]=c.file_blob(wrong);pins['swiftFileLists'][target]['matchingFileSHA256']=[wd]
                with self.assertRaisesRegex(ValueError,'exact same-target compiler record membership'):c.replay_filelists(root,c.expected_source(root,BASE),pins['swiftFileLists'],raw)
    def test_distinct_private_pass_stream_and_raw_records_required(self):
        import contextlib
        with tempfile.TemporaryDirectory() as d:
            top=P(d).resolve();repo=top/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(repo)],check=True);sp.run(['git','-C',str(repo),'checkout','-q','--detach',BASE],check=True)
            folder=repo/'ci/d04-producer-v2-draft';folder.mkdir(exist_ok=True);shutil.copyfile(HERE/'capture.py',folder/'capture.py')
            proof=top/'proof';proof.mkdir(mode=0o700);log=synthetic(proof,c);marker=io.StringIO()
            with contextlib.redirect_stdout(marker):c.binding(repo,proof,BASE,complete=False)
            (proof/'run.log').write_text(log+marker.getvalue());transport,_=r.transport(repo,BASE,False)
            stream=io.BytesIO();transport.pack(proof,stream,'pass',r.MODE,'123',BASE);stream.seek(0);self.assertEqual(transport.check_bundle(stream,r.MODE,'123',BASE),'pass')
            self.assertEqual(transport.VERSION,'D04-UI-2')
            stream.seek(0)
            with self.assertRaises(ValueError):transport.check_bundle(stream,r.MODE,'124',BASE)
            # Coherently rehash raw invalid records and build pin/log; independently replayed path membership rejects.
            pins_path=proof/'build-pins.json';raw_path=proof/'filelists.json';pins=c.parse(pins_path.read_bytes());raw=c.parse(raw_path.read_bytes());target='DuoReader';rows=raw['targets'][target];d=next(iter(rows));blob=c.unblob(rows.pop(d),2<<20);first=blob.splitlines()[0];wrong=blob.replace(first,first+b'.disabled',1);wd=c.sha(wrong);rows[wd]=c.file_blob(wrong);pins['swiftFileLists'][target]['matchingFileSHA256']=[wd]
            oldpin=c.sha(pins_path.read_bytes());pins_path.write_bytes(c.canonical(pins));raw_path.write_bytes(c.canonical(raw));(proof/'run.log').write_text((proof/'run.log').read_text().replace(oldpin,c.sha(pins_path.read_bytes())))
            with self.assertRaisesRegex(ValueError,'exact same-target compiler record membership'):transport.pack(proof,io.BytesIO(),'pass',r.MODE,'123',BASE)
    def test_historical_strict_original_gate_unchanged(self):
        sp.run([sys.executable,'-B',str(REPO/'ci/test_d09_original_gate.py')],check=True,timeout=60,stdout=sp.DEVNULL)
if __name__=='__main__':unittest.main()
