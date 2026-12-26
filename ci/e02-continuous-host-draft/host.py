"""E02 single actual curated Canvas recorder; exact derived test and private replay."""
import argparse,hashlib,importlib.util,json,math,os,plistlib,re,subprocess as sp,sys,types
from pathlib import Path
CI=Path(__file__).resolve().parents[1];DRAFT=CI/'e02-continuous-native-draft';HERE=Path(__file__).resolve().parent
OUT=Path('citation-proof');CASE='DuoReaderUITests/E02ContinuousNoteTests/testActualCanvasNoteSaveReflowColdReopen';EXPERIMENT='actual-e02-curated-continuous-note-v1';CLIPS=('01-note','02-reopen')
TEST_SHA='e36eb578899ea322eb7ae3152a87f910d7792f7aef4b355d2c865d2be9774fa6';GENERATED='cd4f84e7dcab05bcb89632a56000de230a806b9f3a98b02a57697d28c5bc6605'
REC_POST='e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02';DEC_POST='86834e4c0ce3d000a9969bb50d6bde2faaccf45847d343855cb5a598b7db655e'
PINS={'e02-continuous-native-draft/E02ContinuousNoteTests.swift':TEST_SHA,'e02-continuous-native-draft/canvas_probe.swift.txt':'675d487e93cde26924bed4ce04d264bb2732127cb6176aea16c196e17c4f17b2','e02-continuous-native-draft/prepare.py':'1173ccc97caa85fc8c6aaf5b081e543c5e302beec273e9d6a86bb9444f6cc183','e02-continuous-native-draft/verify_record.py':'d60d68d87e7485519bf8fd33bcc7a8a0bcace3e94d353cf7602b8ea80c32ddc9','record_phone_layout.py':'66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9','record_shelf76.py':'ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c','phone_decode.swift':'b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5','d09_original_gate.py':'fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a','original_sample_table.py':'85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5','d09/d09.py':'af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22','start-ab/ab.py':'9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2','exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','cancel-decoder-preflight-draft/decoder.py':'26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710','archive-live-generated-v5-draft/structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317'}
LIMITS={**{n+'.mp4':1024<<20 for n in CLIPS},'run.log':8<<20,'toolchain.txt':1024,'phone.json':4096,'displays.txt':256<<10,'clips.jsonl':128<<10,'checks.json':16<<10,'summary.json':2<<20,'pts.txt':4<<20,'created.json':4096,'native-tests.json':2<<20,'record.json':2<<20,'e02-record-binding.json':4096}
REPORT={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
FREEZE='ddc343e7588b15163ce095b8be16c9a2234762ca';FREEZE_TREE='a29f49d278fa0dd6fcdf6990e9bc154d10ad9c31';SOURCE_TREE='2f215f2c56b9b44061abb4c635968187e2636517'
PINS.update({'e02-continuous-native-draft/README.md':'71d7a67bebb7cb4ef67d748afb400061306bd165562cae8a90cb74243f5e8dec','e02-continuous-native-draft/test_draft.py':'9ebe44aeff895f68e76fcdbab51da4a0b44dd62157d23180bbd295d92343af53'})
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def same(a,b):return json.dumps(a,sort_keys=True,allow_nan=False,separators=(',',':'))==json.dumps(b,sort_keys=True,allow_nan=False,separators=(',',':'))
def regular(path):
    need(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1,'unsafe input '+str(path));return path.read_bytes()
def pinned(name,digest=None):
    raw=regular(CI/name);need(sha(raw)==(digest or PINS[name]),'source pin drift '+name);return raw
def once(s,a,b):
    need(s.count(a)==1,'exact recording source anchor drift');return s.replace(a,b,1)
def generate(raw):
    need(sha(raw)==TEST_SHA,'exact original UI test drift');s=raw.decode();sig=regular(HERE/'capture_signal.swift.txt');need(sha(sig)=='3e33a70bda30f76b54e616817751a1a120ec1f758fdd523e9dee9cec29d49e31','capture signal drift')
    s=once(s,'    func testActualCanvasNoteSaveReflowColdReopen() throws {',sig.decode()+'    func testActualCanvasNoteSaveReflowColdReopen() throws {\n        print("E02_CAPTURE_CASE", "'+CASE+'")\n        let folder = try captureFolder()\n        try signal(folder, "01-note", "start")')
    s=once(s,'        print("E02_ACTUAL_NOTE_REFLOW offset=12 original=1 font=22")','        print("E02_ACTUAL_NOTE_REFLOW offset=12 original=1 font=22")\n        try signal(folder, "01-note", "end")\n        try signal(folder, "02-reopen", "start")')
    s=once(s,'        print("E02_ACTUAL_NOTE_REOPENED offset=12 original=1 font=22")','        print("E02_ACTUAL_NOTE_REOPENED offset=12 original=1 font=22")\n        try signal(folder, "02-reopen", "end")')
    result=s.encode();need(sha(result)==GENERATED,'generated recording test drift');return result
def derive_capture():
    rec=pinned('record_shelf76.py').decode();rec=once(rec,'event(name, "request", display=screen, runner=float(start.read_text()))','event(name, "request", display=screen, codec="hevc", runner=float(start.read_text()))');rec=once(rec,'"--codec=h264"','"--codec=hevc"')
    dec=pinned('phone_decode.swift').decode();dec=once(dec,'["01-categories", "02-tools"]',json.dumps(CLIPS));dec=once(dec,'kCVPixelFormatType_32BGRA','kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange')
    need(sha(rec.encode())==REC_POST and sha(dec.encode())==DEC_POST,'exact HEVC postimage drift');return rec.encode(),dec.encode()
def source_modules():
    for n in ('E02ContinuousNoteTests.swift','canvas_probe.swift.txt','prepare.py','verify_record.py'):pinned('e02-continuous-native-draft/'+n)
    sys.path.insert(0,str(DRAFT));import prepare as p;import verify_record as v
    need(Path(p.__file__).resolve()==DRAFT/'prepare.py' and Path(v.__file__).resolve()==DRAFT/'verify_record.py','wrong exact E02 module')
    need(p.TEST_SHA==TEST_SHA and p.CASE==CASE and p.EXPERIMENT==EXPERIMENT,'exact original case identity');return p,v
def modules(prepared):
    for n in ('record_phone_layout.py','d09_original_gate.py','original_sample_table.py','d09/d09.py'):pinned(n)
    pinned('record_shelf76.py',REC_POST if prepared else PINS['record_shelf76.py'])
    pinned('phone_decode.swift',DEC_POST if prepared else PINS['phone_decode.swift'])
    sys.path[:0]=[str(CI/'d09'),str(CI)];import d09,record_phone_layout as phone,record_shelf76 as rec,d09_original_gate as original
    return d09,phone,rec,original
def verify_source_freeze(ref):
    need(re.fullmatch(r'[0-9a-f]{40}',ref) is not None,'exact E02 activation ref')
    def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(CI.parent),*a],timeout=30).decode().strip()
    need(git('rev-parse',FREEZE+'^{tree}')==FREEZE_TREE,'exact public E02 source freeze drift')
    git('merge-base','--is-ancestor',FREEZE,ref)
    need(git('ls-tree',ref,'--','ci/e02-continuous-native-draft')=='040000 tree '+SOURCE_TREE+'\tci/e02-continuous-native-draft','exact frozen E02 source inventory drift')
def prepare(ref):
    verify_source_freeze(ref)
    for n,h in PINS.items():pinned(n,h)
    p,_=source_modules();p.prepare(Path.cwd(),ref)
    # Only add the two recorder boundary handshakes to the exact newly prepared XCTest.
    target=Path(p.TEST);raw=regular(target);target.write_bytes(generate(raw));rec,dec=derive_capture();(CI/'record_shelf76.py').write_bytes(rec);(CI/'phone_decode.swift').write_bytes(dec)
    verify_generated(p,Path.cwd(),ref)
    print('E02_CAPTURE_EXPERIMENT',EXPERIMENT,GENERATED,flush=True)
def verify_generated(p,root,ref):
    need(regular(root/p.TEST)==generate(pinned('e02-continuous-native-draft/E02ContinuousNoteTests.swift')),'exact generated actual test drift')
    # Existing source verifier's only adapted input is the known recording-only test SHA.
    previous=p.TEST_SHA;need(previous==TEST_SHA,'unexpected original test identity')
    p.TEST_SHA=GENERATED
    try:p.verify_after(root,ref)
    finally:p.TEST_SHA=previous

def dump(path,obj):
    with path.open('x') as f:json.dump(obj,f,sort_keys=True)
def created(uid):
    pinned('exact-uuid-cleanup-v2-draft/cleanup.py');sys.path.insert(0,str(CI/'exact-uuid-cleanup-v2-draft'));import cleanup as c
    identity=dict(uuid=c.identity(uid),runtime=RUNTIME,experiment=EXPERIMENT);dump(OUT/'created.json',identity);print('E02_CREATED',json.dumps(identity,sort_keys=True),flush=True)
def cleanup(uid):
    pinned('exact-uuid-cleanup-v2-draft/cleanup.py');sys.path.insert(0,str(CI/'exact-uuid-cleanup-v2-draft'));import cleanup as c
    identity=dict(uuid=c.identity(uid),runtime=RUNTIME,experiment=EXPERIMENT);r=c.cleanup(uid);print('E02_CLEANUP',json.dumps(dict(identity,report=r),sort_keys=True),flush=True);need(same(r,REPORT),'strict exact UUID cleanup failed')
def record(bundle):
    d09,phone,rec,_=modules(True);original=phone.wait_for;confirm=phone.confirm;actual={}
    def wait(test,folder,pattern,since):
        if pattern=='*/Documents/phone-layout-*/01-categories.start':pattern='*/Documents/phone-layout-*/01-note.start'
        return original(test,folder,pattern,since)
    def checked(devices,udid,kind,model,ios):
        row=confirm(devices,udid,kind,model,ios);need(row.get('name')=='PhoneLayout','actual created phone name drift');actual.update(name=row['name'],udid=udid);return row
    phone.wait_for,phone.confirm,phone.CASE,phone.NAMES=wait,checked,CASE,CLIPS;sys.argv=['record_phone_layout.py',bundle]
    try:phone.main()
    finally:
        path=OUT/'phone.json'
        if path.is_file():
            data=d09.read_json(path,4096);need(data['udid']==actual.get('udid') and data['case']==CASE and 'name' not in data,'actual phone descriptor mismatch');data['name']=actual['name'];path.write_text(json.dumps(data,sort_keys=True))
        for name in CLIPS:
            movie=OUT/(name+'.mp4')
            if movie.is_file():rec.event(name,'original',sha256=d09.movie_digest(movie))
def decoder_helper():
    raw=pinned('cancel-decoder-preflight-draft/decoder.py');d=types.ModuleType('e02_exact_decoder');d.__file__=str(CI/'cancel-decoder-preflight-draft/decoder.py');exec(compile(raw,d.__file__,'exec'),d.__dict__);d.SOURCE_SHA=DEC_POST;return d
def decoder(mode):
    d=decoder_helper()
    if mode=='compile':d.compile_decoder(Path.cwd(),d.folder_from_env())
    elif mode=='decode':d.decode_originals(Path.cwd(),d.folder_from_env())
    else:raise ValueError('decoder mode')
def build(uid):
    d09,_,_,_=modules(True);need(d09.read_json(OUT/'created.json')==dict(uuid=uid.lower(),runtime=RUNTIME,experiment=EXPERIMENT),'build expected actual fresh device')
    d=decoder_helper();root=Path.cwd();d.exact_compile(['xcodegen','generate'],root,120)
    d.exact_compile(['xcodebuild','build-for-testing','-quiet','-scheme','DuoReader','-project','DuoReader.xcodeproj','-derivedDataPath','build','-destination','platform=iOS Simulator,id='+uid,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-'],root,1800)
def results():
    errors=[]
    for kind,name in (('summary','summary.json'),('tests','native-tests.json')):
        try:
            with (OUT/name).open('xb') as f:sp.run(['xcrun','xcresulttool','get','test-results',kind,'--path',str(OUT/'Phone.xcresult')],stdout=f,check=True,timeout=120)
        except (OSError,sp.SubprocessError) as e:errors.append(type(e).__name__)
    need(not errors,'bounded actual xcresult extraction failed')
def record_binding(ref):
    d09,_,_,_=modules(True);p,v=source_modules();pinned('archive-live-generated-v5-draft/structural.py')
    orig_verify=p.verify_after;orig_read=v.validate_record;selected=[]
    def verified(root,r):verify_generated_with_original(root,r,p,orig_verify)
    def read(raw):
        result=orig_read(raw);record=plistlib.loads(raw)[v.KEY];need(sha(record)==result['recordSHA256'],'actual selected record digest mismatch');selected.append(record);return result
    p.verify_after=verified;v.validate_record=read
    try:
        result=v.read_actual(Path.cwd(),ref,d09.read_json(OUT/'phone.json'),d09.read_json(OUT/'created.json'),d09.read_json(OUT/'summary.json'),d09.evidence_file(OUT/'native-tests.json',LIMITS['native-tests.json']),d09.evidence_file(OUT/'run.log',LIMITS['run.log']))
    finally:p.verify_after=orig_verify;v.validate_record=orig_read
    need(len(selected)==1,'missing exact actual selected record')
    with (OUT/'record.json').open('xb') as f:f.write(selected[0])
    dump(OUT/'e02-record-binding.json',result);print('E02_ACTUAL_RECORD_BINDING_OK',flush=True)
def verify_generated_with_original(root,ref,p,original):
    need(regular(root/p.TEST)==generate(pinned('e02-continuous-native-draft/E02ContinuousNoteTests.swift')),'generated test drift');previous=p.TEST_SHA;need(previous==TEST_SHA,'original UI identity drift');p.TEST_SHA=GENERATED
    try:original(root,ref)
    finally:p.TEST_SHA=previous

def check_values():return dict(experiment=EXPERIMENT,case=CASE,curatedContinuous=True,filesIngressEvidence=False,sensorEvidence=False,multipleNoteEvidence=False,strictCleanup=True)
def binding(root,ref,*,prepared,require_gate):
    verify_source_freeze(ref);d09,_,_,old=modules(prepared);p,v=source_modules();pinned('archive-live-generated-v5-draft/structural.py');generate(pinned('e02-continuous-native-draft/E02ContinuousNoteTests.swift'));root=Path(root)
    need(d09.absent(root/'manifest.json'),'historical receipt may not be relabelled')
    log=d09.evidence_file(root/'run.log',LIMITS['run.log']);v.check_log(log,ref);lines=log.decode('utf8','strict').splitlines()
    def one(prefix,exact=None):
        rows=[(i,x[len(prefix):]) for i,x in enumerate(lines) if x.startswith(prefix)];need(len(rows)==1,'missing or duplicate '+prefix)
        if exact is not None:need(rows[0][1]==exact,'wrong exact '+prefix)
        return rows[0]
    source_i,_=one('E02_SOURCE_BINDING ');exp_i,_=one('E02_CAPTURE_EXPERIMENT ',EXPERIMENT+' '+GENERATED)
    begin_i,_=one('D09 DECODER_PREFLIGHT_BEGIN','');compiled_i,compiled=one('D09 DECODER_PREFLIGHT_OK ')
    create_i,created=one('E02_CREATED ');boot_i,boot=one('E02_BOOT ');case_i,_=one('E02_CAPTURE_CASE ',CASE)
    record_i,_=one('E02_ACTUAL_RECORD_BINDING_OK','');decode_i,executed=one('D09 PREFLIGHT_DECODER_EXECUTED ');cleanup_i,closed=one('E02_CLEANUP ')
    stages=[source_i,exp_i,begin_i,compiled_i,create_i,boot_i,case_i,record_i,decode_i,cleanup_i];need(stages==sorted(set(stages)),'actual source/native/cleanup chronology')
    compiled=v.parse(compiled);executed=v.parse(executed)
    need(same(compiled,executed) and set(compiled)=={'source_sha256','toolchain_sha256','binary_sha256'} and compiled['source_sha256']==DEC_POST and compiled['toolchain_sha256']==sha(d09.evidence_file(root/'toolchain.txt',1024)) and re.fullmatch(r'[0-9a-f]{64}',compiled['binary_sha256']) is not None,'actual precompiled decoder binding')
    arms=[];arm_positions=[]
    for i,line in enumerate(lines):
        if line.startswith('E02_CAPTURE_ARM '):
            a=line.split();need(len(a)==4,'arm schema');t=float(a[3]);need(math.isfinite(t),'invalid arm time');arms.append((a[1],a[2],t));arm_positions.append(i)
    need([(a,b) for a,b,_ in arms]==[(a,b) for a in CLIPS for b in ('start','end')] and all(x[2]<y[2] for x,y in zip(arms,arms[1:])),'wrong arm order/time')
    note_positions=[one(x.split(' ')[0]+' ',x.split(' ',1)[1])[0] for x in v.MARKERS]
    need(case_i<arm_positions[0]<note_positions[0]<note_positions[1]<arm_positions[1]<arm_positions[2]<note_positions[2]<note_positions[3]<arm_positions[3]<record_i,'actual note/refont/cold arm chronology')
    events=[v.parse(x) for x in d09.evidence_file(root/'clips.jsonl',LIMITS['clips.jsonl']).decode().splitlines()]
    need(arms==[(e['clip'],'start' if e['phase']=='request' else 'end',e['runner']) for e in events if e['phase'] in ('request','result')],'actual original recorder arm mismatch')
    created,boot,closed=map(v.parse,(created,boot,closed));phone=d09.read_json(root/'phone.json',4096);identity=dict(uuid=phone['udid'].lower(),runtime=RUNTIME,experiment=EXPERIMENT)
    need(same(created,identity) and same(identity,d09.read_json(root/'created.json',4096)) and same(closed,dict(identity,report=REPORT)),'strict exact fresh UUID/cleanup')
    need(boot.get('stage')=='boot-freshness' and boot.get('uuid')==identity['uuid'] and boot.get('runtime')==RUNTIME,'actual boot freshness/identity missing');steps=boot.get('bootSteps',[]);names=[x.get('step') for x in steps]
    need(names in (['command','status','list','model','runtime','freshness'],['command','status','list','list-retry','model','runtime','freshness']),'actual boot stages missing')
    for step in steps:
        want='timeout' if step['step']=='list' and 'list-retry' in names else 'ok';need(step.get('status')==want or step['step']=='command' and step.get('status')=='nonzero','failed actual boot step')
        seconds=step.get('seconds');need(type(seconds) in (int,float) and math.isfinite(seconds) and seconds>=0,'invalid boot timing')
        if step['status']=='ok':need(type(step.get('code')) is int and step['code']==0,'wrong successful boot exit')
        elif step['status']=='nonzero':need(type(step.get('code')) is int and step['code']!=0,'wrong boot command exit')
    need(phone.get('name')=='PhoneLayout' and phone.get('case')==CASE and phone.get('runtime')==RUNTIME,'actual phone/case mismatch')
    summary=d09.read_json(root/'summary.json',LIMITS['summary.json']);v.actual_case(CI.parent,d09.evidence_file(root/'native-tests.json',LIMITS['native-tests.json']),summary,phone)
    record=d09.evidence_file(root/'record.json',LIMITS['record.json']);result=v.validate_record(plistlib.dumps({v.KEY:record}));expected=dict(experiment=EXPERIMENT,case=CASE,commit=ref,uuid=identity['uuid'],runtime=RUNTIME,**result)
    need(same(d09.read_json(root/'e02-record-binding.json',4096),expected),'actual selected persisted record binding mismatch')
    need(same(d09.read_json(root/'checks.json',LIMITS['checks.json']),check_values()),'wrong E02 admission checks')
    old.CASES={CASE};old.CLIPS=CLIPS;old.MEMBERS=set(LIMITS);original=old.verify(root,case=CASE)
    need(original['mode']=='pre-seal','wrong original gate mode');gate=dict(experiment=EXPERIMENT,case=CASE,originals=original['originals'])
    if require_gate:
        gate_i,raw=one('E02 ORIGINAL SAMPLE GATE OK ');need(cleanup_i<gate_i and same(v.parse(raw),gate),'original gate marker mismatch')
    else:need(not any(x.startswith('E02 ORIGINAL SAMPLE GATE ') for x in lines),'original gate already attempted')
    return dict(identity,case=CASE,record=expected,originals=original['originals'],decoder=compiled,arms=[dict(clip=a,phase=b,epoch=t) for a,b,t in arms],strictCleanup=True),gate

def gate(ref):
    dump(OUT/'checks.json',check_values());_,value=binding(OUT,ref,prepared=True,require_gate=False);print('E02 ORIGINAL SAMPLE GATE OK',json.dumps(value,sort_keys=True),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('mode',choices=('prepare','created','cleanup','record','compile','decode','build','results','record-binding','gate'));a.add_argument('value',nargs='?');x=a.parse_args()
    if x.mode in ('compile','decode'):need(x.value is None,'unexpected decoder argument');decoder(x.mode)
    elif x.mode=='results':need(x.value is None,'unexpected results argument');results()
    else:need(x.value is not None,'missing exact argument');{'prepare':prepare,'created':created,'cleanup':cleanup,'record':record,'build':build,'record-binding':record_binding,'gate':gate}[x.mode](x.value)
