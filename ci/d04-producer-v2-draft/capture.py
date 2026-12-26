"""Dormant producer-only D04 native capture; exact source prepare, no workflow."""
import base64,hashlib,importlib.util,itertools,json,math,os,plistlib,re,stat,subprocess as sp,sys
from pathlib import Path
sys.dont_write_bytecode=True
CASE='DuoReaderUITests/D04RemovalFocusUITests/testPhoneRemoveLastBFromSurvivingA'
EXPERIMENT='D04-producer-ordinary-phone-v2';CLIPS=('01-archive-B','02-collapse-A')
OUT=Path('citation-proof');FIXTURE='DuoReaderUITests/D04RemovalFocusUITests.swift';DRAFT='ci/d04-native-ui-draft'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
PINS={
 DRAFT+'/D04RemovalFocusUITests.swift':'8175e421cff4eb3408e5f3cead8d80927c4ebe5f8743c2709c42f4c30e31542e',
 DRAFT+'/prepare_native.py':'c19d5fb2eaa52710ec0ea4c25008b321fe3bf19d030a80d5b14c7a19555d00a3',
 DRAFT+'/d04-selected-rack-after-combined35.patch':'aa4c5304084e5bc4644e4475b86ec7953d98a713ddc1ccb2b537e31946d7ad78',
 'ci/combined35-compile-draft/manifest.json':'5cb0ba4cec2546ba3c44471f2588cb10f8329af4e5c445fe1ef2e8c49f9af261',
 'ci/combined35-compile-draft/run.py':'19d5b0f81ff80fc7697ad143f4b2cc325fa1cf7e9c4a3b6580e9ab0db8f18fe8',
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
 'ci/strict-swift-filelist-draft/filelist.py':'920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d',
 'ci/knowledge-two-files-lifecycle-draft/prepare_build.py':'4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7'}
# Filled from exact deterministic transforms before freezing this draft.
GENERATED='d363685da0b74f51e27cf213617ea076dbe52948ef5cf355536ec0e83a950b65';RECORDER='e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02';DECODER='5b833c4b7b2793b67070b17456d3baff858ff4e69aa69db455ee2e022da4a4bb'
STAGES=('two-racks-selected-0','last-B-archived','one-rack-no-B-steering','directory-A-only','last-A-archived','ground-unfiltered-four-racks')
REQUIRED={'run.log','toolchain.txt','phone.json','displays.txt','clips.jsonl','checks.json','summary.json','pts.txt','native-tests.json','source-manifest.json','build-pins.json','filelists.json'}|{n+'.mp4' for n in CLIPS}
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
        print("D04_CAPTURE_ARM", clip, phase, epoch)
        let deadline = ProcessInfo.processInfo.systemUptime + 55
        while !FileManager.default.fileExists(atPath: path.appendingPathExtension("ack").path) {
            if ProcessInfo.processInfo.systemUptime > deadline { throw NSError(domain: "D04Recorder", code: 1) }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
    }
'''
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,'duplicate D04 JSON key');d[k]=v
    return d
def parse(raw):return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def finite(v):need(type(v) in (int,float) and math.isfinite(v),'invalid epoch');return float(v)
def regular(p,limit=256<<20):
    p=Path(p);s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=limit,'unsafe D04 input '+p.name)
    with p.open('rb') as f:
        b=f.read(limit+1);z=os.fstat(f.fileno())
    need(len(b)==s.st_size==z.st_size and (s.st_ino,s.st_dev,s.st_mtime_ns,s.st_ctime_ns)==(z.st_ino,z.st_dev,z.st_mtime_ns,z.st_ctime_ns),'changed D04 input');return b
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120)
def pinned(root,n):
    raw=regular(root/n);need(sha(raw)==PINS[n],'reviewed D04 input drift '+n);return raw
def module(root,n):
    pinned(root,n);spec=importlib.util.spec_from_file_location('d04_'+Path(n).stem,root/n);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def once(s,a,b):need(s.count(a)==1,'exact D04 source anchor drift');return s.replace(a,b,1)
def generate(raw):
    need(sha(raw)==PINS[DRAFT+'/D04RemovalFocusUITests.swift'],'exact D04 fixture input');s=raw.decode()
    s=once(s,'    private func run(removeSelected: Bool) throws {',SIGNAL+'''    private func run(removeSelected: Bool) throws {
        let folder: URL?
        if removeSelected { folder = nil } else { folder = try captureFolder() }
        if folder != nil { print("D04_CAPTURE_CASE", "'''+CASE+'''") }''')
    s=once(s,'        mark("two-racks-selected-\\(selected)")','''        if let folder { try signal(folder, "01-archive-B", "start") }
        mark("two-racks-selected-\\(selected)")''')
    s=once(s,'        mark("directory-A-only")','''        mark("directory-A-only")
        if let folder {
            try signal(folder, "01-archive-B", "end")
            try signal(folder, "02-collapse-A", "start")
        }''')
    s=once(s,'        mark("ground-unfiltered-four-racks")','''        mark("ground-unfiltered-four-racks")
        if let folder { try signal(folder, "02-collapse-A", "end") }''')
    return s.encode()
def record_source(raw):
    need(sha(raw)==PINS['ci/record_shelf76.py'],'exact recorder');s=raw.decode()
    s=once(s,'event(name, "request", display=screen, runner=float(start.read_text()))','event(name, "request", display=screen, codec="hevc", runner=float(start.read_text()))')
    return once(s,'"--codec=h264"','"--codec=hevc"').encode()
def decode_source(raw):
    need(sha(raw)==PINS['ci/phone_decode.swift'],'exact decoder');s=once(raw.decode(),'["01-categories", "02-tools"]',json.dumps(CLIPS));return once(s,'kCVPixelFormatType_32BGRA','kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange').encode()
def expected_source(root,ref):
    m=parse(pinned(root,'ci/combined35-compile-draft/manifest.json'));need(len(m['final'])==35,'exact combined35 manifest')
    return dict(version='D04-CAPTURE-SOURCE-1',experiment=EXPERIMENT,case=CASE,ref=ref,sourcePaths=36,candidate='producer',scope='existing-synthetic-twin-real-ui',combined35=m['final'],extra={FIXTURE:GENERATED},baseFixtureSHA256=PINS[DRAFT+'/D04RemovalFocusUITests.swift'],recorderSHA256=RECORDER,decoderSHA256=DECODER)
def prepare(root,ref):
    need(git(root,'rev-parse','HEAD').decode().strip()==ref and not git(root,'status','--short','--untracked-files=all','--',*SCOPE),'exact clean formal product input')
    git(root,'diff','--quiet',FORMAL,ref,'--',*SCOPE)
    for n in PINS:pinned(root,n)
    for n in ('ci/record_shelf76.py','ci/phone_decode.swift'):
        need(sha(git(root,'show',ref+':'+n))==PINS[n],'formal capture input drift')
    for mode in ('check','prepare'):
        sp.run([sys.executable,'-I','-B','ci/combined35-compile-draft/run.py',mode,'--ref',ref],cwd=root,check=True,timeout=180)
    p=module(root,DRAFT+'/prepare_native.py');m=p.prepare(root,ref,CASE)
    want=expected_source(root,ref);need(m=={k:v for k,v in dict(want,version='D04-UI-1',extra={FIXTURE:PINS[DRAFT+'/D04RemovalFocusUITests.swift']}).items() if k not in ('experiment','baseFixtureSHA256','recorderSHA256','decoderSHA256')},'exact producer-only source preparation')
    for n,raw,h in ((FIXTURE,generate(regular(root/FIXTURE)),GENERATED),('ci/record_shelf76.py',record_source(pinned(root,'ci/record_shelf76.py')),RECORDER),('ci/phone_decode.swift',decode_source(pinned(root,'ci/phone_decode.swift')),DECODER)):
        need(sha(raw)==h,'derived D04 postimage');(root/n).write_bytes(raw)
    with (root/OUT/'source-manifest.json').open('xb') as f:f.write(canonical(want))
    verify_scope(root,ref,False);print('D04_CAPTURE_EXPERIMENT',EXPERIMENT,GENERATED,flush=True)
def verify_scope(root,ref,generated):
    m=expected_source(root,ref);need(parse(regular(root/OUT/'source-manifest.json',2<<20))==m,'source manifest changed')
    actual=set(git(root,'diff','--name-only',ref,'--',*SCOPE).decode().splitlines());extra=set(git(root,'ls-files','--others','--',*SCOPE).decode().splitlines())
    expected=set(m['combined35'])|{FIXTURE};gen={'Config/Reader.plist','Config/Share.plist'} if generated else set()
    need(actual|extra==expected|gen and not actual&extra,'exact D04 prepared/generated source scope')
    for n,h in {**m['combined35'],**m['extra'],'ci/record_shelf76.py':RECORDER,'ci/phone_decode.swift':DECODER}.items():need(sha(regular(root/n))==h,'prepared D04 source drift '+n)
    if not generated:return None
    sys.path[:0]=[str(root/'ci/modular-compile-gate-draft')]
    pinned(root,'ci/modular-compile-gate-draft/gate.py');audit=module(root,'ci/modular-compile-final-audit-draft/audit.py')
    pbx=regular(root/'DuoReader.xcodeproj/project.pbxproj',8<<20);hashes={}
    for name,want in audit.EXPECTED.items():
        raw=regular(root/name,32768);obj=plistlib.loads(raw,fmt=plistlib.FMT_XML,dict_type=audit.UniqueDict)
        need(raw.startswith(b'<?xml') and audit.canonical(obj)==audit.canonical(want) and re.search(rb'\bINFOPLIST_FILE\s*=\s*"?'+re.escape(name.encode())+rb'"?\s*;',pbx),'generated plist identity')
        hashes[name]=sha(raw)
    need(set(hashes)==gen and b'D04RemovalFocusUITests.swift' in pbx,'generated exact two plist/fixture scope');return dict(plists=hashes,pbxSHA256=sha(pbx))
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
    m=expected_source(root,ref);changed=set(m['combined35'])|{FIXTURE}
    filelists,proof=capture_filelists(root,changed)
    return dict(version='D04-BUILD-2',case=CASE,sourceSHA256=sha(regular(root/OUT/'source-manifest.json')),generated=generated,binaries={b:sha(regular(q)) for b,q in exes.items()},planSHA256=sha(raw),swiftFileLists=filelists),plan,proof

def file_blob(raw):return dict(bytes=len(raw),sha256=sha(raw),base64=base64.b64encode(raw).decode())
def unblob(v,limit):
    need(type(v) is dict and set(v)=={'bytes','sha256','base64'} and type(v['bytes']) is int and 0<v['bytes']<=limit and type(v['base64']) is str and len(v['base64'])==4*((v['bytes']+2)//3),'bounded compiler filelist bytes')
    raw=base64.b64decode(v['base64'],validate=True);need(file_blob(raw)==v,'compiler filelist bytes changed');return raw
def capture_filelists(root,changed):
    fl=module(root,'ci/strict-swift-filelist-draft/filelist.py')
    inter=root/'build/Build/Intermediates.noindex';lists=fl.verify(root,changed,inter=inter)
    need({t:v['required'] for t,v in lists.items()}=={'DuoReader':34,'DuoReaderUITests':2},'exact producer compiler scope')
    rows={};total=0
    for target,prefix in fl.TARGETS:
        wanted=fl.expected(root,changed,prefix);matches=lists[target]['matchingFileSHA256'];out={}
        paths=list(itertools.islice(inter.rglob(target+'.build/Objects-normal/arm64/*.SwiftFileList'),fl.MAX_LISTS+1));need(0<len(paths)<=fl.MAX_LISTS,'actual compiler filelist inventory bound')
        for path in paths:
            need(path.resolve()==path,'unsafe compiler list path')
            raw=fl.regular(path);d=sha(raw)
            if d in matches:
                need(wanted<=fl.records(raw),'actual compiler exact record changed')
                if d not in out:total+=len(raw);out[d]=file_blob(raw)
        need(set(out)==set(matches),'actual matching compiler filelists changed');rows[target]=out
    need(total<=8<<20,'aggregate private compiler records bound')
    return lists,dict(buildRoot=str(root),targets=rows)
def replay_filelists(root,manifest,lists,proof):
    fl=module(root,'ci/strict-swift-filelist-draft/filelist.py')
    need(type(proof) is dict and set(proof)=={'buildRoot','targets'} and type(proof['buildRoot']) is str,'raw compiler filelist schema')
    build=Path(proof['buildRoot']);need(build.is_absolute() and str(build)==proof['buildRoot'] and '..' not in build.parts and build!=Path('/'),'actual compiler root syntax')
    changed=set(manifest['combined35'])|set(manifest['extra'])
    need(type(lists) is dict and type(proof['targets']) is dict and set(lists)==set(proof['targets'])=={'DuoReader','DuoReaderUITests'},'exact compiler targets')
    total=0
    for target,prefix in fl.TARGETS:
        want={os.fsencode(str(build/n)) for n in changed if n.startswith(prefix)}
        row=lists[target];blobs=proof['targets'][target]
        need(type(row) is dict and set(row)=={'required','matchingFileSHA256'} and type(row['required']) is int and row['required']==len(want)==(34 if target=='DuoReader' else 2),'exact producer compiler path count')
        need(type(blobs) is dict and 0<len(blobs)<=fl.MAX_LISTS and row['matchingFileSHA256']==sorted(blobs),'actual compiler list identity')
        for d,b in blobs.items():
            raw=unblob(b,fl.LIMIT);total+=len(raw);need(total<=8<<20 and sha(raw)==d and want<=fl.records(raw),'exact same-target compiler record membership')
    return True

def modules(root,live=False):
    for n in ('ci/record_phone_layout.py','ci/d09/d09.py','ci/d09_original_gate.py','ci/original_sample_table.py'):pinned(root,n)
    if live:need(sha(regular(root/'ci/record_shelf76.py'))==RECORDER,'exact live HEVC recorder')
    else:pinned(root,'ci/record_shelf76.py')
    sys.path[:0]=[str(root/'ci/d09'),str(root/'ci')]
    import d09,record_phone_layout as phone,record_shelf76 as recorder,d09_original_gate as gate
    return d09,phone,recorder,gate
def record(root,ref):
    before,plan,raw=build_artifacts(root,ref);need(parse(regular(root/OUT/'build-pins.json'))==before and parse(regular(root/OUT/'filelists.json',16<<20))==raw,'compiled build changed before native test')
    d09,phone,recorder,_=modules(root,True)
    raw_wait=phone.wait_for;raw_confirm=phone.confirm
    def wait(test,folder,pattern,since):
        if pattern=='*/Documents/phone-layout-*/01-categories.start':pattern='*/Documents/phone-layout-*/01-archive-B.start'
        return raw_wait(test,folder,pattern,since)
    def confirm(*a):
        row=raw_confirm(*a);need(row.get('name')=='PhoneLayout','exact dedicated phone name');return row
    phone.wait_for,phone.confirm,phone.CASE,phone.NAMES=wait,confirm,CASE,CLIPS
    sys.argv=['record_phone_layout.py',str(plan)]
    try:phone.main()
    finally:
        for stem in CLIPS:
            movie=root/OUT/(stem+'.mp4')
            if movie.is_file():recorder.event(stem,'original',sha256=d09.movie_digest(movie))
    after,_,after_raw=build_artifacts(root,ref);need(after==before and after_raw==raw,'compiled build changed after native test')
    print('D04_BUILD_UNCHANGED',sha(canonical(after)),flush=True)
def cleanup(root,mode,uid):
    c=module(root,'ci/exact-uuid-cleanup-v2-draft/cleanup.py');identity=dict(uuid=c.identity(uid),runtime=c.RUNTIME,experiment=EXPERIMENT)
    if mode=='created':print('D04_CREATED',canonical(identity).decode(),flush=True);return
    report=c.cleanup(uid);print('D04_CLEANUP',canonical(dict(identity,report=report)).decode(),flush=True)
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
    finally:print('D04_BOOT',canonical(r).decode(),flush=True)
def marks(log):
    lines=log.splitlines()
    def one(prefix):
        rows=[(i,s[len(prefix):]) for i,s in enumerate(lines) if s.startswith(prefix)];need(len(rows)==1,'missing/repeated '+prefix);return rows[0]
    exp=one('D04_CAPTURE_EXPERIMENT ');compile_begin=one('D09 DECODER_PREFLIGHT_BEGIN');compile_ok=one('D09 DECODER_PREFLIGHT_OK ');created=one('D04_CREATED ');booted=one('D04_BOOT ');generated=one('D04_GENERATED ');actual=one('D04_CAPTURE_CASE ');build=one('D04_BUILD_UNCHANGED ');decoded=one('D09 PREFLIGHT_DECODER_EXECUTED ');closed=one('D04_CLEANUP ')
    need(exp[1]==EXPERIMENT+' '+GENERATED and actual[1]==CASE and compile_begin[1]=='','actual D04 source/case marker mismatch')
    arms=[];stages=[];positions=[]
    for i,line in enumerate(lines):
        if line.startswith('D04_CAPTURE_ARM '):
            f=line.split();need(len(f)==4,'capture arm schema');arms.append((f[1],f[2],finite(float(f[3]))));positions.append((i,'arm:'+f[1]+':'+f[2]))
        elif line.startswith('D04_UI_STAGE '):
            f=line.split();need(len(f)==3,'UI stage schema');stages.append((f[1],finite(float(f[2]))));positions.append((i,'stage:'+f[1]))
    need([s for s,_ in stages]==list(STAGES) and [(c,p) for c,p,_ in arms]==[(c,p) for c in CLIPS for p in ('start','end')],'D04 exact stage/arm coverage')
    sequence=['arm:'+CLIPS[0]+':start']+['stage:'+x for x in STAGES[:4]]+['arm:'+CLIPS[0]+':end','arm:'+CLIPS[1]+':start']+['stage:'+x for x in STAGES[4:]]+['arm:'+CLIPS[1]+':end']
    need([s for _,s in positions]==sequence,'D04 exact stage/arm ordering')
    bytime={**{'arm:'+c+':'+p:t for c,p,t in arms},**{'stage:'+s:t for s,t in stages}}
    values=[bytime[x] for x in sequence];need(all(a<b for a,b in zip(values,values[1:])),'D04 non-increasing stage/arm epoch')
    order=[exp[0],compile_begin[0],compile_ok[0],created[0],generated[0],booted[0],actual[0],*[i for i,_ in positions],build[0],decoded[0],closed[0]]
    need(order==sorted(set(order)),'D04 native/decoder chronology')
    bind=parse(compile_ok[1]);need(type(bind) is dict and set(bind)=={'source_sha256','toolchain_sha256','binary_sha256'} and bind['source_sha256']==DECODER and all(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) for v in bind.values()) and bind==parse(decoded[1]),'preflight decoder identity mismatch')
    return dict(arms=arms,stages=stages,created=parse(created[1]),boot=parse(booted[1]),cleanup=parse(closed[1]),decoder=bind,generated=parse(generated[1]),build=build[1],cleanupIndex=closed[0],lines=lines)
def strict_span(pts,phases,stages):
    request=finite(phases['request']['epoch']);ready=finite(phases['ready']['epoch']);released=finite(phases['released']['epoch']);finish=finite(phases['result']['runner']);stop=finite(phases['stop']['epoch'])
    need(len(stages)>=2 and all(ready<=t<=finish for t in stages),'actual UI stage outside original capture')
    # ACK precedes host released log: allow small scheduling race, not a delayed release masking actions.
    need(released-stages[0]<=2,'first actual UI stage precedes recorder release beyond tolerance')
    need(len(pts)>=2 and all(type(t) in (int,float) and math.isfinite(t) for t in pts) and all(a<b for a,b in zip(pts,pts[1:])) and -0.01<=pts[0]<=1.0,'strict original initial/ordered PTS')
    duration=pts[-1]-pts[0]
    # Both old bounds and conservative action/window bounds; no frame cadence/optical claim.
    need(max(0,finish-released-2,stages[-1]-ready-2,stages[-1]-stages[0]-2)<=duration<=min(stop-ready+3,stop-request+2),'original duration does not cover actual archive UI')
    return dict(span=duration,toleranceSeconds=2,firstPTS=pts[0])

def binding(root,proof,ref,*,complete,live=False):
    proof=Path(proof).resolve();d09,phone,recorder,gate=modules(root,live)
    need(d09.absent(proof/'manifest.json'),'never relabel previous receipt')
    need(parse(regular(proof/'source-manifest.json',2<<20))==expected_source(root,ref),'D04 exact prepared source manifest mismatch')
    rawlog=regular(proof/'run.log',8<<20);m=marks(rawlog.decode('utf8','strict'))
    created=m['created'];cleanup=m['cleanup'];native=parse(regular(proof/'phone.json',4096));identity=dict(uuid=native['udid'].lower(),runtime=native['runtime'],experiment=EXPERIMENT)
    need(created==identity and set(cleanup)==set(identity)|{'report'} and all(cleanup[n]==v for n,v in identity.items()),'native fresh UUID/cleanup mismatch')
    report={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
    need(cleanup['report']==report,'strict original phone cleanup')
    boot=m['boot'];steps=boot.get('bootSteps',[]);names=[x.get('step') for x in steps]
    need(boot.get('stage')=='boot-freshness' and names in (['command','status','list','model','runtime','freshness'],['command','status','list','list-retry','model','runtime','freshness']),'native boot/freshness missing')
    for step in steps:
        want='timeout' if step['step']=='list' and 'list-retry' in names else 'ok';need(step.get('status')==want or step['step']=='command' and step.get('status')=='nonzero','native boot phase failed')
    need(m['decoder']['toolchain_sha256']==sha(regular(proof/'toolchain.txt',1024)),'decoder toolchain mismatch')
    build=parse(regular(proof/'build-pins.json',64<<10));need(type(build) is dict and set(build)=={'version','case','sourceSHA256','generated','binaries','planSHA256','swiftFileLists'} and build['version']=='D04-BUILD-2' and build['case']==CASE and build['sourceSHA256']==sha(regular(proof/'source-manifest.json',2<<20)) and m['build']==sha(canonical(build)),'compiled build source binding')
    g=build['generated'];need(g==m['generated'],'generated build changed');need(type(g) is dict and set(g)=={'plists','pbxSHA256'} and set(g['plists'])=={'Config/Reader.plist','Config/Share.plist'} and set(build['binaries'])=={'com.jin.duoreader','com.jin.duoreader.uitests.xctrunner','com.jin.duoreader.uitests','com.jin.duoreader.share'},'build scope')
    need(all(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) for v in [*g['plists'].values(),g['pbxSHA256'],*build['binaries'].values(),build['planSHA256']]),'build digest schema')
    proof_lists=parse(regular(proof/'filelists.json',16<<20));need(replay_filelists(root,expected_source(root,ref),build['swiftFileLists'],proof_lists),'strict raw producer compiler list replay')
    structural=module(root,'ci/archive-live-generated-v5-draft/structural.py');structural.CASE=CASE
    summary=parse(regular(proof/'summary.json',2<<20));test=structural.actual_tests(regular(proof/'native-tests.json',2<<20),summary,dict(native,name='PhoneLayout'))
    start,finish=finite(summary['startTime']),finite(summary['finishTime']);need(start<=m['arms'][0][2]<m['arms'][-1][2]<=finish,'actual arm/test epoch binding')
    events=[parse(line) for line in regular(proof/'clips.jsonl',128<<10).splitlines()]
    selected=[(e['clip'],'start' if e['phase']=='request' else 'end',e['runner']) for e in events if e['phase'] in ('request','result')];need(m['arms']==selected,'actual arms and recorder mismatch')
    checks=dict(experiment=EXPERIMENT,case=CASE,sourceManifestSHA256=build['sourceSHA256'],syntheticFixture=True,actualArchiveUI=True,importEvidence=False,recoveryEvidence=False,physicalHingeEvidence=False,strictCleanup=True)
    if complete:need(parse(regular(proof/'checks.json',16<<10))==checks,'actual D04 checks mismatch')
    else:
        need(d09.absent(proof/'checks.json'),'checks already exist');(proof/'checks.json').write_bytes(canonical(checks))
    gate.CASES={CASE};gate.CLIPS=CLIPS;gate.MEMBERS=REQUIRED
    result=gate.verify(proof,case=CASE);need(result['mode']=='pre-seal','strict original gate mode')
    decoded_rows=gate.decoder_rows(regular(proof/'pts.txt',4<<20))
    for i,clip in enumerate(CLIPS):
        phases={e['phase']:e for e in events if e['clip']==clip}
        stage_times=[t for _,t in (m['stages'][:4] if i==0 else m['stages'][4:])]
        strict_span(decoded_rows[clip],phases,stage_times)
    detail=dict(experiment=EXPERIMENT,case=CASE,originals=result['originals'])
    gate_rows=[(i,l[len('D04 ORIGINAL SAMPLE GATE OK '):]) for i,l in enumerate(m['lines']) if l.startswith('D04 ORIGINAL SAMPLE GATE OK ')]
    need(not any(l.startswith('D04 ORIGINAL SAMPLE GATE REJECTED') for l in m['lines']),'original sample gate rejected')
    if complete:need(len(gate_rows)==1 and gate_rows[0][0]>m['cleanupIndex'] and parse(gate_rows[0][1])==detail,'actual original gate marker mismatch')
    else:need(not gate_rows,'original gate already attempted');print('D04 ORIGINAL SAMPLE GATE OK',canonical(detail).decode(),flush=True)
    return dict(uuid=identity['uuid'],runtime=identity['runtime'],case=CASE,sourceSHA256=build['sourceSHA256'],buildSHA256=m['build'],nativeTest=test,arms=[dict(clip=c,phase=p,epoch=t) for c,p,t in m['arms']],stages=[dict(stage=s,epoch=t) for s,t in m['stages']],originals=result['originals'],strictCleanup=True,syntheticFixture=True,actualArchiveUI=True,visualReview='pending')
if __name__=='__main__':
    a=sys.argv[1:];root=Path.cwd().resolve();ref=git(root,'rev-parse','HEAD').decode().strip()
    if a==['prepare']:prepare(root,ref)
    elif a==['generated']:print('D04_GENERATED',canonical(verify_scope(root,ref,True)).decode(),flush=True)
    elif a==['build-pins']:
        pins,_,raw=build_artifacts(root,ref)
        with (root/OUT/'build-pins.json').open('xb') as f:f.write(canonical(pins))
        with (root/OUT/'filelists.json').open('xb') as f:f.write(canonical(raw))
    elif a==['record']:record(root,ref)
    elif a==['gate']:binding(root,root/OUT,ref,complete=False,live=True)
    elif len(a)==2 and a[0] in ('created','cleanup'):cleanup(root,*a)
    elif len(a)==2 and a[0]=='build':build(root,a[1])
    elif len(a)==2 and a[0]=='boot':boot(root,a[1])
    elif len(a)==2 and a[0]=='decoder':decoder(root,a[1])
    else:raise SystemExit(2)
