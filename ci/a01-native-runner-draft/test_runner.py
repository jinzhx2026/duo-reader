"""Actual isolated source prep and synthetic orientation/LCD/sample/receipt tests only."""
import contextlib,copy,importlib.util,io,json,os,re,shutil,struct,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import capture as c
import fixture as f
import observation as o
import orientation as ori
import receipt as r
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent;UID='AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA';RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
spec=importlib.util.spec_from_file_location('metadata_only',REPO/'ci/test_d09_original_gate.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
raw=m.gate.raw_table
def geom():
    path=REPO/c.DRAFT/'test_native.py';oldv=sys.argv;oldp=sys.path[:]
    try:
        sys.argv=[str(path),str(REPO),c.SOURCE_FREEZE];sys.path.insert(0,str(path.parent))
        spec=importlib.util.spec_from_file_location('synthetic_a01_observer_fixture',path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        return mod.fixture()
    finally:sys.argv=oldv;sys.path[:]=oldp
def movie(path,pts,encoded,matrix,track_size=None,codec=b'hvc1',version=0):
    m.make_fixture(path,pts,encoded,codec)
    data=path.read_bytes();a,b,c0,d,x,y=matrix
    base=bytearray(52 if version==1 else 40);base[0]=version
    arr=[round(v*65536) for v in (a,b,c0,d,x,y)]
    tkhd=m.box(b'tkhd',bytes(base)+struct.pack('>9i2I',arr[0],arr[1],0,arr[2],arr[3],0,arr[4],arr[5],1<<30,*[v*65536 for v in (track_size or encoded)]))
    offset=data.index(b'moov')-4;trak=data.index(b'trak',offset)-4
    payload=data[trak+8:]
    path.write_bytes(data[:offset]+m.box(b'moov',m.box(b'trak',tkhd+payload)))
def fixed_map(pixels):
    return m.MAP.replace('1206, 2622',f'{pixels[0]}, {pixels[1]}')
def observations(rows,key):
    data=[dict(row,key=key) if row['key'].startswith('owned.') else row for row in rows]
    rawgeo=b'\n'.join(c.canonical(e) for e in data)+b'\n';snapshots=[]
    for i,clip in enumerate(c.CLIPS):
        t=100+i*10;pixels=list(ori.LANDSCAPE if i==2 else ori.PORTRAIT)
        for phase,stamp in [('start',t-2),('end',t+5.2)]:
            # Actual geometry has already settled before request/ACK; synthetic
            # source fixture rows are moved just before start to match that.
            limit=t if phase=='start' else t+5.2
            prefix=b'\n'.join(c.canonical(e) for e in data if e['epoch']<=limit)+b'\n'
            snapshots.append(dict(clip=clip,phase=phase,udid=UID.lower(),containerUUID='cccccccc-cccc-cccc-cccc-cccccccccccc',pid=1001,signalEpoch=stamp,readStart=stamp+.01,readEnd=stamp+.05,mapping=fixed_map(pixels),display='1',label='LCD',pixels=pixels,bytes=len(prefix),sha256=c.sha(prefix)))
    return data,rawgeo,snapshots
def source_fixture(proof):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);(root/'DuoReader').mkdir()
        env=dict(os.environ);env.pop('PASSAGE_EPUB',None)
        sp.run([sys.executable,'-B',str(REPO/'ci/import_fixture.py'),'--replay-number','2908'],cwd=root,env=env,check=True,stdout=sp.DEVNULL)
        raw_inputs=[(root/'DuoReader'/n).read_bytes() for n in f.NAMES]
    fi=f.inspect(*raw_inputs)
    for name,b,target in zip(f.NAMES,raw_inputs,('archive.txt','archive.epub')):
        (proof/name).write_bytes(b);(proof/target).write_bytes(b)
    (proof/'fixture-input.json').write_bytes(c.canonical(fi))
    rows=[dict(id=c.sha(b),title='远方的钟声' if n.endswith('epub') else 'ImportProof',file=c.sha(b)+Path(n).suffix,source=None) for n,b in zip(f.NAMES,raw_inputs)]
    (proof/'archive-index.json').write_bytes(c.canonical(dict(volumes=rows)))
    return fi,f.replay_archive(proof)
class Tests(unittest.TestCase):
    def test_actual_source_and_fixture_preparation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True)
            sp.run(['git','-C',str(root),'checkout','-q','--detach',c.SOURCE_FREEZE],check=True)
            folder=root/'ci/a01-native-runner-draft';folder.mkdir()
            for n in HERE.iterdir():
                if n.is_file():shutil.copy(n,folder/n.name)
            sp.run(['git','-C',str(root),'add','ci/a01-native-runner-draft'],check=True)
            sp.run(['git','-C',str(root),'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','Synthetic exact A01 runner'],check=True)
            ref=c.git(root,'rev-parse','HEAD').decode().strip();proof=root/c.OUT
            sp.run([sys.executable,'-I','-B','ci/a01-native-runner-draft/capture.py','prepare'],cwd=root,check=True,timeout=180)
            self.assertEqual(c.parse((proof/'source-manifest.json').read_bytes()),c.expected_source(root,ref))
            self.assertEqual(c.sha((root/c.FIXTURE).read_bytes()),c.GENERATED)
            c.verify_scope(root,ref,False)
            self.assertEqual(c.sha(c.record_source((REPO/'ci/record_shelf76.py').read_bytes())),c.RECORDER)
            self.assertEqual(c.sha(c.decode_source((REPO/'ci/phone_decode.swift').read_bytes())),c.DECODER)
            sp.run([sys.executable,'-I','-B','ci/a01-native-runner-draft/capture.py','fixture'],cwd=root,check=True,timeout=60)
            c.verify_scope(root,ref,False,True)
            path=root/'DuoReader/ImportProof.txt';prior=path.read_bytes();path.write_bytes(prior+b'changed')
            with self.assertRaises(ValueError):c.verify_scope(root,ref,False,True)
            path.write_bytes(prior)
            transport,_=r.transport(root,ref,True);self.assertEqual(transport.ALLOWED,c.REQUIRED)
            (proof/'run.log').write_text('synthetic preparation failure only\n')
            out=io.BytesIO();transport.pack(proof,out,'fail',r.MODE,'123',ref);out.seek(0);self.assertEqual(transport.check_bundle(out,r.MODE,'123',ref),'fail')
            with self.assertRaises(ValueError):transport.pack(proof,io.BytesIO(),'pass',r.MODE,'123',ref)
    def test_exact_real_stage_boundaries_and_shell(self):
        source=(REPO/c.DRAFT/'A01StandardPaperUITests.swift').read_bytes();generated=c.generate(source).decode()
        self.assertEqual(generated.count('try signal(folder, clip,'),2)
        self.assertLess(generated.index('try signal(folder, clip, "start")'),generated.index('print("A01_BEGIN"'))
        self.assertLess(generated.index('print("A01_END"'),generated.index('try signal(folder, clip, "end")'))
        body=generated[generated.index('private func capture('):generated.index('private func captureFolder()')]
        self.assertNotIn('orientation =',body);self.assertEqual(body.count('XCTAssertEqual(XCUIDevice.shared.orientation,'),2)
        for clip in c.CLIPS:self.assertEqual(generated.count('"'+clip+'"'),1)
        for n in ('run.sh','seal.sh'):sp.run(['bash','-n',str(HERE/n)],check=True)
        run=(HERE/'run.sh').read_text();self.assertLess(run.index('decoder compile'),run.index('"$adapter" fixture'));self.assertLess(run.index('"$adapter" fixture'),run.index('record_phone_layout.py create'))
        self.assertEqual(run.count('record_phone_layout.py create'),1);self.assertNotIn('ffmpeg',run)
    def test_strict_native_rotation_matrix_and_samples(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'a.mp4';pts=[0.,.25,.5];identity=[1,0,0,1,0,0];rotate=[0,1,-1,0,2622,0]
            for encoded,matrix,landscape,version in [(ori.PORTRAIT,identity,False,0),(ori.LANDSCAPE,identity,True,0),(ori.PORTRAIT,rotate,True,1),(ori.PORTRAIT,[0,-1,1,0,0,1206],True,0)]:
                movie(path,pts,encoded,matrix,version=version)
                value=ori.verify(path,pts,dict(encoded=list(encoded),matrix=matrix),ori.PORTRAIT,landscape,raw)
                self.assertEqual(value['presentationPixels'],list(ori.LANDSCAPE if landscape else ori.PORTRAIT))
            for encoded,matrix,landscape in [(ori.PORTRAIT,identity,True),(ori.PORTRAIT,[0,1,-1,0,0,0],True),(ori.LANDSCAPE,[1,0,0,1,20,0],True),(ori.PORTRAIT,rotate,False)]:
                movie(path,pts,encoded,matrix)
                with self.assertRaises(ValueError):ori.verify(path,pts,dict(encoded=list(encoded),matrix=matrix),ori.PORTRAIT,landscape,raw)
            movie(path,pts,ori.PORTRAIT,rotate)
            with self.assertRaises(ValueError):ori.verify(path,pts,dict(encoded=list(ori.PORTRAIT),matrix=identity),ori.PORTRAIT,True,raw)
            movie(path,[0,.25,.25],ori.PORTRAIT,rotate)
            with self.assertRaisesRegex(RuntimeError,'duplicate original'):ori.verify(path,pts,dict(encoded=list(ori.PORTRAIT),matrix=rotate),ori.PORTRAIT,True,raw)
            movie(path,pts,ori.PORTRAIT,rotate)
            with self.assertRaises(RuntimeError):ori.verify(path,pts[:2],dict(encoded=list(ori.PORTRAIT),matrix=rotate),ori.PORTRAIT,True,raw)
    def test_geometry_append_only_mapping_negatives(self):
        rows,_=geom()
        for row in rows:row['epoch']-=3
        data,geo,views=observations(rows,'owned.'+'a'*64)
        self.assertTrue(o.verify(views,geo,UID,'1','LCD',c.CLIPS,ori)['sameLCD'])
        for index,key,bad in [(1,'pid',2),(1,'pixels',[2622,1206]),(1,'mapping',fixed_map(ori.LANDSCAPE)),(3,'sha256','0'*64),(5,'bytes',0),(1,'containerUUID','dddddddd-dddd-dddd-dddd-dddddddddddd'),(1,'readEnd',1000)]:
            badviews=copy.deepcopy(views);badviews[index][key]=bad
            with self.assertRaises(ValueError):o.verify(badviews,geo,UID,'1','LCD',c.CLIPS,ori)
    def test_full_synthetic_binding_and_receipt(self):
        ref=c.git(REPO,'rev-parse','HEAD').decode().strip()
        with tempfile.TemporaryDirectory() as td:
            proof=Path(td);fi,archive=source_fixture(proof);rows,ui=geom()
            for row in rows:row['epoch']-=3
            data,geo,views=observations(rows,archive['epubKey'])
            def put(n,v):(proof/n).write_bytes(c.canonical(v))
            def digest(n):return c.sha((proof/n).read_bytes())
            put('source-manifest.json',c.expected_source(REPO,ref));put('geometry-observation.json',views);(proof/'geometry.jsonl').write_bytes(geo)
            generated={'plists':{'Config/Reader.plist':'d'*64,'Config/Share.plist':'e'*64},'pbxSHA256':'f'*64,'fixtureInputs':fi}
            build=dict(version='A01-BUILD-1',case=c.CASE,sourceSHA256=digest('source-manifest.json'),generated=generated,binaries={n:'a'*64 for n in ('com.jin.duoreader','com.jin.duoreader.uitests.xctrunner','com.jin.duoreader.uitests','com.jin.duoreader.share')},planSHA256='b'*64,swiftFileLists={'DuoReader':{'required':3,'matchingFileSHA256':['c'*64]},'DuoReaderUITests':{'required':1,'matchingFileSHA256':['c'*64]}});put('build-pins.json',build)
            (proof/'toolchain.txt').write_text('Xcode 27.3\nBuild version 27C47\n27.3\n');(proof/'displays.txt').write_text(m.MAP)
            put('phone.json',dict(udid=UID,runtime=RUNTIME,ios='27.3',model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',state='Booted',display='1',pixels=[1206,2622],case=c.CASE))
            counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0);device=dict(deviceId=UID,deviceName='PhoneLayout',modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator')
            put('summary.json',dict(result='Passed',totalTestCount=1,startTime=95,finishTime=158,**counts,devicesAndConfigurations=[dict(device=device,**counts)]))
            put('native-tests.json',{'testNodes':[{'nodeType':'UI test bundle','name':'DuoReaderUITests','children':[{'nodeType':'Test Case','nodeIdentifier':c.CASE.split('/',1)[1]+'()','result':'Passed'}]}]})
            events=[];ptsrows=[]
            ident=dict(uuid=UID.lower(),runtime=RUNTIME,experiment=c.EXPERIMENT);cleanup={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True};boot=dict(stage='boot-freshness',bootSteps=[dict(step=x,status='ok') for x in ('command','status','list','model','runtime','freshness')])
            d={'source_sha256':c.DECODER,'toolchain_sha256':digest('toolchain.txt'),'binary_sha256':'b'*64}
            enc=lambda v:c.canonical(v).decode()
            lines=['A01_CAPTURE_EXPERIMENT '+c.EXPERIMENT+' '+c.GENERATED,'D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_OK '+enc(d),'A01_FIXTURE_INPUT '+enc(fi),'A01_CREATED '+enc(ident),'A01_GENERATED '+enc(generated),'A01_BOOT '+enc(boot),'A01_CAPTURE_CASE '+c.CASE]
            for i,(clip,stage) in enumerate(zip(c.CLIPS,c.STAGES)):
                t=100+i*10;start=t-2;end=t+5.2;land=stage.endswith('landscape')
                encoded=ori.LANDSCAPE if i==2 else ori.PORTRAIT;matrix=[0,1,-1,0,2622,0] if land and i!=2 else [1,0,0,1,0,0]
                pts=[j/4 for j in range(29)]
                path=proof/(clip+'.mp4');movie(path,pts,encoded,matrix)
                ptsrows+=['A01_TRACK '+clip+' '+' '.join(map(str,(*encoded,*matrix)))]+[f'{clip} {j} {p}' for j,p in enumerate(pts)]+[f'DECODED {clip} {len(pts)} maxGap 0.25']
                for phase,epoch,fields in [('request',start+.1,dict(display='1',codec='hevc',runner=start)),('ready',start+.4,{}),('released',start+.5,{}),('result',end+.1,dict(runner=end)),('stop',end+.8,dict(alive=True,exit=0,size=path.stat().st_size)),('original',159,dict(sha256=digest(path.name)))]:events.append(dict(clip=clip,phase=phase,epoch=epoch,**fields))
                a,b=views[2*i:2*i+2];lines += [f'A01_CAPTURE_ARM {clip} start {start}',f'A01_OBSERVED {clip} start '+c.sha(c.canonical(a)),*ui[3*i:3*i+3],f'A01_CAPTURE_ARM {clip} end {end}']
                if i==len(c.CLIPS)-1:lines.append('A01_ARCHIVE '+enc(archive))
                lines.append(f'A01_OBSERVED {clip} end '+c.sha(c.canonical(b)))
            lines+=['A01_BUILD_UNCHANGED '+digest('build-pins.json'),'D09 PREFLIGHT_DECODER_EXECUTED '+enc(d),'A01_CLEANUP '+enc(dict(ident,report=cleanup))]
            (proof/'clips.jsonl').write_bytes(b'\n'.join(c.canonical(e) for e in events)+b'\n');(proof/'pts.txt').write_text('\n'.join(ptsrows)+'\n');log='\n'.join(lines)+'\n';(proof/'run.log').write_text(log)
            buf=io.StringIO()
            with contextlib.redirect_stdout(buf):bound=c.binding(REPO,proof,ref,complete=False)
            self.assertEqual(bound['fullEdgeOpticalAcceptance'],'pending');self.assertEqual(len(bound['originals']),6)
            original=log+buf.getvalue();(proof/'run.log').write_text(original)
            self.assertEqual(c.binding(REPO,proof,ref,complete=True),bound)
            transport,_=r.transport(REPO,ref,False);packed=io.BytesIO();transport.pack(proof,packed,'pass',r.MODE,'123',ref);packed.seek(0);self.assertEqual(transport.check_bundle(packed,r.MODE,'123',ref),'pass')
            packed.seek(0)
            with self.assertRaises(ValueError):transport.check_bundle(packed,r.MODE,'124',ref)
            for bad in (original.replace('"cleanupConfirmed":true','"cleanupConfirmed":1'),original.replace('A01_OBSERVED 01-fixed-portrait start ','A01_OBSERVED 01-fixed-portrait end '),original.replace('"firstPTS":0.0','"firstPTS":0.5',1)):
                (proof/'run.log').write_text(bad)
                with self.assertRaises((ValueError,RuntimeError)):c.binding(REPO,proof,ref,complete=True)
            (proof/'run.log').write_text(original);(proof/'archive.txt').write_bytes(b'changed')
            with self.assertRaises(ValueError):c.binding(REPO,proof,ref,complete=True)
            (proof/'archive.txt').write_bytes((proof/'ImportProof.txt').read_bytes())
            # Original span rejection remains mandatory even if encoded ledger
            # and native rows both consistently describe a truncated .5s clip.
            clip=c.CLIPS[0];path=proof/(clip+'.mp4');p=[0.,.25,.5];movie(path,p,ori.PORTRAIT,[1,0,0,1,0,0])
            for e in events:
                if e['clip']==clip and e['phase']=='stop':e['size']=path.stat().st_size
                if e['clip']==clip and e['phase']=='original':e['sha256']=digest(path.name)
            (proof/'clips.jsonl').write_bytes(b'\n'.join(c.canonical(e) for e in events)+b'\n')
            new=['A01_TRACK '+clip+' 1206 2622 1 0 0 1 0 0']+[f'{clip} {j} {p0}' for j,p0 in enumerate(p)]+[f'DECODED {clip} 3 maxGap 0.25']+[row for row in ptsrows if clip not in row]
            (proof/'pts.txt').write_text('\n'.join(new)+'\n');(proof/'run.log').write_text(log);(proof/'checks.json').unlink()
            with self.assertRaisesRegex(ValueError,'original duration incompatible'):c.binding(REPO,proof,ref,complete=False)
    def test_existing_original_gate(self):
        sp.run([sys.executable,'-B',str(REPO/'ci/test_d09_original_gate.py')],check=True,timeout=60,stdout=sp.DEVNULL)
if __name__=='__main__':unittest.main()
