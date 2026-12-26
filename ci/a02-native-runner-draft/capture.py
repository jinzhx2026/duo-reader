"""Dormant ordinary-phone A02 passive first hint lifecycle capture; no workflow."""
import hashlib,importlib.util,json,math,os,plistlib,re,stat,subprocess as sp,sys
from pathlib import Path
sys.dont_write_bytecode=True
CASE='DuoReaderUITests/A02FirstHintUITests/testPhoneFirstHintNoWarmOrColdRecurrence'
EXPERIMENT='A02-first-hint-ordinary-phone-v1';CLIPS=('01-first-paper','02-warm-paper','03-cold-paper')
OUT=Path('citation-proof');FIXTURE='DuoReaderUITests/A02FirstHintUITests.swift';DRAFT='ci/a02-first-hint-draft'
SOURCE_FREEZE='60809a1d722c8ac40fde4351e8fe1af5db111162';SOURCE_TREE='4567d0affdafec0701dbf2c38fd0c3587386112a';OBS='ci/a02-native-runner-draft/observation.py';REPLAY='ci/a02-first-hint-draft/replay.py'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
PINS={
 OBS:"0ecf7c999545f01b2f9d12053380f0e50f43054dc252610bad906f6edbd4d7c9",
 'ci/record_phone_layout.py':'66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9',
 'ci/record_shelf76.py':'ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c',
 'ci/phone_decode.swift':'b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5',
 'ci/d09_original_gate.py':'fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a',
 'ci/original_sample_table.py':'85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5',
 'ci/d09/d09.py':'af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22',
 'ci/start-ab/ab.py':'9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2',
 'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',
 'ci/cancel-decoder-preflight-draft/decoder.py':'26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710',
 'ci/archive-live-generated-v5-draft/structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317',
 'ci/modular-compile-final-audit-draft/audit.py':'17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927',
 'ci/modular-compile-gate-draft/gate.py':'032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4',
 'ci/knowledge-two-files-lifecycle-draft/prepare_build.py':'4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7',
 'ci/strict-swift-filelist-draft/filelist.py':'920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d',
 'ci/a02-first-hint-draft/A02FirstHintUITests.swift':'af1030e2bf3a3f96a1ed1b75a49a8e7f004f0711f3a7956efd8f23f78c6cbab0',
 'ci/a02-first-hint-draft/README.md':'39012de4aec51374fb10d406200ebade7e298f0fda79d819e8bdb82bba454a47',
 'ci/a02-first-hint-draft/first-hint-observer.patch':'f32bbffe1c55f9564ac133098fe44fb2950c980bd79228b1e6cdb7a598d2db03',
 'ci/a02-first-hint-draft/prepare.py':'899317c157405cea0d1db08dd2d53ef62f648bc711c2b4a1654c22bc4ffdaa8d',
 'ci/a02-first-hint-draft/replay.py':'61ceeae4f9f3be062aa3d9794f04ba50c09795f30ded85c4b4d54a1c34fb62c2',
 'ci/a02-first-hint-draft/test_native.py':'76ff4040ccc4ece47d11da028db017a918a827acd68eb05eabbd18ef637182fe',

}
# Filled from exact deterministic transforms before freezing this draft.
GENERATED='c754b977aa8494f75461c39510df99980f0c48fe09261e435c7cd75967c5fb75';RECORDER='e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02';DECODER='9fe500ccd0ffc3d270119e0ab94902ce0a78c3320d3bf208f8d16417cfce0946'
STAGES=('first-paper','first-footer','warm-paper','warm-footer','cold-paper')
REQUIRED={'run.log','toolchain.txt','phone.json','displays.txt','clips.jsonl','checks.json','summary.json','pts.txt','native-tests.json','source-manifest.json','build-pins.json','hint-observation.json','hint-first.jsonl','hint-warm.jsonl','hint-stopped.jsonl','hint-cold.jsonl'}|{n+'.mp4' for n in CLIPS}
SIGNAL='''    private func captureFolder() throws -> URL {
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        return folder
    }
    private func signal(_ folder: URL, _ clip: String, _ phase: String) throws {
        let path = folder.appendingPathComponent(clip + "." + phase)
        let epoch = Date().timeIntervalSince1970
        try Data(String(epoch).utf8).write(to: path, options: .atomic)
        print("A02_CAPTURE_ARM", clip, phase, epoch)
        let deadline = ProcessInfo.processInfo.systemUptime + 55
        while !FileManager.default.fileExists(atPath: path.appendingPathExtension("ack").path) {
            if ProcessInfo.processInfo.systemUptime > deadline { throw NSError(domain: "A02Recorder", code: 1) }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
    }
'''
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,'duplicate A02 JSON key');d[k]=v
    return d
def parse(raw):return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def finite(v):need(type(v) in (int,float) and math.isfinite(v),'invalid epoch');return float(v)
def regular(p,limit=256<<20):
    p=Path(p);s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=limit,'unsafe A02 input '+p.name)
    with p.open('rb') as f:
        b=f.read(limit+1);z=os.fstat(f.fileno())
    need(len(b)==s.st_size==z.st_size and (s.st_ino,s.st_dev,s.st_mtime_ns,s.st_ctime_ns)==(z.st_ino,z.st_dev,z.st_mtime_ns,z.st_ctime_ns),'changed A02 input');return b
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120)
def pinned(root,n):
    raw=regular(root/n);need(sha(raw)==PINS[n],'reviewed A02 input drift '+n);return raw
def module(root,n):
    pinned(root,n);spec=importlib.util.spec_from_file_location('a02_'+Path(n).stem,root/n);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def once(s,a,b):need(s.count(a)==1,'exact A02 source anchor drift');return s.replace(a,b,1)
def generate(raw):
    need(sha(raw)==PINS[DRAFT+'/A02FirstHintUITests.swift'],'exact A02 fixture input');s=raw.decode()
    s=once(s,'    func testPhoneFirstHintNoWarmOrColdRecurrence() throws {',SIGNAL+'''    func testPhoneFirstHintNoWarmOrColdRecurrence() throws {
        let folder = try captureFolder()
        print("A02_CAPTURE_CASE", "DuoReaderUITests/A02FirstHintUITests/testPhoneFirstHintNoWarmOrColdRecurrence")''')
    s=once(s,'        try openAndObserve("first-paper")','        try signal(folder, "01-first-paper", "start")\n        try openAndObserve("first-paper")')
    s=once(s,'        try footerReturn("first-footer")','        try footerReturn("first-footer")\n        try signal(folder, "01-first-paper", "end")\n        try signal(folder, "02-warm-paper", "start")')
    s=once(s,'        try footerReturn("warm-footer")','        try footerReturn("warm-footer")\n        try signal(folder, "02-warm-paper", "end")')
    s=once(s,'        print("A02_COLD_TERMINATED", Date().timeIntervalSince1970)','        print("A02_COLD_TERMINATED", Date().timeIntervalSince1970)\n        try signal(folder, "03-cold-paper", "start")')
    s=once(s,'        try openAndObserve("cold-paper")','        try openAndObserve("cold-paper")\n        try signal(folder, "03-cold-paper", "end")')
    return s.encode()
def record_source(raw):
    need(sha(raw)==PINS['ci/record_shelf76.py'],'exact recorder');s=raw.decode()
    s=once(s,'event(name, "request", display=screen, runner=float(start.read_text()))','event(name, "request", display=screen, codec="hevc", runner=float(start.read_text()))')
    return once(s,'"--codec=h264"','"--codec=hevc"').encode()
def decode_source(raw):
    need(sha(raw)==PINS['ci/phone_decode.swift'],'exact decoder');s=once(raw.decode(),'["01-categories", "02-tools"]',json.dumps(CLIPS));return once(s,'kCVPixelFormatType_32BGRA','kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange').encode()
def expected_source(root,ref):
    need(git(root,'rev-parse',SOURCE_FREEZE+'^{tree}').decode().strip()==SOURCE_TREE,'exact A02 native fixture freeze')
    git(root,'merge-base','--is-ancestor',SOURCE_FREEZE,ref)
    need(git(root,'ls-tree',SOURCE_FREEZE,'--',DRAFT)==git(root,'ls-tree',ref,'--',DRAFT),'exact A02 fixture folder at activation')
    need(git(root,'ls-tree',FORMAL,'--',*SCOPE)==git(root,'ls-tree',ref,'--',*SCOPE),'exact formal source at activation')
    p=module(root,DRAFT+'/prepare.py')
    need(p.CASE==CASE and p.POST[FIXTURE]==PINS[DRAFT+'/A02FirstHintUITests.swift'] and len(p.POST)==2,'exact A02-only source')
    prepared=dict(p.POST);prepared[FIXTURE]=GENERATED
    return dict(version='A02-CAPTURE-SOURCE-1',experiment=EXPERIMENT,case=CASE,ref=ref,sourcePaths=2,scope='ordinary-phone-first-hint-lifecycle-passive-only',paths=prepared,baseFixtureSHA256=PINS[DRAFT+'/A02FirstHintUITests.swift'],recorderSHA256=RECORDER,decoderSHA256=DECODER)
def prepare(root,ref):
    need(git(root,'rev-parse','HEAD').decode().strip()==ref and not git(root,'status','--porcelain','--untracked-files=all'),'exact clean formal product input')
    git(root,'diff','--quiet',FORMAL,ref,'--',*SCOPE)
    for n in PINS:pinned(root,n)
    for n in ('ci/record_shelf76.py','ci/phone_decode.swift'):
        need(sha(git(root,'show',ref+':'+n))==PINS[n],'formal capture input drift')
    p=module(root,DRAFT+'/prepare.py');m=p.prepare(root,ref,CASE)
    want=expected_source(root,ref)
    need(m==dict(version='A02-UI-1',case=CASE,ref=ref,scope=want['scope'],sourcePaths=2,paths=p.POST),'exact A02-only source preparation')
    for n,raw,h in ((FIXTURE,generate(regular(root/FIXTURE)),GENERATED),('ci/record_shelf76.py',record_source(pinned(root,'ci/record_shelf76.py')),RECORDER),('ci/phone_decode.swift',decode_source(pinned(root,'ci/phone_decode.swift')),DECODER)):
        need(sha(raw)==h,'derived A02 postimage');(root/n).write_bytes(raw)
    (root/OUT).mkdir(mode=0o700)
    with (root/OUT/'source-manifest.json').open('xb') as f:f.write(canonical(want))
    verify_scope(root,ref,False);print('A02_CAPTURE_EXPERIMENT',EXPERIMENT,GENERATED,flush=True)
def verify_scope(root,ref,generated):
    m=expected_source(root,ref);need(canonical(parse(regular(root/OUT/'source-manifest.json',2<<20)))==canonical(m),'source manifest changed')
    actual=set(git(root,'diff','--name-only',ref,'--',*SCOPE).decode().splitlines());extra=set(git(root,'ls-files','--others','--',*SCOPE).decode().splitlines())
    expected=set(m['paths']);gen={'Config/Reader.plist','Config/Share.plist'} if generated else set()
    need(actual|extra==expected|gen and not actual&extra,'exact A02 prepared/generated source scope')
    tracked=set(git(root,'diff','--name-only',ref).decode().splitlines())
    need(tracked==actual|{'ci/record_shelf76.py','ci/phone_decode.swift'},'unexpected tracked mutation during native build')
    for n,h in {**m['paths'],'ci/record_shelf76.py':RECORDER,'ci/phone_decode.swift':DECODER}.items():need(sha(regular(root/n))==h,'prepared A02 source drift '+n)
    if not generated:return None
    sys.path[:0]=[str(root/'ci/modular-compile-gate-draft')]
    pinned(root,'ci/modular-compile-gate-draft/gate.py');audit=module(root,'ci/modular-compile-final-audit-draft/audit.py')
    pbx=regular(root/'DuoReader.xcodeproj/project.pbxproj',8<<20);hashes={}
    for name,want in audit.EXPECTED.items():
        raw=regular(root/name,32768);obj=plistlib.loads(raw,fmt=plistlib.FMT_XML,dict_type=audit.UniqueDict)
        need(raw.startswith(b'<?xml') and audit.canonical(obj)==audit.canonical(want) and re.search(rb'\bINFOPLIST_FILE\s*=\s*"?'+re.escape(name.encode())+rb'"?\s*;',pbx),'generated plist identity')
        hashes[name]=sha(raw)
    need(set(hashes)==gen and b'A02FirstHintUITests.swift' in pbx and b'PaperTools.swift' in pbx,'generated exact two plist/fixture scope');return dict(plists=hashes,pbxSHA256=sha(pbx))
def build_artifacts(root,ref):
    generated=verify_scope(root,ref,True);p=module(root,'ci/knowledge-two-files-lifecycle-draft/prepare_build.py')
    product=root/'build/Build/Products';debug=product/'Debug-iphonesimulator';app=debug/'DuoReader.app';runner=debug/'DuoReaderUITests-Runner.app';plugin=runner/'PlugIns/DuoReaderUITests.xctest'
    plans=list(product.glob('*.xctestrun'));need(len(plans)==1 and plans[0].name=='DuoReader_iphonesimulator27.3-arm64.xctestrun' and plans[0].resolve()==plans[0],'exact native test plan')
    plan=plans[0];raw=regular(plan,4<<20);obj=plistlib.loads(raw)
    if 'TestConfigurations' in obj:
        conf=[c for c in obj['TestConfigurations'] if c.get('IsEnabled',True)];need(len(conf)==1,'ambiguous test configs');targets=conf[0]['TestTargets']
    else:targets=[v for k,v in obj.items() if not k.startswith('__') and isinstance(v,dict)]
    need(len(targets)==1,'one actual UI test target');t=targets[0]
    exes={b:p.bundle_executable(path,b,root) for b,path in (('com.jin.duoreader',app),('com.jin.duoreader.uitests.xctrunner',runner),('com.jin.duoreader.uitests',plugin),('com.jin.duoreader.share',app/'PlugIns/BookShare.appex'))}
    def expand(v):
        need(type(v) is str and v,'missing test path');q=Path(v.replace('__TESTROOT__',str(product)).replace('__TESTHOST__',str(runner)))
        need(q.is_absolute() and q.resolve()==q and q.is_relative_to(product),'escaped test plan');return q
    need(expand(t.get('TestHostPath')) in (runner,exes['com.jin.duoreader.uitests.xctrunner']) and expand(t.get('UITargetAppPath'))==app and expand(t.get('TestBundlePath'))==plugin,'wrong native app/runner/plugin')
    for key in ('CommandLineArguments','UITargetAppCommandLineArguments'):need(t.get(key) in (None,[]),'unexpected launch arguments')
    for exe in exes.values():need(sp.check_output(['xcrun','lipo','-archs',str(exe)],text=True,timeout=30).strip()=='arm64','native architecture')
    m=expected_source(root,ref);changed=set(m['paths'])
    ff=module(root,'ci/strict-swift-filelist-draft/filelist.py')
    filelists=ff.verify(root,changed,root/'build/Build/Intermediates.noindex')
    return dict(version='A02-BUILD-1',case=CASE,sourceSHA256=sha(regular(root/OUT/'source-manifest.json')),generated=generated,binaries={b:sha(regular(q)) for b,q in exes.items()},planSHA256=sha(raw),swiftFileLists=filelists),plan

def modules(root,live=False):
    for n in ('ci/record_phone_layout.py','ci/d09/d09.py','ci/d09_original_gate.py','ci/original_sample_table.py'):pinned(root,n)
    if live:need(sha(regular(root/'ci/record_shelf76.py'))==RECORDER,'exact live HEVC recorder')
    else:pinned(root,'ci/record_shelf76.py')
    sys.path[:0]=[str(root/'ci/d09'),str(root/'ci')]
    import d09,record_phone_layout as phone,record_shelf76 as recorder,d09_original_gate as gate
    return d09,phone,recorder,gate
def record(root,ref):
    before,plan=build_artifacts(root,ref);need(canonical(parse(regular(root/OUT/'build-pins.json')))==canonical(before),'compiled build changed before native test')
    d09,phone,recorder,_=modules(root,True);obs=module(root,OBS)
    raw_wait=phone.wait_for;raw_confirm=phone.confirm;raw_clip=phone.clip;raw_end_wait=recorder.wait_for
    snapshots=[];context={}
    def snapshot(stage,path):
        need(stage==obs.STAGES[len(snapshots)] and context.get('root') is not None,'actual observation order')
        row,raw=obs.capture(context['root'],os.environ['PHONE_UDID'],stage,path)
        if raw is not None:
            target=root/OUT/('hint-'+stage+'.jsonl');need(not target.exists() and not target.is_symlink(),'fresh exact passive log')
            with target.open('xb') as out:out.write(raw)
        snapshots.append(row)
        target=root/OUT/'hint-observation.json';temp=root/OUT/'hint-observation.tmp'
        need(not temp.exists() and not temp.is_symlink() and not target.is_symlink(),'unsafe observation output')
        with temp.open('xb') as out:out.write(canonical(snapshots))
        os.replace(temp,target)
        print('A02_OBSERVED',stage,sha(canonical(row)),flush=True)
    def wait(test,folder,pattern,since):
        if pattern=='*/Documents/phone-layout-*/01-categories.start':pattern='*/Documents/phone-layout-*/01-first-paper.start'
        return raw_wait(test,folder,pattern,since)
    def state_wait(test,folder,pattern,since):
        for name,stage in zip(CLIPS,('first','warm','cold')):
            if pattern==name+'.end':
                end=raw_end_wait(test,folder,pattern,since);snapshot(stage,end);return end
        return raw_end_wait(test,folder,pattern,since)
    def observed_clip(name,io,screen,test,start):
        if name==CLIPS[0]:snapshot('initial',start)
        if name==CLIPS[2]:snapshot('stopped',start)
        raw_clip(name,io,screen,test,start)
    def confirm(*a):
        row=raw_confirm(*a);need(row.get('name')=='PhoneLayout' and not context,'exact dedicated phone name')
        context['root']=Path(row['dataPath']);return row
    phone.wait_for,phone.confirm,phone.CASE,phone.NAMES,phone.clip=wait,confirm,CASE,CLIPS,observed_clip
    recorder.wait_for=state_wait
    sys.argv=['record_phone_layout.py',str(plan)]
    try:phone.main()
    finally:
        for stem in CLIPS:
            movie=root/OUT/(stem+'.mp4')
            if movie.is_file():recorder.event(stem,'original',sha256=d09.movie_digest(movie))
    obs.verify(snapshots,os.environ['PHONE_UDID'],regular(root/OUT/'hint-first.jsonl',64<<10),regular(root/OUT/'hint-warm.jsonl',64<<10),regular(root/OUT/'hint-stopped.jsonl',64<<10),regular(root/OUT/'hint-cold.jsonl',64<<10))
    after,_=build_artifacts(root,ref);need(canonical(after)==canonical(before),'compiled build changed after native test')
    print('A02_BUILD_UNCHANGED',sha(canonical(after)),flush=True)
def cleanup(root,mode,uid):
    c=module(root,'ci/exact-uuid-cleanup-v2-draft/cleanup.py');identity=dict(uuid=c.identity(uid),runtime=c.RUNTIME,experiment=EXPERIMENT)
    if mode=='created':print('A02_CREATED',canonical(identity).decode(),flush=True);return
    report=c.cleanup(uid);print('A02_CLEANUP',canonical(dict(identity,report=report)).decode(),flush=True)
    need(report['cleanupConfirmed'] is True,'strict fresh phone cleanup failed')
def decoder(root,action):
    d=module(root,'ci/cancel-decoder-preflight-draft/decoder.py');d.SOURCE_SHA=DECODER
    if action=='compile':d.compile_decoder(root,d.folder_from_env())
    elif action=='decode':d.decode_originals(root,d.folder_from_env())
    else:raise ValueError('unknown decoder command')
def build(root,uid):
    need(re.fullmatch(r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}',uid) is not None,'exact build device UUID')
    d=module(root,'ci/cancel-decoder-preflight-draft/decoder.py')
    d.exact_compile(['xcodebuild','build-for-testing','-quiet','-scheme','DuoReader','-project','DuoReader.xcodeproj','-derivedDataPath','build','-destination','platform=iOS Simulator,id='+uid,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES'],root,720)
def boot(root,uid):
    _,phone,_,_=modules(root,True);a=module(root,'ci/start-ab/ab.py');r={}
    try:a.boot_device(uid,r,phone,retry_list=True)
    finally:print('A02_BOOT',canonical(r).decode(),flush=True)
def marks(log):
    lines=log.splitlines()
    def one(prefix):
        rows=[(i,s[len(prefix):]) for i,s in enumerate(lines) if s.startswith(prefix)];need(len(rows)==1,'missing/repeated '+prefix);return rows[0]
    exp=one('A02_CAPTURE_EXPERIMENT ');compile_begin=one('D09 DECODER_PREFLIGHT_BEGIN');compile_ok=one('D09 DECODER_PREFLIGHT_OK ');created=one('A02_CREATED ');booted=one('A02_BOOT ');generated=one('A02_GENERATED ');actual=one('A02_CAPTURE_CASE ');build=one('A02_BUILD_UNCHANGED ');decoded=one('D09 PREFLIGHT_DECODER_EXECUTED ');closed=one('A02_CLEANUP ')
    need(exp[1]==EXPERIMENT+' '+GENERATED and actual[1]==CASE and compile_begin[1]=='','actual A02 source/case marker mismatch')
    arms=[];positions=[];bytime={}
    for i,line in enumerate(lines):
        if line.startswith('A02_CAPTURE_ARM '):
            f=line.split();need(len(f)==4,'capture arm schema');arms.append((f[1],f[2],finite(float(f[3]))));key='arm:'+f[1]+':'+f[2]
        elif line.startswith('A02_UI '):
            f=line.split();need(len(f)==4,'UI stage schema');key='stage:'+f[2]+':'+f[1]
        elif line.startswith(('A02_COLD_TERMINATED ','A02_COLD_RELAUNCHED ')):
            f=line.split();need(len(f)==2,'cold marker schema');key=f[0]
        else:continue
        need(key not in bytime,'duplicate A02 chronology marker');bytime[key]=finite(float(f[-1]));positions.append((i,key))
    need([(c,p) for c,p,_ in arms]==[(c,p) for c in CLIPS for p in ('start','end')],'A02 exact arm coverage')
    sequence=['arm:'+CLIPS[0]+':start','stage:first-paper:begin','stage:first-paper:end','stage:first-footer:begin','stage:first-footer:end','arm:'+CLIPS[0]+':end','arm:'+CLIPS[1]+':start','stage:warm-paper:begin','stage:warm-paper:end','stage:warm-footer:begin','stage:warm-footer:end','arm:'+CLIPS[1]+':end','A02_COLD_TERMINATED','arm:'+CLIPS[2]+':start','A02_COLD_RELAUNCHED','stage:cold-paper:begin','stage:cold-paper:end','arm:'+CLIPS[2]+':end']
    need([x for _,x in positions]==sequence,'A02 exact stage/arm ordering')
    values=[bytime[x] for x in sequence];need(all(a<b for a,b in zip(values,values[1:])),'A02 non-increasing stage/arm epoch')
    order=[exp[0],compile_begin[0],compile_ok[0],created[0],generated[0],booted[0],actual[0],*[i for i,_ in positions],build[0],decoded[0],closed[0]]
    need(order==sorted(set(order)),'A02 native/decoder chronology')
    bind=parse(compile_ok[1]);need(type(bind) is dict and set(bind)=={'source_sha256','toolchain_sha256','binary_sha256'} and bind['source_sha256']==DECODER and all(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) for v in bind.values()) and bind==parse(decoded[1]),'preflight decoder identity mismatch')
    return dict(arms=arms,times=bytime,created=parse(created[1]),boot=parse(booted[1]),cleanup=parse(closed[1]),decoder=bind,generated=parse(generated[1]),build=build[1],cleanupIndex=closed[0],lines=lines)
def binding(root,proof,ref,*,complete,live=False):
    proof=Path(proof).resolve();d09,phone,recorder,gate=modules(root,live)
    need(d09.absent(proof/'manifest.json'),'never relabel previous receipt')
    need(canonical(parse(regular(proof/'source-manifest.json',2<<20)))==canonical(expected_source(root,ref)),'A02 exact prepared source manifest mismatch')
    rawlog=regular(proof/'run.log',8<<20);m=marks(rawlog.decode('utf8','strict'))
    created=m['created'];cleanup=m['cleanup'];native=parse(regular(proof/'phone.json',4096));identity=dict(uuid=native['udid'].lower(),runtime=native['runtime'],experiment=EXPERIMENT)
    need(created==identity and set(cleanup)==set(identity)|{'report'} and all(cleanup[n]==v for n,v in identity.items()),'native fresh UUID/cleanup mismatch')
    report={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
    need(canonical(cleanup['report'])==canonical(report),'strict original phone cleanup')
    boot=m['boot'];steps=boot.get('bootSteps',[]);names=[x.get('step') for x in steps]
    need(boot.get('stage')=='boot-freshness' and names in (['command','status','list','model','runtime','freshness'],['command','status','list','list-retry','model','runtime','freshness']),'native boot/freshness missing')
    for step in steps:
        want='timeout' if step['step']=='list' and 'list-retry' in names else 'ok';need(step.get('status')==want or step['step']=='command' and step.get('status')=='nonzero','native boot phase failed')
    need(m['decoder']['toolchain_sha256']==sha(regular(proof/'toolchain.txt',1024)),'decoder toolchain mismatch')
    build=parse(regular(proof/'build-pins.json',64<<10));need(type(build) is dict and set(build)=={'version','case','sourceSHA256','generated','binaries','planSHA256','swiftFileLists'} and build['version']=='A02-BUILD-1' and build['case']==CASE and build['sourceSHA256']==sha(regular(proof/'source-manifest.json',2<<20)) and m['build']==sha(canonical(build)),'compiled build source binding')
    g=build['generated'];need(canonical(g)==canonical(m['generated']),'generated build changed');need(type(g) is dict and set(g)=={'plists','pbxSHA256'} and set(g['plists'])=={'Config/Reader.plist','Config/Share.plist'} and set(build['binaries'])=={'com.jin.duoreader','com.jin.duoreader.uitests.xctrunner','com.jin.duoreader.uitests','com.jin.duoreader.share'},'build scope')
    need(all(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) for v in [*g['plists'].values(),g['pbxSHA256'],*build['binaries'].values(),build['planSHA256']]),'build digest schema')
    lists=build['swiftFileLists'];need(type(lists) is dict and set(lists)=={'DuoReader','DuoReaderUITests'},'native compiler record target inventory')
    for target,count in (('DuoReader',1),('DuoReaderUITests',1)):
        v=lists[target];need(type(v) is dict and set(v)=={'required','matchingFileSHA256'} and type(v['required']) is int and v['required']==count,'exact compiler record count')
        hashes=v['matchingFileSHA256'];need(type(hashes) is list and hashes and hashes==sorted(set(hashes)) and all(type(h) is str and re.fullmatch('[0-9a-f]{64}',h) for h in hashes),'exact compiler filelist digests')
    structural=module(root,'ci/archive-live-generated-v5-draft/structural.py');structural.CASE=CASE
    summary=parse(regular(proof/'summary.json',2<<20));test=structural.actual_tests(regular(proof/'native-tests.json',2<<20),summary,dict(native,name='PhoneLayout'))
    start,finish=finite(summary['startTime']),finite(summary['finishTime']);need(start<=m['arms'][0][2]<m['arms'][-1][2]<=finish,'actual arm/test epoch binding')
    events=[parse(line) for line in regular(proof/'clips.jsonl',128<<10).splitlines()]
    selected=[(e['clip'],'start' if e['phase']=='request' else 'end',e['runner']) for e in events if e['phase'] in ('request','result')];need(m['arms']==selected,'actual arms and recorder mismatch')
    obs=module(root,OBS);replay=module(root,REPLAY)
    observer_raw=regular(proof/'hint-observation.json',32<<10);snapshots=parse(observer_raw)
    first=regular(proof/'hint-first.jsonl',64<<10);warm=regular(proof/'hint-warm.jsonl',64<<10);stopped=regular(proof/'hint-stopped.jsonl',64<<10);cold=regular(proof/'hint-cold.jsonl',64<<10)
    observation=obs.verify(snapshots,native['udid'],first,warm,stopped,cold)
    stamps=[m['arms'][i][2] for i in (0,1,3,4,5)]
    need([v['signalEpoch'] for v in snapshots]==stamps,'native passive observation signal mismatch')
    seen=[x.split(' ')[1:] for x in m['lines'] if x.startswith('A02_OBSERVED ')]
    need(seen==[[v['stage'],sha(canonical(v))] for v in snapshots],'unique recorded observation markers')
    byclip={clip:{e['phase']:e for e in events if e['clip']==clip} for clip in CLIPS}
    for row,(clip,phase) in zip(snapshots,((CLIPS[0],'request'),(CLIPS[0],'result'),(CLIPS[1],'result'),(CLIPS[2],'request'),(CLIPS[2],'result'))):
        need(row['readEnd']<=byclip[clip][phase]['epoch'],'native observation/recorder/ACK chronology')
    replayed=replay.evaluate(cold,rawlog.decode('utf8','strict'))
    need([v['pids'] for v in snapshots]==[[replayed['firstPID']],[replayed['firstPID']],[replayed['warmPID']],[],[replayed['coldPID']]],'external host PID/passive app PID mismatch')
    one,two,halted,all_events=map(replay.parse,(first,warm,stopped,cold))
    need(one==all_events[:len(one)] and two==all_events[:len(two)] and all(e['epoch']<stamps[1] for e in one) and all(m['arms'][2][2]<e['epoch']<stamps[2] for e in two[len(one):]) and all(stamps[2]<e['epoch']<m['times']['A02_COLD_TERMINATED'] and e['event']=='unmount' and e['pid']==replayed['firstPID'] for e in halted[len(two):]) and all(m['times']['A02_COLD_RELAUNCHED']<e['epoch']<stamps[4] for e in all_events[len(halted):]),'exact append-only passive session boundaries')
    checks=dict(experiment=EXPERIMENT,case=CASE,sourceManifestSHA256=build['sourceSHA256'],observationSHA256=sha(observer_raw),actualPassiveLifecycle=True,actualOpticalAcceptance='pending',physicalDisplayClaim=False,strictCleanup=True)
    if complete:need(canonical(parse(regular(proof/'checks.json',16<<10)))==canonical(checks),'actual A02 checks mismatch')
    else:
        need(d09.absent(proof/'checks.json'),'checks already exist');(proof/'checks.json').write_bytes(canonical(checks))
    need({v.name for v in proof.iterdir() if v.suffix.lower() in ('.mp4','.mov','.m4v')}=={n+'.mp4' for n in CLIPS},'exact three original movie files required')
    gate.CASES={CASE};gate.CLIPS=CLIPS;gate.MEMBERS=REQUIRED
    result=gate.verify(proof,case=CASE);need(result['mode']=='pre-seal','strict original gate mode')
    decoded_rows=gate.decoder_rows(regular(proof/'pts.txt',4<<20));coverage={}
    # Independent span plausibility following exact D06/K2 two-second
    # tolerance. Does not infer optical correspondence or repair samples.
    for i,clip in enumerate(CLIPS):
        phases={e['phase']:e for e in events if e['clip']==clip}
        request=finite(phases['request']['epoch']);ready=finite(phases['ready']['epoch']);released=finite(phases['released']['epoch']);finish_clip=finite(phases['result']['runner']);stop=finite(phases['stop']['epoch'])
        prefixes=(('stage:first-paper:','stage:first-footer:'),('stage:warm-paper:','stage:warm-footer:'),('A02_COLD_RELAUNCHED','stage:cold-paper:'))[i]
        stage_times=sorted(t for k,t in m['times'].items() if k.startswith(prefixes))
        need(all(released<=t<=finish_clip for t in stage_times),'actual A02 UI stage outside original capture')
        pts=decoded_rows[clip];first=pts[0];span=pts[-1]-first
        minimum=max(0.,finish_clip-released-2.,stage_times[-1]-ready-2.,stage_times[-1]-stage_times[0]-2.)
        maximum=min(stop-request+2.,stop-ready+2.)
        need(-.01<=first<=1. and span>0 and minimum<=span<=maximum,'original duration incompatible with A02 actual A02 UI interval '+clip)
        coverage[clip]=dict(firstPTS=first,decodedSpan=span,minimumDuration=minimum,maximumDuration=maximum,toleranceSeconds=2.)
    detail=dict(experiment=EXPERIMENT,case=CASE,originals=result['originals'])
    gate_rows=[(i,l[len('A02 ORIGINAL SAMPLE GATE OK '):]) for i,l in enumerate(m['lines']) if l.startswith('A02 ORIGINAL SAMPLE GATE OK ')]
    span_rows=[(i,l[len('A02 ORIGINAL SPAN PLAUSIBILITY OK '):]) for i,l in enumerate(m['lines']) if l.startswith('A02 ORIGINAL SPAN PLAUSIBILITY OK ')]
    need(not any(l.startswith(('A02 ORIGINAL SAMPLE GATE REJECTED','A02 ORIGINAL SPAN PLAUSIBILITY REJECTED')) for l in m['lines']),'original sample/span gate rejected')
    if complete:need(len(gate_rows)==len(span_rows)==1 and m['cleanupIndex']<gate_rows[0][0]<span_rows[0][0] and canonical(parse(gate_rows[0][1]))==canonical(detail) and canonical(parse(span_rows[0][1]))==canonical(coverage),'actual original gate/coverage marker mismatch')
    else:
        need(not gate_rows and not span_rows,'original gate already attempted');print('A02 ORIGINAL SAMPLE GATE OK',canonical(detail).decode(),flush=True)
        print('A02 ORIGINAL SPAN PLAUSIBILITY OK',canonical(coverage).decode(),flush=True)
    return dict(uuid=identity['uuid'],runtime=identity['runtime'],case=CASE,sourceSHA256=build['sourceSHA256'],buildSHA256=m['build'],nativeTest=test,arms=[dict(clip=c,phase=p,epoch=t) for c,p,t in m['arms']],stages=m['times'],originals=result['originals'],coverage=coverage,strictCleanup=True,passiveLifecycle=replayed,passiveObservation=observation,actualOpticalAcceptance='pending',physicalDisplayClaim=False)

if __name__=='__main__':
    a=sys.argv[1:];root=Path.cwd().resolve();ref=git(root,'rev-parse','HEAD').decode().strip()
    if a==['prepare']:prepare(root,ref)
    elif a==['generated']:print('A02_GENERATED',canonical(verify_scope(root,ref,True)).decode(),flush=True)
    elif a==['build-pins']:
        pins,_=build_artifacts(root,ref)
        with (root/OUT/'build-pins.json').open('xb') as f:f.write(canonical(pins))
    elif a==['record']:record(root,ref)
    elif a==['gate']:binding(root,root/OUT,ref,complete=False,live=True)
    elif len(a)==2 and a[0] in ('created','cleanup'):cleanup(root,*a)
    elif len(a)==2 and a[0]=='build':build(root,a[1])
    elif len(a)==2 and a[0]=='boot':boot(root,a[1])
    elif len(a)==2 and a[0]=='decoder':decoder(root,a[1])
    else:raise SystemExit(2)
