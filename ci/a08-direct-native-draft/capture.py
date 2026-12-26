"""A08 one actual direct editor/Atlas fixture, exact native build and original evidence."""
import argparse,hashlib,importlib.util,json,math,os,plistlib,re,stat,subprocess as sp,sys,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];CI=ROOT/'ci';HERE=Path(__file__).resolve().parent;DRAFT='ci/a08-direct-entry-draft';OUT=Path('citation-proof')
CASE='DuoReaderUITests/A08DirectEntryUITests/testDirectNoteEditorAndAtlasInitialFocusReturn';EXPERIMENT='actual-a08-direct-comparison-v1';CLIPS=('01-note','02-atlas');FIXTURE='DuoReaderUITests/A08DirectEntryUITests.swift';PRODUCT='DuoReader/ReaderScreen.swift';SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
SOURCE_FREEZE='078d29d84bf12ff9511c70002a9b97445f40bdc9';SOURCE_TREE='5b63ef15bb3cc5f2c0db96dd075bf59ef0534551';FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='5e8a28e2ea276d957037b4e2c61ef69d8244ad1ebec73884172f46c8cf9613e2';POST='edb3a5fad3830855c2f16d9b8d5de132fba20ad0ea471f30ffdf8a81c0b38aa3';TEST_SHA='9e4538a83480c6b334466ff931c84a341aa265639428fb741775135b53766a63'
BASE='ci/combined36-purge-filelist-draft/run.py';BASE_SHA='727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75';GENERATED='3aaf99ce9a256bdd1c56a4f768f81802aefa4e700472ab004bb998e6a1e69ea2';RECORDER='e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02';DECODER='68f9b3e901ebe1f162d3cfe3a0dec3ad46a4e7e5a9c6f257c9cf3991c8ab69a2';RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
PINS={BASE:BASE_SHA,DRAFT+'/A08DirectEntryUITests.swift':TEST_SHA,DRAFT+'/README.md':'2b04b5fe3f01f21206b330f6dfd61265de6047b744a6145682d29a826af905ed',DRAFT+'/direct-note-entry.patch':'6540e9b017d5aed8d0ff698423548683477597e0b48af6a4574258276d84d205',DRAFT+'/prepare.py':'9872e0a69e1e70b670c4dccea83acf32c21abc67dafe3e2de995fefe613307ff',DRAFT+'/test_source.py':'a336fea86133b77bae1c7b5b183736a21ad70349f4e15a61a8370ba18de25dc7','ci/record_phone_layout.py':'66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9','ci/record_shelf76.py':'ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c','ci/phone_decode.swift':'b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5','ci/d09_original_gate.py':'fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a','ci/original_sample_table.py':'85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5','ci/d09/d09.py':'af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22','ci/start-ab/ab.py':'9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2','ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','ci/cancel-decoder-preflight-draft/decoder.py':'26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710','ci/archive-live-generated-v5-draft/structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317','ci/archive-live-generated-v5-draft/generated.py':'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802','ci/modular-compile-final-audit-draft/audit.py':'17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927','ci/modular-compile-gate-draft/gate.py':'032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4','ci/knowledge-two-files-lifecycle-draft/prepare_build.py':'4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7','ci/strict-swift-filelist-draft/filelist.py':'920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d','ci/e02-continuous-host-draft/capture_signal.swift.txt':'3e33a70bda30f76b54e616817751a1a120ec1f758fdd523e9dee9cec29d49e31'}
LIMITS={**{n+'.mp4':1<<30 for n in CLIPS},'run.log':8<<20,'toolchain.txt':1024,'phone.json':4096,'displays.txt':256<<10,'clips.jsonl':128<<10,'checks.json':16<<10,'summary.json':2<<20,'pts.txt':4<<20,'native-tests.json':2<<20,'source-manifest.json':2<<20,'generated-before.json':2<<20,'build-pins.json':8<<20}
UI_MARKS=(('DIRECT_NOTE_EDITOR','CANCEL_RETURNED_NOTES','SAVE_RETURNED_NOTES'),('DIRECT_ATLAS_SKY','RETURNED_BOOK'))
REPORT={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def same(a,b):return canonical(a)==canonical(b)
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,'duplicate A08 JSON key');d[k]=v
    return d
def parse(raw):return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def finite(v):need(type(v) in (int,float) and math.isfinite(v),'finite actual time');return float(v)
def regular(path,limit=256<<20):
    p=Path(path);need(p.resolve()==p,'unsafe path '+p.name);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'unsafe actual input '+p.name);b=f.read(limit+1);z=os.fstat(f.fileno())
    need(len(b)==a.st_size==z.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mtime_ns,z.st_ctime_ns),'changed actual file '+p.name);return b
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120)
def pinned(root,name):
    raw=regular(root/name);need(sha(raw)==PINS[name],'exact reviewed source drift '+name);return raw
def module(root,name):
    pinned(root,name);spec=importlib.util.spec_from_file_location('a08_'+Path(name).stem,root/name);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def once(s,a,b):need(s.count(a)==1,'exact source anchor '+a[:60]);return s.replace(a,b,1)
def write(path,obj):
    data=canonical(obj);need(len(data)<=LIMITS[path.name],'bounded private evidence');
    with path.open('xb') as f:f.write(data)
def signal_source(root):return pinned(root,'ci/e02-continuous-host-draft/capture_signal.swift.txt').decode().replace('E02_CAPTURE_ARM','A08_CAPTURE_ARM').replace('E02Recorder','A08Recorder')
def generate(root,raw):
    need(sha(raw)==TEST_SHA,'exact A08 original fixture');s=raw.decode();a='    func testDirectNoteEditorAndAtlasInitialFocusReturn() throws {';s=once(s,a,signal_source(root)+a+'\n        print("A08_CAPTURE_CASE", "'+CASE+'")\n        let folder = try captureFolder()\n        try signal(folder, "01-note", "start")')
    for name in (*UI_MARKS[0],*UI_MARKS[1]):
        a='print("A08 '+name+' anchor=2")';b='print("A08 '+name+' anchor=2", Date().timeIntervalSince1970)';s=once(s,a,b)
    a='        print("A08 SAVE_RETURNED_NOTES anchor=2", Date().timeIntervalSince1970)';s=once(s,a,a+'\n        try signal(folder, "01-note", "end")\n        try signal(folder, "02-atlas", "start")')
    a='        print("A08 RETURNED_BOOK anchor=2", Date().timeIntervalSince1970)';s=once(s,a,a+'\n        try signal(folder, "02-atlas", "end")');return s.encode()
def record_source(raw):
    need(sha(raw)==PINS['ci/record_shelf76.py'],'exact original recorder');s=once(raw.decode(),'event(name, "request", display=screen, runner=float(start.read_text()))','event(name, "request", display=screen, codec="hevc", runner=float(start.read_text()))');return once(s,'"--codec=h264"','"--codec=hevc"').encode()
def decode_source(raw):
    need(sha(raw)==PINS['ci/phone_decode.swift'],'exact original decoder');s=once(raw.decode(),'["01-categories", "02-tools"]',json.dumps(CLIPS));return once(s,'kCVPixelFormatType_32BGRA','kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange').encode()
def source_map(root,ref):
    need(re.fullmatch('[0-9a-f]{40}',ref) and re.fullmatch('[0-9a-f]{40}',SOURCE_FREEZE) and git(root,'rev-parse',SOURCE_FREEZE+'^{tree}').decode().strip()==SOURCE_TREE,'exact A08 source freeze');git(root,'merge-base','--is-ancestor',SOURCE_FREEZE,ref);need(git(root,'ls-tree',SOURCE_FREEZE,'--',DRAFT)==git(root,'ls-tree',ref,'--',DRAFT),'frozen A08 source inventory');need(git(root,'ls-tree',FORMAL,'--',*SCOPE)==git(root,'ls-tree',ref,'--',*SCOPE),'unchanged formal scope')
    for name,h in PINS.items():need(sha(git(root,'show',ref+':'+name))==h,'exact committed source '+name)
    m=module(root,BASE);runner,c,third,prior,old,follow,manifest,finalmap,g,first,ff=m.load(root,ref);need(len(finalmap)==36 and m.mapsha(finalmap)==OLD_MAP,'exact compiled36 map');new={**finalmap,PRODUCT:POST};need(m.mapsha(new)==NEW_MAP,'exact A08 product map');return new

def expected_source(root,ref):
    paths=source_map(root,ref);need(sha(generate(root,pinned(root,DRAFT+'/A08DirectEntryUITests.swift')))==GENERATED,'exact generated test');return dict(version='A08-CAPTURE-SOURCE-1',experiment=EXPERIMENT,case=CASE,commit=ref,productMap=NEW_MAP,sourcePaths=36,paths={**paths,FIXTURE:GENERATED},baseFixtureSHA256=TEST_SHA,recorderSHA256=RECORDER,decoderSHA256=DECODER,scope='actual-curated-fixed-comparison-fixture-not-physical-hinge')
def names(raw):return set(raw.decode().rstrip('\0').split('\0'))-{''}
def verify_scope(root,ref,generated):
    expected=expected_source(root,ref);need(same(parse(regular(root/OUT/'source-manifest.json',LIMITS['source-manifest.json'])),expected),'exact native source manifest');paths=set(expected['paths']);formal=names(git(root,'ls-tree','-r','--name-only','-z',ref,'--',*SCOPE));tracked=paths&formal;new=paths-tracked;gen={'Config/Reader.plist','Config/Share.plist'} if generated else set();need(not gen&formal and names(git(root,'diff','--name-only','-z',ref,'--',*SCOPE))==tracked and names(git(root,'ls-files','--others','-z','--',*SCOPE))==new|gen,'exact native generated scope');need(names(git(root,'diff','--name-only','-z',ref,'--'))==tracked|{'ci/record_shelf76.py','ci/phone_decode.swift'},'unexpected tracked native changes')
    for n,h in {**expected['paths'],'ci/record_shelf76.py':RECORDER,'ci/phone_decode.swift':DECODER}.items():need(sha(regular(root/n))==h and (n.startswith('ci/') or stat.S_IMODE((root/n).lstat().st_mode)==0o644),'exact native prepared source '+n)
    return expected

def prepare(root,ref):
    need(Path.cwd()==root and git(root,'rev-parse','HEAD').decode().strip()==ref and not git(root,'status','--porcelain','--untracked-files=all'),'exact detached clean candidate')
    for n in PINS:pinned(root,n)
    expected=expected_source(root,ref)
    for cmd in ([sys.executable,'-I','-B',BASE,'prepare','--ref',ref],[sys.executable,'-I','-B',DRAFT+'/prepare.py','prepare','--ref',ref]):sp.run(cmd,cwd=root,check=True,timeout=240)
    for name,data,want in ((FIXTURE,generate(root,regular(root/FIXTURE)),GENERATED),('ci/record_shelf76.py',record_source(pinned(root,'ci/record_shelf76.py')),RECORDER),('ci/phone_decode.swift',decode_source(pinned(root,'ci/phone_decode.swift')),DECODER)):
        need(sha(data)==want,'exact derived output '+name);(root/name).write_bytes(data);(root/name).chmod(0o644)
    (root/OUT).mkdir(mode=0o700);write(root/OUT/'source-manifest.json',expected);verify_scope(root,ref,False);print('A08_CAPTURE_EXPERIMENT',EXPERIMENT,GENERATED,flush=True)

def generated_module(root):return module(root,'ci/archive-live-generated-v5-draft/generated.py')
def snapshot(root,ref):
    verify_scope(root,ref,True);g=generated_module(root);audit=g.load_audit(root);need(sha(g.regular(root,'project.yml',1<<20))==g.SPEC,'exact reviewed generated project spec');pbx=g.regular(root,'DuoReader.xcodeproj/project.pbxproj',g.MAX_PBX);g.refs(pbx);need(FIXTURE.split('/')[-1].encode() in pbx,'generated project missing actual A08 fixture');items={}
    for name in sorted(g.EXPECTED):raw=g.regular(root,name,32768);g.plist_bytes(name,raw,audit);items[name]=g.blob(raw)
    return dict(plists=items,pbx=g.blob(pbx))
def validate_snapshot(root,value):
    g=generated_module(root);need(type(value) is dict and set(value)=={'plists','pbx'} and set(value['plists'])==set(g.EXPECTED),'exact generated snapshot schema');audit=g.load_audit(root);pbx=g.decode_blob(value['pbx'],g.MAX_PBX);g.refs(pbx);need(FIXTURE.split('/')[-1].encode() in pbx,'generated project missing actual A08 fixture')
    for n in g.EXPECTED:g.plist_bytes(n,g.decode_blob(value['plists'][n],32768),audit)
def required_paths(root,ref,paths=None):
    if paths is None:paths=set(expected_source(root,ref)['paths'])
    names0=names(git(root,'ls-tree','-r','--name-only','-z',ref,'--','DuoReader','DuoReaderUITests','Config'))|set(paths)
    return {'DuoReader':sorted(n for n in names0 if n.endswith('.swift') and (n.startswith('DuoReader/') or n=='Config/Inbox.swift')),'DuoReaderUITests':sorted(n for n in names0 if n.endswith('.swift') and n.startswith('DuoReaderUITests/'))}
def validate_rows(root,raw,source_root,wanted,target):
    ff=module(root,'ci/strict-swift-filelist-draft/filelist.py');actual=ff.records(raw);prefix=os.fsencode(source_root+'/');expected={prefix+os.fsencode(n) for n in wanted};need(expected and expected<=actual,'missing complete exact native compiler input '+target)
    formal={n for n in actual if any(n.startswith(prefix+v) for v in (b'DuoReader/',b'DuoReaderUITests/',b'Config/',b'Share/'))};need(formal==expected,'unexpected formal compiler line '+target)
def filelists(root,ref):
    g=generated_module(root);ff=module(root,'ci/strict-swift-filelist-draft/filelist.py');required=required_paths(root,ref);inter=root/'build/Build/Intermediates.noindex';need(inter.is_dir() and not inter.is_symlink(),'missing actual compiler intermediates');result={}
    for target,wanted in required.items():
        files=list(inter.rglob(target+'.build/Objects-normal/arm64/*.SwiftFileList'));need(0<len(files)<=64,'bounded native filelists');matches=[]
        for file in files:
            raw=ff.regular(file)
            try:validate_rows(root,raw,str(root),wanted,target)
            except ValueError:continue
            matches.append(raw)
        need(matches,'missing exact complete compiler records '+target);result[target]=g.blob(min(matches,key=sha))
    return result

def generated_before(root,ref):
    value=snapshot(root,ref);write(root/OUT/'generated-before.json',value);print('A08_GENERATED_BEFORE',sha(canonical(value)),flush=True)
def build_artifacts(root,ref):
    raw=regular(root/OUT/'generated-before.json',LIMITS['generated-before.json']);before=parse(raw);need(canonical(before)==raw and same(snapshot(root,ref),before),'actual generated source drift after build/test');p=module(root,'ci/knowledge-two-files-lifecycle-draft/prepare_build.py');product=root/'build/Build/Products';debug=product/'Debug-iphonesimulator';app=debug/'DuoReader.app';runner=debug/'DuoReaderUITests-Runner.app';plugin=runner/'PlugIns/DuoReaderUITests.xctest';plans=list(product.glob('*.xctestrun'));need(len(plans)==1 and plans[0].name=='DuoReader_iphonesimulator27.3-arm64.xctestrun' and plans[0].resolve()==plans[0],'exact actual test plan');plan=plans[0];rawplan=regular(plan,4<<20);obj=plistlib.loads(rawplan)
    if 'TestConfigurations' in obj:
        conf=[c for c in obj['TestConfigurations'] if c.get('IsEnabled',True)];need(len(conf)==1,'one enabled actual configuration');targets=conf[0]['TestTargets']
    else:targets=[v for k,v in obj.items() if not k.startswith('__') and isinstance(v,dict)]
    need(len(targets)==1,'one actual test target');t=targets[0];executables={b:p.bundle_executable(path,b,root) for b,path in (('com.jin.duoreader',app),('com.jin.duoreader.uitests.xctrunner',runner),('com.jin.duoreader.uitests',plugin),('com.jin.duoreader.share',app/'PlugIns/BookShare.appex'))}
    def expand(v):
        need(type(v) is str and v,'missing actual plan path');q=Path(v.replace('__TESTROOT__',str(product)).replace('__TESTHOST__',str(runner)));need(q.is_absolute() and q.resolve()==q and q.is_relative_to(product),'escaped actual test plan');return q
    need(expand(t.get('TestHostPath')) in (runner,executables['com.jin.duoreader.uitests.xctrunner']) and expand(t.get('UITargetAppPath'))==app and expand(t.get('TestBundlePath'))==plugin,'wrong actual app/runner/test bundle plan')
    for k in ('CommandLineArguments','UITargetAppCommandLineArguments'):need(t.get(k) in (None,[]),'unexpected plan launch args')
    for exe in executables.values():need(sp.check_output(['xcrun','lipo','-archs',str(exe)],text=True,timeout=30).strip()=='arm64','actual architecture')
    value=dict(version='A08-BUILD-1',case=CASE,commit=ref,sourceSHA256=sha(regular(root/OUT/'source-manifest.json',2<<20)),sourceRoot=str(root),beforeSHA256=sha(raw),after=before,binaries={b:sha(regular(q)) for b,q in executables.items()},planSHA256=sha(rawplan),required=required_paths(root,ref),filelists=filelists(root,ref));return value,plan

def validate_build(root,proof,ref,source,before,build):
    need(type(build) is dict and set(build)=={'version','case','commit','sourceSHA256','sourceRoot','beforeSHA256','after','binaries','planSHA256','required','filelists'} and build['version']=='A08-BUILD-1' and build['case']==CASE and build['commit']==ref and build['sourceSHA256']==sha(source) and build['beforeSHA256']==sha(before),'exact compiled build identity');b=parse(before);need(canonical(b)==before and same(b,build['after']),'actual stable generated source');validate_snapshot(root,b);validate_snapshot(root,build['after']);src=build['sourceRoot'];need(type(src) is str and 0<len(src)<4096 and src.startswith('/') and str(Path(src))==src and '..' not in Path(src).parts and '\n' not in src and '\r' not in src,'exact absolute compiler source root');required=required_paths(root,ref,set(parse(source)['paths']));need(build['required']==required and set(build['filelists'])==set(required),'exact actual required native filelists');g=generated_module(root)
    for target,wanted in required.items():validate_rows(root,g.decode_blob(build['filelists'][target],2<<20),src,wanted,target)
    need(set(build['binaries'])=={'com.jin.duoreader','com.jin.duoreader.uitests.xctrunner','com.jin.duoreader.uitests','com.jin.duoreader.share'} and all(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) for v in [build['planSHA256'],*build['binaries'].values()]),'exact actual compiled binary/plan inventory');return dict(appSwiftInputs=len(required['DuoReader']),testSwiftInputs=len(required['DuoReaderUITests']),sourceSHA256=sha(source),buildSHA256=sha(canonical(build)))
def build_pins(root,ref):
    build,_=build_artifacts(root,ref);validate_build(root,root/OUT,ref,regular(root/OUT/'source-manifest.json',2<<20),regular(root/OUT/'generated-before.json',2<<20),build);write(root/OUT/'build-pins.json',build);print('A08_BUILD_PINNED',sha(canonical(build)),flush=True)
def modules(root,live):
    for name in ('ci/record_phone_layout.py','ci/d09_original_gate.py','ci/original_sample_table.py','ci/d09/d09.py'):pinned(root,name)
    for n,want in (('ci/record_shelf76.py',RECORDER),('ci/phone_decode.swift',DECODER)):need(sha(regular(root/n))==(want if live else PINS[n]),'exact original recorder/decoder source '+n)
    sys.path[:0]=[str(root/'ci/d09'),str(root/'ci')];import d09,record_phone_layout as phone,record_shelf76 as rec,d09_original_gate as gate
    return d09,phone,rec,gate

def record(root,ref):
    before,plan=build_artifacts(root,ref);need(same(before,parse(regular(root/OUT/'build-pins.json',LIMITS['build-pins.json']))),'actual build changed pre-XCTest');d09,phone,rec,_=modules(root,True);raw_wait,raw_confirm=phone.wait_for,phone.confirm;actual={}
    def wait(test,folder,pattern,since):
        if pattern=='*/Documents/phone-layout-*/01-categories.start':pattern='*/Documents/phone-layout-*/01-note.start'
        return raw_wait(test,folder,pattern,since)
    def confirm(*args):
        row=raw_confirm(*args);need(row.get('name')=='PhoneLayout' and not actual,'actual created phone name');actual.update(name=row['name'],uid=args[1]);return row
    phone.wait_for,phone.confirm,phone.CASE,phone.NAMES=wait,confirm,CASE,CLIPS;sys.argv=['record_phone_layout.py',str(plan)]
    try:phone.main()
    finally:
        path=root/OUT/'phone.json'
        if path.is_file():
            data=parse(regular(path,4096));need(data['udid']==actual.get('uid') and data['case']==CASE and 'name' not in data,'actual phone descriptor');data['name']=actual['name'];path.write_bytes(canonical(data))
        for name in CLIPS:
            movie=root/OUT/(name+'.mp4')
            if movie.is_file():rec.event(name,'original',sha256=d09.movie_digest(movie))
    after,_=build_artifacts(root,ref);need(same(after,before),'actual build changed after XCTest');print('A08_BUILD_UNCHANGED',sha(canonical(after)),flush=True)
def cleanup(root,action,uid):
    c=module(root,'ci/exact-uuid-cleanup-v2-draft/cleanup.py');identity=dict(uuid=c.identity(uid),runtime=c.RUNTIME,experiment=EXPERIMENT)
    if action=='created':print('A08_CREATED',canonical(identity).decode(),flush=True);return
    report=c.cleanup(uid);print('A08_CLEANUP',canonical(dict(identity,report=report)).decode(),flush=True);need(same(report,REPORT),'strict exact fresh UUID cleanup failed')
def decoder(root,action):
    d=module(root,'ci/cancel-decoder-preflight-draft/decoder.py');d.SOURCE_SHA=DECODER
    if action=='compile':d.compile_decoder(root,d.folder_from_env())
    elif action=='decode':d.decode_originals(root,d.folder_from_env())
    else:raise ValueError('exact decoder action')
def build(root,uid):
    c=module(root,'ci/exact-uuid-cleanup-v2-draft/cleanup.py');c.identity(uid);d=module(root,'ci/cancel-decoder-preflight-draft/decoder.py');d.exact_compile(['xcodebuild','build-for-testing','-quiet','-scheme','DuoReader','-project','DuoReader.xcodeproj','-derivedDataPath','build','-destination','platform=iOS Simulator,id='+uid,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES'],root,1800)
def boot(root,uid):
    _,phone,_,_=modules(root,True);a=module(root,'ci/start-ab/ab.py');r=dict(uuid=uid.lower(),runtime=RUNTIME)
    try:a.boot_device(uid,r,phone,retry_list=True)
    finally:print('A08_BOOT',canonical(r).decode(),flush=True)

def marks(log):
    lines=log.splitlines()
    def one(prefix):
        hits=[(i,x[len(prefix):]) for i,x in enumerate(lines) if x.startswith(prefix)];need(len(hits)==1,'missing/duplicate '+prefix);return hits[0]
    exp,compile_begin,compiled,created,generated,build,booted,case,unchanged,decoded,closed=map(one,('A08_CAPTURE_EXPERIMENT ','D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_OK ','A08_CREATED ','A08_GENERATED_BEFORE ','A08_BUILD_PINNED ','A08_BOOT ','A08_CAPTURE_CASE ','A08_BUILD_UNCHANGED ','D09 PREFLIGHT_DECODER_EXECUTED ','A08_CLEANUP '));need(exp[1]==EXPERIMENT+' '+GENERATED and compile_begin[1]=='' and case[1]==CASE and unchanged[1]==build[1],'exact A08 experiment/case/build')
    positions=[];times={};arms=[];byclip={}
    for i,line in enumerate(lines):
        if line.startswith('A08_CAPTURE_ARM '):
            f=line.split();need(len(f)==4,'actual arm schema');key='arm:'+f[1]+':'+f[2];t=finite(float(f[3]));arms.append((f[1],f[2],t))
        elif line.startswith('A08 ') and not line.startswith(('A08 ORIGINAL SAMPLE GATE OK ','A08 ORIGINAL GROSS SPAN OK ')):
            f=line.split();need(len(f)==4 and f[2]=='anchor=2' and f[1] in set(UI_MARKS[0])|set(UI_MARKS[1]),'actual A08 UI marker schema');key='ui:'+f[1];t=finite(float(f[3]))
        else:continue
        need(key not in times,'duplicate actual UI/arm marker');times[key]=t;positions.append((i,key))
    sequence=[]
    for clip,ui in zip(CLIPS,UI_MARKS):sequence+=['arm:'+clip+':start',*['ui:'+n for n in ui],'arm:'+clip+':end'];byclip[clip]=['ui:'+n for n in ui]
    need([k for _,k in positions]==sequence and [(n,p) for n,p,_ in arms]==[(n,p) for n in CLIPS for p in ('start','end')],'actual exact A08 arm/UI order');values=[times[k] for k in sequence];need(all(a<b for a,b in zip(values,values[1:])),'non-increasing actual A08 epochs');order=[exp[0],compile_begin[0],compiled[0],created[0],generated[0],build[0],booted[0],case[0],*[i for i,_ in positions],unchanged[0],decoded[0],closed[0]];need(order==sorted(set(order)),'actual source/build/native/cleanup order');db=parse(compiled[1]);need(type(db) is dict and set(db)=={'source_sha256','toolchain_sha256','binary_sha256'} and db['source_sha256']==DECODER and all(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) for v in db.values()) and same(db,parse(decoded[1])),'actual precompiled decoder identity')
    return dict(lines=lines,arms=arms,times=times,byclip=byclip,created=parse(created[1]),boot=parse(booted[1]),cleanup=parse(closed[1]),generatedSHA=generated[1],buildSHA=build[1],decoder=db,cleanupIndex=closed[0])
def original_span(gate,proof,m,events):
    rows=gate.decoder_rows(regular(proof/'pts.txt',4<<20));result={}
    for clip in CLIPS:
        phases=[e for e in events if e['clip']==clip];need([e['phase'] for e in phases]==['request','ready','released','result','stop','original'],'exact original recording phases');req,ready,released,end,stop,orig=phases;start,finish=finite(req['runner']),finite(end['runner']);epoch=[finite(e['epoch']) for e in phases];need(start<=epoch[0]<=epoch[1]<=epoch[2]<=finish<=epoch[3]<=epoch[4]<=epoch[5],'actual recorder window');ui=[m['times'][n] for n in m['byclip'][clip]];need(epoch[1]<=ui[0]<=ui[-1]<=finish,'actual UI marker outside original ready-to-finish');pts=rows[clip];first=finite(pts[0]);span=finite(pts[-1])-first;minimum=max(ui[-1]-epoch[1],ui[-1]-ui[0],finish-epoch[2]);maximum=epoch[4]-epoch[0];need(-.01<=first<=1 and 0<span and span>=minimum-2 and span<=maximum+2,'gross original span incompatible with actual UI window '+clip);result[clip]=dict(scope='gross-original-metadata-span-only',firstPTS=first,spanSeconds=span,requiredWindowSeconds=minimum,recorderWindowSeconds=maximum,firstRequiredUI=ui[0],lastRequiredUI=ui[-1],requiredMarkers=len(ui),sampleCount=len(pts),maxGapSeconds=max(b-a for a,b in zip(pts,pts[1:])),toleranceSeconds=2)
    return result

def binding(root,proof,ref,*,complete,live):
    proof=Path(proof).resolve();d09,phone,rec,gate=modules(root,live);need(d09.absent(proof/'manifest.json'),'no old receipt relabel');source=regular(proof/'source-manifest.json',LIMITS['source-manifest.json']);expected=expected_source(root,ref);need(same(parse(source),expected) and canonical(expected)==source,'exact actual A08 source manifest');before=regular(proof/'generated-before.json',LIMITS['generated-before.json']);buildraw=regular(proof/'build-pins.json',LIMITS['build-pins.json']);build=parse(buildraw);need(canonical(build)==buildraw,'canonical actual build record');build_summary=validate_build(root,proof,ref,source,before,build);m=marks(regular(proof/'run.log',LIMITS['run.log']).decode('utf8','strict'));need(m['generatedSHA']==sha(before) and m['buildSHA']==sha(buildraw),'actual generated/build marker binding')
    native=parse(regular(proof/'phone.json',4096));identity=dict(uuid=native['udid'].lower(),runtime=RUNTIME,experiment=EXPERIMENT);c=module(root,'ci/exact-uuid-cleanup-v2-draft/cleanup.py');need(c.identity(native['udid'])==identity['uuid'] and native['runtime']==RUNTIME and native['case']==CASE and native['name']=='PhoneLayout','exact actual phone identity');need(same(m['created'],identity) and same(m['cleanup'],dict(identity,report=REPORT)),'strict first exact UUID cleanup');boot=m['boot'];need(boot.get('uuid')==identity['uuid'] and boot.get('runtime')==RUNTIME and boot.get('stage')=='boot-freshness','actual exact boot freshness');steps=boot.get('bootSteps',[]);names0=[x.get('step') for x in steps];need(names0 in (['command','status','list','model','runtime','freshness'],['command','status','list','list-retry','model','runtime','freshness']),'actual boot stage coverage')
    for x in steps:
        want='timeout' if x['step']=='list' and 'list-retry' in names0 else 'ok';need(x.get('status')==want or x['step']=='command' and x.get('status')=='nonzero','actual boot stage failure');need(finite(x['seconds'])>=0,'actual boot step duration');
        if x['status']=='ok':need(type(x.get('code')) is int and x['code']==0,'actual successful boot step exit')
        elif x['status']=='nonzero':need(type(x.get('code')) is int and x['code']!=0,'actual nonzero boot exit')
    need(m['decoder']['toolchain_sha256']==sha(regular(proof/'toolchain.txt',1024)),'actual decoder toolchain');structural=module(root,'ci/archive-live-generated-v5-draft/structural.py');structural.CASE=CASE;summary=parse(regular(proof/'summary.json',2<<20));test=structural.actual_tests(regular(proof/'native-tests.json',2<<20),summary,native);need(finite(summary['startTime'])<=m['arms'][0][2]<m['arms'][-1][2]<=finite(summary['finishTime']),'actual XCTest epoch binding');events=[parse(x) for x in regular(proof/'clips.jsonl',128<<10).splitlines()];arms=[(e['clip'],'start' if e['phase']=='request' else 'end',e['runner']) for e in events if e['phase'] in ('request','result')];need(m['arms']==arms,'exact actual recorder/test arm epochs')
    checks=dict(experiment=EXPERIMENT,case=CASE,sourceSHA256=sha(source),buildSHA256=sha(buildraw),actualDirectEditorAndAtlas=True,actualOpticalAcceptance='pending',physicalHingeClaim=False,coldPersistenceClaim=False,strictCleanup=True)
    if complete:need(same(parse(regular(proof/'checks.json',16<<10)),checks),'exact actual A08 checks')
    else:need(d09.absent(proof/'checks.json'),'actual checks already exist');write(proof/'checks.json',checks)
    need({p.name for p in proof.iterdir() if p.suffix.lower() in ('.mp4','.mov','.m4v')}=={n+'.mp4' for n in CLIPS},'exact actual original movies');gate.CASES={CASE};gate.CLIPS=CLIPS;gate.MEMBERS=set(LIMITS);original=gate.verify(proof,case=CASE);need(original['mode']=='pre-seal','strict original sample gate mode');span=original_span(gate,proof,m,events);detail=dict(experiment=EXPERIMENT,case=CASE,originals=original['originals']);one='A08 ORIGINAL SAMPLE GATE OK ';two='A08 ORIGINAL GROSS SPAN OK ';lines=m['lines'];a=[(i,x[len(one):]) for i,x in enumerate(lines) if x.startswith(one)];b=[(i,x[len(two):]) for i,x in enumerate(lines) if x.startswith(two)]
    if complete:need(len(a)==len(b)==1 and m['cleanupIndex']<a[0][0]<b[0][0] and same(parse(a[0][1]),detail) and same(parse(b[0][1]),span),'actual strict original sample/span markers')
    else:need(not a and not b,'original gate already attempted');print(one+canonical(detail).decode(),flush=True);print(two+canonical(span).decode(),flush=True)
    return dict(identity=identity,case=CASE,source=build_summary,nativeTest=test,decoder=m['decoder'],arms=[dict(clip=n,phase=p,epoch=t) for n,p,t in arms],timedMarkers=m['times'],originals=original['originals'],grossSpan=span,actualDirectEditorAndAtlas=True,strictCleanup=True,actualOpticalAcceptance='pending',physicalHingeClaim=False,coldPersistenceClaim=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('prepare','generated-before','build-pins','record','gate','created','cleanup','build','boot','decoder'));p.add_argument('value',nargs='?');a=p.parse_args();root=Path.cwd().resolve();ref=git(root,'rev-parse','HEAD').decode().strip()
    if a.mode in ('prepare','generated-before','build-pins','record','gate'):
        need(a.value is None,'unexpected actual arg');{'prepare':prepare,'generated-before':generated_before,'build-pins':build_pins,'record':record,'gate':lambda r,f:binding(r,r/OUT,f,complete=False,live=True)}[a.mode](root,ref)
    elif a.mode in ('created','cleanup'):cleanup(root,a.mode,a.value)
    else:{'build':build,'boot':boot,'decoder':decoder}[a.mode](root,a.value)
