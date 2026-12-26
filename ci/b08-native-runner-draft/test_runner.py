"""Exact isolated B08 source + explicitly synthetic passive/ledger/receipt tests."""
import contextlib,copy,importlib.util,io,json,shutil,subprocess as sp,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
import capture as c
import observation as o
import receipt as r
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
BASE=c.SOURCE_FREEZE;UID='AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA';RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
def fixture():
    # Use exactly the pre-reviewed source observer's intentionally synthetic
    # fixture. No simulator consulted, no real or physical feedback produced.
    path=REPO/c.DRAFT/'test_native.py';oldv=sys.argv;oldp=sys.path[:]
    try:
        sys.argv=[str(path),str(REPO),BASE];sys.path.insert(0,str(path.parent))
        spec=importlib.util.spec_from_file_location('synthetic_b08_observer_fixture',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        events,ui=m.fixture()
    finally:sys.argv=oldv;sys.path[:]=oldp
    raw=lambda seq:b'\n'.join(c.canonical(e) for e in seq)+b'\n'
    return raw([x for x in events if not x['quiet']]),raw(events),ui
def observations(normal,final):
    return [dict(stage=stage,udid=UID.lower(),containerUUID='cccccccc-cccc-cccc-cccc-cccccccccccc',signalEpoch=t,readStart=t+.01,readEnd=t+.05,present=raw is not None,bytes=len(raw) if raw else 0,sha256=c.sha(raw) if raw else None)
            for stage,t,raw in zip(o.STAGES,[97,176,192],[None,normal,final])]
def test_log(snapshots,ui):
    enc=lambda x:c.canonical(x).decode()
    d={'source_sha256':c.DECODER,'toolchain_sha256':'a'*64,'binary_sha256':'b'*64}
    obs=lambda i:'B08_OBSERVED '+snapshots[i]['stage']+' '+c.sha(c.canonical(snapshots[i]))
    lines=['B08_CAPTURE_EXPERIMENT '+c.EXPERIMENT+' '+c.GENERATED,'D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_OK '+enc(d),'B08_CREATED {}','B08_GENERATED {}','B08_BOOT {}','B08_CAPTURE_CASE '+c.CASE,'B08_CAPTURE_ARM '+c.CLIPS[0]+' start 97',obs(0)]
    rows=ui.splitlines();at=rows.index('B08_QUIET 开启 179')
    lines+=rows[:at]+['B08_CAPTURE_ARM '+c.CLIPS[0]+' end 176',obs(1),'B08_CAPTURE_ARM '+c.CLIPS[1]+' start 178']+rows[at:]+['B08_CAPTURE_ARM '+c.CLIPS[1]+' end 192',obs(2),'B08_BUILD_UNCHANGED '+('c'*64),'D09 PREFLIGHT_DECODER_EXECUTED '+enc(d),'B08_CLEANUP {}']
    return '\n'.join(lines)+'\n'
class Offline(unittest.TestCase):
    def test_exact_transforms_and_no_fake_gesture(self):
        raw=(REPO/c.DRAFT/'B08LandingImpactUITests.swift').read_bytes();out=c.generate(raw)
        self.assertEqual(c.sha(out),c.GENERATED);self.assertEqual(c.sha(c.record_source((REPO/'ci/record_shelf76.py').read_bytes())),c.RECORDER);self.assertEqual(c.sha(c.decode_source((REPO/'ci/phone_decode.swift').read_bytes())),c.DECODER)
        self.assertEqual(out.count(b'try signal(folder,'),4);self.assertEqual(out.count(b'B08_CAPTURE_CASE'),1)
        reverse=out.decode().replace(c.SIGNAL,'').replace('        let folder = try captureFolder()\n        print("B08_CAPTURE_CASE", "'+c.CASE+'")\n','')
        for c0 in c.CLIPS:
            for phase in ('start','end'):reverse=reverse.replace(f'        try signal(folder, "{c0}", "{phase}")\n','')
        self.assertEqual(reverse.encode(),raw);self.assertNotIn(b'UserDefaults',out)
    def test_actual_stage_order_negatives(self):
        normal,final,ui=fixture();raw=test_log(observations(normal,final),ui);m=c.marks(raw);self.assertEqual([n for k,n,_,_ in m['stages'] if k=='begin'],list(c.STAGES))
        for bad in (raw.replace('B08_UI end cancel 1 115\n',''),raw.replace('B08_CAPTURE_ARM 02-quiet-turn start 178','B08_CAPTURE_ARM 02-quiet-turn start 174'),raw.replace('B08_QUIET 开启 179','B08_QUIET 关闭 179'),raw+'B08_CLEANUP {}\n',raw.replace(c.CASE,'wrong'),raw.replace(c.DECODER,'f'*64,1),raw.replace('B08_GENERATED {}\n','')):
            with self.assertRaises(ValueError):c.marks(bad)
    def test_passive_observation_prefix_and_identity(self):
        normal,final,ui=fixture();v=observations(normal,final)
        self.assertTrue(o.verify(v,UID,normal,final)['appendOnlyObserved'])
        for field,bad in [('present',1),('bytes',0),('sha256','0'*64),('containerUUID','dddddddd-dddd-dddd-dddd-dddddddddddd'),('readEnd',200)]:
            x=copy.deepcopy(v);x[1][field]=bad
            with self.assertRaises(ValueError):o.verify(x,UID,normal,final)
        altered=normal.replace(b'"quiet":false',b'"quiet":true',1)
        with self.assertRaises(ValueError):o.verify(observations(altered,final),UID,altered,final)
        with self.assertRaises(ValueError):o.verify(observations(final,normal),UID,final,normal)
    def test_mock_exact_native_read_only_path(self):
        normal,final,_=fixture()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()/UID/'data';app=root/'Containers/Data/Application/CCCCCCCC-CCCC-CCCC-CCCC-CCCCCCCCCCCC';tmp=app/'tmp';tmp.mkdir(parents=True)
            file=tmp/'b08-impact.jsonl';signal=Path(td).resolve()/'signal'
            def fresh():signal.write_text(str(time.time()));return signal
            with patch.object(o.sp,'check_output',return_value=str(app)+'\n') as cmd:
                row,raw=o.capture(root,UID,'initial',fresh());self.assertIsNone(raw);self.assertFalse(row['present']);self.assertFalse(file.exists())
                self.assertEqual(cmd.call_args.args[0],['xcrun','simctl','get_app_container',UID,'com.jin.duoreader','data']);self.assertEqual(cmd.call_args.kwargs['timeout'],8)
                file.write_bytes(normal)
                row,raw=o.capture(root,UID,'normal',fresh());self.assertEqual(raw,normal);self.assertEqual(file.read_bytes(),normal)
                with self.assertRaises(ValueError):o.capture(root,UID,'initial',fresh())
                file.write_bytes(final);row,raw=o.capture(root,UID,'final',fresh());self.assertEqual(raw,final)
                file.rename(tmp/'other.jsonl');file.symlink_to(tmp/'other.jsonl')
                with self.assertRaises(ValueError):o.capture(root,UID,'final',fresh())
            with patch.object(o.sp,'check_output',return_value=str(root)+'\n'):
                with self.assertRaises(ValueError):o.capture(root,UID,'initial',fresh())
    def test_exact_compiler_record_negative(self):
        ff=c.module(REPO,'ci/strict-swift-filelist-draft/filelist.py')
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();inter=root/'build';changed={'DuoReader/SpreadReader.swift','DuoReader/ReadingWindow.swift',c.FIXTURE}
            for target,prefix in ff.TARGETS:
                folder=inter/(target+'.build/Objects-normal/arm64');folder.mkdir(parents=True)
                required=[str(root/n).encode() for n in sorted(changed) if n.startswith(prefix)]
                (folder/'sources.SwiftFileList').write_bytes(b'\n'.join(required)+b'\n')
            self.assertEqual(ff.verify(root,changed,inter)['DuoReader']['required'],2)
            file=inter/'DuoReader.build/Objects-normal/arm64/sources.SwiftFileList';file.write_bytes(file.read_bytes().replace(b'ReadingWindow.swift',b'ReadingWindow.swift.disabled'))
            with self.assertRaises(RuntimeError):ff.verify(root,changed,inter)
    def test_shell_lifecycle_order(self):
        text=(HERE/'run.sh').read_text()
        self.assertLess(text.index('"$adapter" prepare'),text.index('mkdir -m 700 "$out"'));self.assertLess(text.index('decoder compile'),text.index('record_phone_layout.py create'));self.assertLess(text.index('decoder decode'),text.index('uid=$PHONE_UDID'));self.assertLess(text.index('cleanup "$uid"'),text.index('"$adapter" gate'))
        self.assertEqual(text.count('record_phone_layout.py create'),1);self.assertNotIn('ffmpeg',text);self.assertNotIn('simctl erase',text)
        for n in ('run.sh','seal.sh'):sp.run(['bash','-n',str(HERE/n)],check=True)
    def test_actual_source_prepare_and_failure_only(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True);sp.run(['git','-C',str(root),'checkout','-q','--detach',BASE],check=True)
            support=root/'ci/b08-native-runner-draft';support.mkdir()
            for f in HERE.iterdir():
                if f.is_file():shutil.copy(f,support/f.name)
            sp.run(['git','-C',str(root),'add','ci/b08-native-runner-draft'],check=True)
            sp.run(['git','-C',str(root),'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','Synthetic exact B08 runner'],check=True)
            ref=c.git(root,'rev-parse','HEAD').decode().strip();proof=root/c.OUT
            sp.run([sys.executable,'-I','-B','ci/b08-native-runner-draft/capture.py','prepare'],cwd=root,check=True,timeout=180)
            self.assertEqual(c.parse((proof/'source-manifest.json').read_bytes()),c.expected_source(root,ref));self.assertEqual(c.sha((root/c.FIXTURE).read_bytes()),c.GENERATED)
            c.verify_scope(root,ref,False)
            f=root/'DuoReader/ReadingWindow.swift';old=f.read_bytes();f.write_bytes(old+b'\n')
            with self.assertRaises(ValueError):c.verify_scope(root,ref,False)
            f.write_bytes(old);transport,_=r.transport(root,ref,True);self.assertEqual(transport.VERSION,r.VERSION);self.assertEqual(transport.ALLOWED,c.REQUIRED)
            (proof/'run.log').write_text('synthetic preparation failure only\n')
            out=io.BytesIO();transport.pack(proof,out,'fail',r.MODE,'123',ref);out.seek(0);self.assertEqual(transport.check_bundle(out,r.MODE,'123',ref),'fail')
            with self.assertRaises(ValueError):transport.pack(proof,io.BytesIO(),'pass',r.MODE,'123',ref)
            out.seek(0)
            with self.assertRaises(ValueError):transport.check_bundle(out,r.MODE,'124',ref)
    def test_synthetic_full_binding_and_correlated_span_negatives(self):
        spec=importlib.util.spec_from_file_location('synthetic_metadata_only',REPO/'ci/test_d09_original_gate.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        ref=c.git(REPO,'rev-parse','HEAD').decode().strip();normal,final,ui=fixture();snapshots=observations(normal,final)
        with tempfile.TemporaryDirectory() as td:
            proof=Path(td);screen='1'
            def put(n,v):(proof/n).write_bytes(c.canonical(v))
            def digest(n):return c.sha((proof/n).read_bytes())
            put('source-manifest.json',c.expected_source(REPO,ref));put('impact-observation.json',snapshots);(proof/'impact-normal.jsonl').write_bytes(normal);(proof/'impact-final.jsonl').write_bytes(final)
            generated={'plists':{'Config/Reader.plist':'d'*64,'Config/Share.plist':'e'*64},'pbxSHA256':'f'*64}
            build=dict(version='B08-BUILD-1',case=c.CASE,sourceSHA256=digest('source-manifest.json'),generated=generated,binaries={n:'a'*64 for n in ('com.jin.duoreader','com.jin.duoreader.uitests.xctrunner','com.jin.duoreader.uitests','com.jin.duoreader.share')},planSHA256='b'*64,swiftFileLists={'DuoReader':{'required':2,'matchingFileSHA256':['c'*64]},'DuoReaderUITests':{'required':1,'matchingFileSHA256':['c'*64]}});put('build-pins.json',build)
            (proof/'toolchain.txt').write_text('Xcode 27.3\nBuild version 27C47\n27.3\n');(proof/'displays.txt').write_text(m.MAP)
            put('phone.json',dict(udid=UID,runtime=RUNTIME,ios='27.3',model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',state='Booted',display=screen,pixels=[1206,2622],case=c.CASE))
            counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0);device=dict(deviceId=UID,deviceName='PhoneLayout',modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator')
            put('summary.json',dict(result='Passed',totalTestCount=1,startTime=96,finishTime=193,**counts,devicesAndConfigurations=[dict(device=device,**counts)]))
            put('native-tests.json',{'testNodes':[{'nodeType':'UI test bundle','name':'DuoReaderUITests','children':[{'nodeType':'Test Case','nodeIdentifier':c.CASE.split('/',1)[1]+'()','result':'Passed'}]}]})
            events=[];ptsrows=[]
            for clip,start,end in ((c.CLIPS[0],97,176),(c.CLIPS[1],178,192)):
                pts=[i/4 for i in range((end-start)*4+1)]
                movie=proof/(clip+'.mp4');m.make_fixture(movie,pts,[1206,2622]);ptsrows += [f'{clip} {i} {t}' for i,t in enumerate(pts)]+[f'DECODED {clip} {len(pts)} maxGap 0.25']
                for phase,epoch,fields in [('request',start+.1,dict(display=screen,codec='hevc',runner=start)),('ready',start+.4,{}),('released',start+.5,{}),('result',end+.1,dict(runner=end)),('stop',end+.8,dict(alive=True,exit=0,size=movie.stat().st_size)),('original',195,dict(sha256=digest(movie.name)))]:events.append(dict(clip=clip,phase=phase,epoch=epoch,**fields))
            (proof/'clips.jsonl').write_bytes(b'\n'.join(c.canonical(e) for e in events)+b'\n');(proof/'pts.txt').write_text('\n'.join(ptsrows)+'\n')
            ident=dict(uuid=UID.lower(),runtime=RUNTIME,experiment=c.EXPERIMENT);cleanup={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True};boot=dict(stage='boot-freshness',bootSteps=[dict(step=x,status='ok') for x in ('command','status','list','model','runtime','freshness')])
            log=test_log(snapshots,ui).replace('B08_CREATED {}','B08_CREATED '+c.canonical(ident).decode()).replace('B08_CLEANUP {}','B08_CLEANUP '+c.canonical(dict(ident,report=cleanup)).decode()).replace('B08_GENERATED {}','B08_GENERATED '+c.canonical(generated).decode()).replace('B08_BOOT {}','B08_BOOT '+c.canonical(boot).decode()).replace('B08_BUILD_UNCHANGED '+('c'*64),'B08_BUILD_UNCHANGED '+digest('build-pins.json')).replace('a'*64,digest('toolchain.txt'))
            (proof/'run.log').write_text(log);buf=io.StringIO()
            with contextlib.redirect_stdout(buf):bound=c.binding(REPO,proof,ref,complete=False)
            self.assertEqual(bound['feedbackIntent']['requests'],6);self.assertFalse(bound['physicalVibrationEvidence'])
            original=log+buf.getvalue();(proof/'run.log').write_text(original)
            self.assertEqual(c.binding(REPO,proof,ref,complete=True),bound)
            transport,_=r.transport(REPO,ref,False);packed=io.BytesIO();transport.pack(proof,packed,'pass',r.MODE,'123',ref);packed.seek(0);self.assertEqual(transport.check_bundle(packed,r.MODE,'123',ref),'pass')
            packed.seek(0)
            with self.assertRaises(ValueError):transport.check_bundle(packed,r.MODE,'124',ref)
            for bad in (original.replace('"cleanupConfirmed":true','"cleanupConfirmed":1'),original.replace('B08_OBSERVED normal ','B08_OBSERVED missing '),original.replace('"firstPTS":0.0','"firstPTS":0.5',1)):
                (proof/'run.log').write_text(bad)
                with self.assertRaises((ValueError,RuntimeError)):c.binding(REPO,proof,ref,complete=True)
            (proof/'run.log').write_text(original);(proof/'impact-final.jsonl').write_bytes(normal)
            with self.assertRaises(ValueError):c.binding(REPO,proof,ref,complete=True)
            (proof/'impact-final.jsonl').write_bytes(final)
            for bad_pts in ([0.,.25,.5],[2.+i/4 for i in range(317)]):
                movie=proof/(c.CLIPS[0]+'.mp4');m.make_fixture(movie,bad_pts,[1206,2622])
                for e in events:
                    if e['clip']==c.CLIPS[0] and e['phase']=='released':e['epoch']=175.5 if len(bad_pts)==3 else 97.5
                    elif e['clip']==c.CLIPS[0] and e['phase']=='stop':e['size']=movie.stat().st_size
                    elif e['clip']==c.CLIPS[0] and e['phase']=='original':e['sha256']=digest(movie.name)
                (proof/'clips.jsonl').write_bytes(b'\n'.join(c.canonical(e) for e in events)+b'\n')
                newer=[f'{c.CLIPS[0]} {i} {t}' for i,t in enumerate(bad_pts)]+[f'DECODED {c.CLIPS[0]} {len(bad_pts)} maxGap 0.25']+[x for x in ptsrows if c.CLIPS[1] in x]
                (proof/'pts.txt').write_text('\n'.join(newer)+'\n');(proof/'run.log').write_text(log);(proof/'checks.json').unlink()
                with self.assertRaisesRegex(ValueError,'original duration incompatible'):c.binding(REPO,proof,ref,complete=False)
    def test_existing_strict_original_gate(self):
        sp.run([sys.executable,'-B',str(REPO/'ci/test_d09_original_gate.py')],check=True,timeout=60,stdout=sp.DEVNULL)
if __name__=='__main__':unittest.main()
