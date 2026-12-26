"""Exact actual source prep + explicitly synthetic metadata/state negatives only."""
import contextlib,importlib.util,io,json,os,shutil,subprocess as sp,sys,tempfile,time,unittest
from unittest.mock import patch
from pathlib import Path
import capture as c
import category_state as state
import receipt as r
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
BASE=c.SOURCE_FREEZE
UID='AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA'
GROUP='BBBBBBBB-BBBB-BBBB-BBBB-BBBBBBBBBBBB'
RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
def rows():
    m=dict(groups=state.expected_groups(),volumes=[state.volume(1),state.volume(2)],automatic=True)
    saved=dict(m,groups=[state.group(GROUP,state.TITLE,state.WORDS)]+m['groups'])
    return [
        dict(stage=stage,udid=UID.lower(),containerUUID='cccccccc-cccc-cccc-cccc-cccccccccccc',
             fixtureUUID='dddddddd-dddd-dddd-dddd-dddddddddddd',signalEpoch=t,
             readStart=t+.01,readEnd=t+.05,manifest=state.encode(state.canon(manifest)),
             sources={n:state.encode(state.SOURCE) for n in ('sample1.txt','sample2.txt')})
        for stage,t,manifest in zip(state.STATES,[100,110,116,126],[m,m,saved,saved])]
def test_log(snapshots):
    enc=lambda x:c.canonical(x).decode()
    d={'source_sha256':c.DECODER,'toolchain_sha256':'a'*64,'binary_sha256':'b'*64}
    obs=lambda i:'D05_STATE_OBSERVED '+snapshots[i]['stage']+' '+c.sha(c.canonical(snapshots[i]))
    lines=['D05_CAPTURE_EXPERIMENT '+c.EXPERIMENT+' '+c.GENERATED,'D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_OK '+enc(d),'D05_CREATED {}','D05_GENERATED {}','D05_BOOT {}','D05_CAPTURE_CASE '+c.CASE,'D05_CAPTURE_ARM '+c.CLIPS[0]+' start 100',obs(0)]
    lines += [f'D05_UI_STAGE {s} {101+i*2}' for i,s in enumerate(c.STAGES[:4])]
    lines += ['D05_CAPTURE_ARM '+c.CLIPS[0]+' end 110',obs(1),'D05_CAPTURE_ARM '+c.CLIPS[1]+' start 112','D05_UI_CREATED_ID '+GROUP,'D05_UI_STAGE '+c.STAGES[4]+' 115','D05_CAPTURE_ARM '+c.CLIPS[1]+' saved 116',obs(2)]
    lines += [f'D05_UI_STAGE {s} {119+i*2}' for i,s in enumerate(c.STAGES[5:])]
    lines += ['D05_CAPTURE_ARM '+c.CLIPS[1]+' end 126',obs(3),'D05_BUILD_UNCHANGED '+('c'*64),'D09 PREFLIGHT_DECODER_EXECUTED '+enc(d),'D05_CLEANUP {}']
    return '\n'.join(lines)+'\n'
class Offline(unittest.TestCase):
    def test_exact_transforms_no_state_mutation_in_ui(self):
        raw=(REPO/c.DRAFT/'D05CategoryDraftUITests.swift').read_bytes();out=c.generate(raw)
        self.assertEqual(c.sha(out),c.GENERATED);self.assertEqual(c.sha(c.record_source((REPO/'ci/record_shelf76.py').read_bytes())),c.RECORDER);self.assertEqual(c.sha(c.decode_source((REPO/'ci/phone_decode.swift').read_bytes())),c.DECODER)
        self.assertEqual(out.count(b'try signal(folder,'),5);self.assertEqual(out.count(b'D05_CAPTURE_CASE'),1);self.assertEqual(out.count(b'D05_UI_CREATED_ID'),1)
        reverse=out.decode().replace(c.SIGNAL,'').replace('        let folder = try captureFolder()\n        print("D05_CAPTURE_CASE", "'+c.CASE+'")\n','').replace('        try signal(folder, "01-invalid-cancel", "start")\n','').replace('        try signal(folder, "01-invalid-cancel", "end")\n        try signal(folder, "02-confirm-duplicate", "start")\n','').replace('        print("D05_UI_CREATED_ID", uuid)\n','').replace('        try signal(folder, "02-confirm-duplicate", "saved")\n','').replace('        try signal(folder, "02-confirm-duplicate", "end")\n','')
        self.assertEqual(reverse.encode(),raw)
        self.assertNotIn(b'CollectionStore()',out);self.assertNotIn(b'UserDefaults',out)
    def test_actual_mark_order_and_negatives(self):
        raw=test_log(rows());self.assertEqual([s for s,_ in c.marks(raw)['stages']],list(c.STAGES))
        for bad in (raw.replace('D05_UI_STAGE invalid-long 103\n',''),raw.replace('D05_UI_STAGE invalid-long 103','D05_UI_STAGE invalid-long 100'),raw.replace('D05_CAPTURE_ARM '+c.CLIPS[1]+' saved 116','D05_CAPTURE_ARM '+c.CLIPS[1]+' end 116'),raw+'D05_CLEANUP {}\n',raw.replace(c.CASE,'wrong'),raw.replace(c.DECODER,'f'*64,1),raw.replace('D05_GENERATED {}\n',''),raw.replace('D05_UI_CREATED_ID '+GROUP,'D05_UI_CREATED_ID wrong')):
            with self.subTest(bad=bad[-60:]),self.assertRaises(ValueError):c.marks(bad)
    def test_read_only_state_exact_manifest_and_source(self):
        v=rows();self.assertTrue(state.verify(v,UID,GROUP)['cancelByteIdentical'])
        for stage,change in (
            (0,lambda m:m['groups'][0].update(name='changed')),
            (1,lambda m:m.update(automatic=1)),
            (2,lambda m:m['volumes'][0].update(group='orbit-d14')),
            (3,lambda m:m['groups'][0]['words'].append('wrong')),
            (3,lambda m:m['volumes'][0].update(manual=1)),
            (3,lambda m:m.update(removed=[{'book':'unexpected'}]))):
            v=rows();m=state.parse(state.decode(v[stage]['manifest'],16384));change(m);v[stage]['manifest']=state.encode(state.canon(m))
            with self.assertRaises(ValueError):state.verify(v,UID,GROUP)
        v=rows();v[1]['manifest']=state.encode(json.dumps(state.parse(state.decode(v[1]['manifest'],16384)),ensure_ascii=False).encode())
        with self.assertRaises(ValueError):state.verify(v,UID,GROUP)
        v=rows();v[1]['sources']['sample1.txt']=state.encode(b'wrong')
        with self.assertRaises(ValueError):state.verify(v,UID,GROUP)
        v=rows();v[2]['fixtureUUID']='eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee'
        with self.assertRaises(ValueError):state.verify(v,UID,GROUP)
        with self.assertRaises(ValueError):state.verify(rows(),UID,'eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee')
        v=rows();v[2]['readEnd']=v[3]['signalEpoch']
        with self.assertRaises(ValueError):state.verify(v,UID,GROUP)
    def test_mock_live_state_path_read_only_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()/UID/'data';app=root/'Containers/Data/Application/CCCCCCCC-CCCC-CCCC-CCCC-CCCCCCCCCCCC'
            folder=app/'tmp/FiveRacks-DDDDDDDD-DDDD-DDDD-DDDD-DDDDDDDDDDDD';folder.mkdir(parents=True)
            manifest=state.decode(rows()[0]['manifest'],16384);(folder/'index.json').write_bytes(manifest)
            for n in ('sample1.txt','sample2.txt'):(folder/n).write_bytes(state.SOURCE)
            signal=Path(td).resolve()/'signal';signal.write_text(str(time.time()))
            with patch.object(state.sp,'check_output',return_value=str(app)+'\n') as command:
                actual=state.capture(root,UID,'initial',signal)
                self.assertEqual(state.decode(actual['manifest'],16384),manifest)
                self.assertEqual(command.call_args.args[0],['xcrun','simctl','get_app_container',UID,'com.jin.duoreader','data'])
                self.assertEqual(command.call_args.kwargs['timeout'],8)
                self.assertEqual((folder/'index.json').read_bytes(),manifest)
                other=folder.parent/'FiveRacks-EEEEEEEE-EEEE-EEEE-EEEE-EEEEEEEEEEEE';other.mkdir()
                with self.assertRaises(ValueError):state.capture(root,UID,'initial',signal)
                other.rmdir()
                (folder/'sample1.txt').unlink();(folder/'sample1.txt').symlink_to(folder/'sample2.txt')
                with self.assertRaises(ValueError):state.capture(root,UID,'initial',signal)
            with patch.object(state.sp,'check_output',return_value=str(root)+'\n'):
                with self.assertRaises(ValueError):state.capture(root,UID,'initial',signal)
    def test_exact_compiler_record_negative(self):
        f=c.module(REPO,'ci/strict-swift-filelist-draft/filelist.py')
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();inter=root/'build';changed={'DuoReader/GroupEditor.swift','DuoReader/GroupDraftPolicy.swift',c.FIXTURE}
            for target,prefix in f.TARGETS:
                folder=inter/(target+'.build/Objects-normal/arm64');folder.mkdir(parents=True)
                required=[str(root/n).encode() for n in sorted(changed) if n.startswith(prefix)]
                (folder/'sources.SwiftFileList').write_bytes(b'\n'.join(required)+b'\n')
            self.assertEqual(f.verify(root,changed,inter)['DuoReader']['required'],2)
            file=inter/'DuoReader.build/Objects-normal/arm64/sources.SwiftFileList';file.write_bytes(file.read_bytes().replace(b'GroupDraftPolicy.swift',b'GroupDraftPolicy.swift.disabled'))
            with self.assertRaises(RuntimeError):f.verify(root,changed,inter)
    def test_shell_lifecycle_order(self):
        text=(HERE/'run.sh').read_text();self.assertLess(text.index('"$adapter" prepare'),text.index('mkdir -m 700 "$out"'));self.assertLess(text.index('decoder compile'),text.index('record_phone_layout.py create'));self.assertLess(text.index('decoder decode'),text.index('uid=$PHONE_UDID'));self.assertLess(text.index('cleanup "$uid"'),text.index('"$adapter" gate'))
        self.assertEqual(text.count('record_phone_layout.py create'),1);self.assertIn('"xcresulttool","get","test-results","tests"',text)
        self.assertNotIn('ffmpeg',text);self.assertNotIn('simctl erase',text)
        for n in ('run.sh','seal.sh'):sp.run(['bash','-n',str(HERE/n)],check=True)
    def test_actual_source_prepare_and_transport_failure_only(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True);sp.run(['git','-C',str(root),'checkout','-q','--detach',BASE],check=True)
            support=root/'ci/d05-native-runner-v2-draft';support.mkdir()
            for f in HERE.iterdir():
                if f.is_file():shutil.copy(f,support/f.name)
            sp.run(['git','-C',str(root),'add','ci/d05-native-runner-v2-draft'],check=True)
            sp.run(['git','-C',str(root),'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','Synthetic exact D05 runner'],check=True)
            ref=c.git(root,'rev-parse','HEAD').decode().strip();proof=root/c.OUT
            sp.run([sys.executable,'-I','-B','ci/d05-native-runner-v2-draft/capture.py','prepare'],cwd=root,check=True,timeout=180)
            self.assertEqual(c.parse((proof/'source-manifest.json').read_bytes()),c.expected_source(root,ref));self.assertEqual(c.sha((root/c.FIXTURE).read_bytes()),c.GENERATED)
            c.verify_scope(root,ref,False)
            f=root/'DuoReader/CollectionStore.swift';old=f.read_bytes();f.write_bytes(old+b'\n')
            with self.assertRaises(ValueError):c.verify_scope(root,ref,False)
            f.write_bytes(old)
            transport,_=r.transport(root,ref,True)
            self.assertEqual(transport.VERSION,r.VERSION);self.assertEqual(transport.ALLOWED,c.REQUIRED)
            (proof/'run.log').write_text('synthetic preparation failure only\n')
            out=io.BytesIO();transport.pack(proof,out,'fail',r.MODE,'123',ref);out.seek(0);self.assertEqual(transport.check_bundle(out,r.MODE,'123',ref),'fail')
            with self.assertRaises(ValueError):transport.pack(proof,io.BytesIO(),'pass',r.MODE,'123',ref)
            out.seek(0)
            with self.assertRaises(ValueError):transport.check_bundle(out,r.MODE,'124',ref)
    def test_synthetic_full_binding_replay_not_native(self):
        spec=importlib.util.spec_from_file_location('synthetic_metadata_only',REPO/'ci/test_d09_original_gate.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        # REPO is a separately committed source + runner checkout, not live device.
        ref=c.git(REPO,'rev-parse','HEAD').decode().strip()
        snapshots=rows()
        with tempfile.TemporaryDirectory() as td:
            proof=Path(td);screen='1'
            def put(n,v): (proof/n).write_bytes(c.canonical(v))
            def digest(n):return c.sha((proof/n).read_bytes())
            put('source-manifest.json',c.expected_source(REPO,ref));put('category-state.json',snapshots)
            generated={'plists':{'Config/Reader.plist':'d'*64,'Config/Share.plist':'e'*64},'pbxSHA256':'f'*64}
            build=dict(version='D05-BUILD-2',case=c.CASE,sourceSHA256=digest('source-manifest.json'),generated=generated,binaries={n:'a'*64 for n in ('com.jin.duoreader','com.jin.duoreader.uitests.xctrunner','com.jin.duoreader.uitests','com.jin.duoreader.share')},planSHA256='b'*64,swiftFileLists={'DuoReader':{'required':2,'matchingFileSHA256':['c'*64]},'DuoReaderUITests':{'required':1,'matchingFileSHA256':['c'*64]}});put('build-pins.json',build)
            (proof/'toolchain.txt').write_text('Xcode 27.3\nBuild version 27C47\n27.3\n');(proof/'displays.txt').write_text(m.MAP)
            put('phone.json',dict(udid=UID,runtime=RUNTIME,ios='27.3',model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',state='Booted',display=screen,pixels=[1206,2622],case=c.CASE))
            counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0);device=dict(deviceId=UID,deviceName='PhoneLayout',modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator')
            put('summary.json',dict(result='Passed',totalTestCount=1,startTime=99,finishTime=128,**counts,devicesAndConfigurations=[dict(device=device,**counts)]))
            put('native-tests.json',{'testNodes':[{'nodeType':'UI test bundle','name':'DuoReaderUITests','children':[{'nodeType':'Test Case','nodeIdentifier':c.CASE.split('/',1)[1]+'()','result':'Passed'}]}]})
            events=[];ptsrows=[]
            for clip,start,end in ((c.CLIPS[0],100,110),(c.CLIPS[1],112,126)):
                pts=[i/4 for i in range((end-start)*4+1)]
                movie=proof/(clip+'.mp4');m.make_fixture(movie,pts,[1206,2622]);ptsrows += [f'{clip} {i} {t}' for i,t in enumerate(pts)]+[f'DECODED {clip} {len(pts)} maxGap 0.25']
                for phase,epoch,fields in [('request',start+.1,dict(display=screen,codec='hevc',runner=start)),('ready',start+.4,{}),('released',start+.5,{}),('result',end+.1,dict(runner=end)),('stop',end+.9,dict(alive=True,exit=0,size=movie.stat().st_size)),('original',130,dict(sha256=digest(movie.name)))]:events.append(dict(clip=clip,phase=phase,epoch=epoch,**fields))
            (proof/'clips.jsonl').write_bytes(b'\n'.join(c.canonical(e) for e in events)+b'\n');(proof/'pts.txt').write_text('\n'.join(ptsrows)+'\n')
            ident=dict(uuid=UID.lower(),runtime=RUNTIME,experiment=c.EXPERIMENT);cleanup={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True};boot=dict(stage='boot-freshness',bootSteps=[dict(step=x,status='ok') for x in ('command','status','list','model','runtime','freshness')])
            log=test_log(snapshots).replace('D05_CREATED {}','D05_CREATED '+c.canonical(ident).decode()).replace('D05_CLEANUP {}','D05_CLEANUP '+c.canonical(dict(ident,report=cleanup)).decode()).replace('D05_GENERATED {}','D05_GENERATED '+c.canonical(generated).decode()).replace('D05_BOOT {}','D05_BOOT '+c.canonical(boot).decode()).replace('D05_BUILD_UNCHANGED '+('c'*64),'D05_BUILD_UNCHANGED '+digest('build-pins.json')).replace('a'*64,digest('toolchain.txt'))
            (proof/'run.log').write_text(log);receiver=io.StringIO()
            with contextlib.redirect_stdout(receiver):bound=c.binding(REPO,proof,ref,complete=False)
            self.assertTrue(bound['categoryState']['cancelByteIdentical']);self.assertEqual(bound['nativeTest'],c.CASE.split('/',1)[1]+'()')
            original=log+receiver.getvalue();(proof/'run.log').write_text(original)
            self.assertEqual(c.binding(REPO,proof,ref,complete=True),bound)
            for bad in (original.replace('D05_UI_STAGE duplicate-case 119','D05_UI_STAGE duplicate-case 112.3'),original.replace('"cleanupConfirmed":true','"cleanupConfirmed":1'),original.replace(GROUP,'EEEEEEEE-EEEE-EEEE-EEEE-EEEEEEEEEEEE'),original.replace('D05_STATE_OBSERVED saved ','D05_STATE_BAD saved ')):
                (proof/'run.log').write_text(bad)
                with self.assertRaises((ValueError,RuntimeError)):c.binding(REPO,proof,ref,complete=True)
            (proof/'run.log').write_text(original)
            (proof/'category-state.json').write_bytes(c.canonical(rows()[:-1]))
            with self.assertRaises(ValueError):c.binding(REPO,proof,ref,complete=True)
            put('category-state.json',snapshots)
            (proof/'run.log').write_text(original.replace('"firstPTS":0.0','"firstPTS":0.5',1))
            with self.assertRaises(ValueError):c.binding(REPO,proof,ref,complete=True)
            (proof/'run.log').write_text(original)
            (proof/'alternate.mov').write_bytes(b'not approved')
            with self.assertRaises(ValueError):c.binding(REPO,proof,ref,complete=True)
            (proof/'alternate.mov').unlink()
            # Complete coherent synthetic tables of too-short or shifted start
            # still satisfy old sample equality; independent span must reject.
            for bad_pts in ([0.,.25,.5],[2.+i/4 for i in range(41)]):
                movie=proof/(c.CLIPS[0]+'.mp4');m.make_fixture(movie,bad_pts,[1206,2622])
                for e in events:
                    if e['clip']==c.CLIPS[0] and e['phase']=='released':e['epoch']=109.5 if len(bad_pts)==3 else 100.5
                    elif e['clip']==c.CLIPS[0] and e['phase']=='stop':e['size']=movie.stat().st_size
                    elif e['clip']==c.CLIPS[0] and e['phase']=='original':e['sha256']=digest(movie.name)
                (proof/'clips.jsonl').write_bytes(b'\n'.join(c.canonical(e) for e in events)+b'\n')
                newer=[f'{c.CLIPS[0]} {i} {t}' for i,t in enumerate(bad_pts)]+[f'DECODED {c.CLIPS[0]} {len(bad_pts)} maxGap 0.25']
                newer += [x for x in ptsrows if c.CLIPS[1] in x]
                (proof/'pts.txt').write_text('\n'.join(newer)+'\n')
                (proof/'run.log').write_text(log)
                (proof/'checks.json').unlink()
                with self.assertRaisesRegex(ValueError,'original duration incompatible'):c.binding(REPO,proof,ref,complete=False)

    def test_historical_strict_original_gate_unchanged(self):
        sp.run([sys.executable,'-B',str(REPO/'ci/test_d09_original_gate.py')],check=True,timeout=60,stdout=sp.DEVNULL)
if __name__=='__main__':unittest.main()
