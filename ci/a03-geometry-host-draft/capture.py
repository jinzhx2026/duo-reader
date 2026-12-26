"""Dormant A03 exact single-phone capture adapter. No workflow or receipt registration."""
import hashlib,json,math,os,re,subprocess as sp,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
DRAFT=CI/'a03-geometry-native-draft'
OUT=Path('citation-proof')
CLIPS=('01-ltr','02-rtl')
CASES={'phone':'DuoReaderUITests/A03GeometryTests/testAsymmetricPhoneLTRAndRTL','fold':'DuoReaderUITests/A03GeometryTests/testAsymmetricFoldLTRAndRTLNotes'}
EXPERIMENT='actual-a03-rtl-geometry-v1'
GENERATED_SHA='7348890820a1c117a8c2a39a6497f941e0c4b4a2b0d2482b1129c452c082ddde'
PINS={
 'a03-geometry-native-draft/A03GeometryTests.swift':'2d4075edaba86d10ff7b4a6577444df5416ee94ecb4405f0d909c008789db16e',
 'a03-geometry-native-draft/fixture.patch':'d6ed64c249ef3484a40d8426e051d74fa8017061487c05008035a3824e7dcec1',
 'reader-tools-draft/reader-tools.patch':'d78cbb9a87eb8758e38b414de8d4185f2aa0b47ee6f5c973b4b9ebef5ddf5fd5',
 'reader-tools-rtl-followup/rtl-comparison.patch':'32f5226111704778bf560d9cf0595981628c86669c767da804f9075f8f30d98b',
 'record_phone_layout.py':'66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9',
 'record_shelf76.py':'ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c',
 'phone_decode.swift':'b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5',
 'd09_original_gate.py':'fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a',
 'original_sample_table.py':'85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5',
 'd09/d09.py':'af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22',
 'start-ab/ab.py':'9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2',
 'exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',
}
POST={
 'ReaderLayout':'833e5c771e77a8924e14a6cca8bf157911d4cbecee4c0fb9b0212a460acafc06',
 'ReaderScreen':'c2862ccf2417c1011a910e001abb9a146b69184cbca50119c70524da2ebf8832',
 'LeafReveal':'948860d9f7c396f939a62922d15288ca45f869d22b05f796177e919996be7993',
 'PaperTools':'c41520a086601fdf4e093d54c8b34255c8a84765ac4bb23a0135482bd3d5f9ed',
 'ContinuousReader':'7f2ab10e93712866d06366bd3636d7e049c7f29c6a9ad0354bf66a2920c46cea',
 'HingeBookWindow':'144173afa1a423c57e414d5edaaed24d69d2e4ccbfba0076eb5222b2d8fc6a3c',
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(s,a,b):
    need(s.count(a)==1,'exact source anchor drift');return s.replace(a,b,1)
SIGNAL='''    private func captureFolder() throws -> URL {
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        return folder
    }
    private func signal(_ folder: URL, _ clip: String, _ phase: String) throws {
        let file = folder.appendingPathComponent(clip + "." + phase)
        let epoch = Date().timeIntervalSince1970
        try Data(String(epoch).utf8).write(to: file, options: .atomic)
        print("A03_CAPTURE_ARM", clip, phase, epoch)
        let deadline = ProcessInfo.processInfo.systemUptime + 55
        while !FileManager.default.fileExists(atPath: file.appendingPathExtension("ack").path) {
            if ProcessInfo.processInfo.systemUptime > deadline {
                throw NSError(domain: "A03Recorder", code: 1)
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
    }
'''
def generate(source):
    need(sha(source.encode())==PINS['a03-geometry-native-draft/A03GeometryTests.swift'],'exact committed test required')
    old='    private func exercise(_ fixture: Fixture, flow: Bool) {'
    source=once(source,old,SIGNAL+'    private func exercise(_ fixture: Fixture, flow: Bool, folder: URL) throws {')
    source=once(source,'        let view=viewport(app,fixture)\n','        let view=viewport(app,fixture)\n        let clip = fixture.rtl ? "02-rtl" : "01-ltr"\n        try signal(folder, clip, "start")\n')
    source=once(source,'    }\n    func testAsymmetricPhoneLTRAndRTL() {','        try signal(folder, clip, "end")\n    }\n    func testAsymmetricPhoneLTRAndRTL() throws {\n        print("A03_CAPTURE_CASE", "'+CASES['phone']+'")\n        let folder = try captureFolder()')
    source=once(source,'    func testAsymmetricFoldLTRAndRTLNotes() {','    func testAsymmetricFoldLTRAndRTLNotes() throws {\n        print("A03_CAPTURE_CASE", "'+CASES['fold']+'")\n        let folder = try captureFolder()')
    for fold in ('false','true'):
        for rtl,flow in (('false','false'),('true','true')):
            s=f'        exercise(Fixture(fold:{fold},rtl:{rtl}),flow:{flow})'
            source=once(source,s,f'        try exercise(Fixture(fold:{fold},rtl:{rtl}),flow:{flow},folder:folder)')
    need(sha(source.encode())==GENERATED_SHA,'exact generated recording test drift')
    return source

def prepare():
    scope=['DuoReader','Config','Share','DuoReaderUITests','project.yml']
    need(sp.check_output(['git','ls-tree','HEAD','--',*scope])==sp.check_output(['git','ls-tree','1cede001a6f0767e31b81f4980e47b206ff31c60','--',*scope]),'formal product tree drift')
    need(not sp.check_output(['git','status','--porcelain','--untracked-files=all','--',*scope]),'dirty product tree')
    for path,digest in PINS.items():
        p=CI/path;need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==digest,'pinned input drift '+path)
    # Exact reviewed ordered A03 sources; no later product or unrelated edits.
    for name in ('reader-tools-draft/reader-tools.patch','reader-tools-rtl-followup/rtl-comparison.patch','a03-geometry-native-draft/fixture.patch'):
        p=CI/name
        sp.run(['git','apply','--check','--whitespace=error',str(p)],check=True)
        sp.run(['git','apply','--whitespace=error',str(p)],check=True)
    for name,digest in POST.items():need(sha(Path('DuoReader',name+'.swift').read_bytes())==digest,'A03 postimage drift '+name)
    target=Path('DuoReaderUITests/A03GeometryTests.swift');need(not target.exists() and not target.is_symlink(),'test exists')
    target.write_text(generate((DRAFT/'A03GeometryTests.swift').read_text()))
    # Same exact existing reviewed HEVC recorder changes; different honest arm names.
    rec=CI/'record_shelf76.py';code=rec.read_text()
    code=once(code,'event(name, "request", display=screen, runner=float(start.read_text()))','event(name, "request", display=screen, codec="hevc", runner=float(start.read_text()))')
    code=once(code,'"--codec=h264"','"--codec=hevc"');rec.write_text(code)
    dec=CI/'phone_decode.swift';code=dec.read_text()
    code=once(code,'["01-categories", "02-tools"]',json.dumps(CLIPS));code=once(code,'kCVPixelFormatType_32BGRA','kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange');dec.write_text(code)
    print('A03_CAPTURE_EXPERIMENT',EXPERIMENT,sha(target.read_bytes()),flush=True)

def modules():
    sys.path[:0]=[str(CI/'d09'),str(CI)]
    import d09,record_phone_layout as phone,record_shelf76 as recorder,d09_original_gate as gate
    return d09,phone,recorder,gate

def record(mode,bundle):
    need(mode in CASES,'unknown exact geometry case')
    d09,phone,recorder,_=modules()
    original=phone.wait_for
    def wait(test,folder,pattern,since):
        if pattern=='*/Documents/phone-layout-*/01-categories.start':pattern='*/Documents/phone-layout-*/01-ltr.start'
        return original(test,folder,pattern,since)
    phone.wait_for,phone.CASE,phone.NAMES=wait,CASES[mode],CLIPS
    sys.argv=['record_phone_layout.py',bundle]
    try:phone.main()
    finally:
        for stem in CLIPS:
            movie=OUT/(stem+'.mp4')
            if movie.is_file():recorder.event(stem,'original',sha256=d09.movie_digest(movie))

def arm_rows(log,case):
    lines=log.splitlines();need(lines.count('A03_CAPTURE_CASE '+case)==1,'missing exact actual XCTest marker')
    need(sum(x.startswith('A03_CAPTURE_CASE ') for x in lines)==1,'ambiguous actual XCTest marker')
    rows=[]
    for line in lines:
        if line.startswith('A03_CAPTURE_ARM '):
            parts=line.split();need(len(parts)==4,'invalid arm marker')
            t=float(parts[3]);need(math.isfinite(t),'invalid arm time');rows.append((parts[1],parts[2],t))
    need([(a,b) for a,b,_ in rows]==[(a,b) for a in CLIPS for b in ('start','end')],'wrong or repeated arm order')
    need(all(x[2]<y[2] for x,y in zip(rows,rows[1:])),'non-increasing arm timestamps')
    return rows

def gate(mode):
    need(mode in CASES,'unknown exact geometry case')
    d09,_,_,original=modules()
    need(d09.absent(OUT/'manifest.json'),'A03 pre-seal only; never relabel D09 receipt')
    log=d09.evidence_file(OUT/'run.log',8<<20).decode(errors='replace')
    generated=generate((DRAFT/'A03GeometryTests.swift').read_text())
    exp='A03_CAPTURE_EXPERIMENT '+EXPERIMENT+' '+sha(generated.encode())
    need(log.splitlines().count(exp)==1,'missing exact generated experiment')
    case=CASES[mode];arms=arm_rows(log,case)
    events=[json.loads(s,object_pairs_hook=d09.unique_pairs) for s in d09.evidence_file(OUT/'clips.jsonl',128<<10).decode().splitlines()]
    selected=[(e['clip'],'start' if e['phase']=='request' else 'end',e['runner']) for e in events if e['phase'] in ('request','result')]
    need(arms==selected,'actual test arm markers do not match original recorder')
    # Strict reviewed V2 cleanup: no old timeout relabel. Caller logs exact create UUID.
    def unique(prefix):
        rows=[s[len(prefix):] for s in log.splitlines() if s.startswith(prefix)];need(len(rows)==1,'missing or repeated '+prefix)
        return json.loads(rows[0],object_pairs_hook=d09.unique_pairs)
    created=unique('A03_CREATED ');closed=unique('A03_CLEANUP ');boot=unique('A03_BOOT ')
    need(boot.get('stage')=='boot-freshness','actual clean boot/freshness required')
    order=[next(i for i,line in enumerate(log.splitlines()) if line.startswith(prefix)) for prefix in ('A03_CREATED ','A03_BOOT ','A03_CAPTURE_CASE ','A03_CLEANUP ')]
    need(order==sorted(order) and len(set(order))==len(order),'boot/case/cleanup chronology')
    phone=d09.read_json(OUT/'phone.json');identity=dict(uuid=phone['udid'].lower(),runtime=phone['runtime'],experiment=EXPERIMENT)
    need(created==identity and set(closed)==set(identity)|{'report'} and all(closed[k]==v for k,v in identity.items()),'actual fresh UUID/cleanup mismatch')
    report={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
    need(json.dumps(closed['report'],sort_keys=True)==json.dumps(report,sort_keys=True),'strict cleanup failed')
    # Existing original sample verifier used unchanged in isolated process with
    # exact A03-only case/arm constants; no D09 manifest or Files claim.
    original.CASES=set(CASES.values());original.CLIPS=CLIPS
    original.MEMBERS={n+'.mp4' for n in CLIPS}|{'run.log','toolchain.txt','phone.json','displays.txt','clips.jsonl','checks.json','summary.json','pts.txt'}
    checks=dict(experiment=EXPERIMENT,case=case,syntheticGeometry=True,sensorEvidence=False,filesIngressEvidence=False,strictCleanup=True)
    need(d09.absent(OUT/'checks.json'),'checks already exist')
    (OUT/'checks.json').write_text(json.dumps(checks,sort_keys=True))
    result=original.verify(OUT,case=case)
    need(result['mode']=='pre-seal','wrong original gate mode')
    print('A03 ORIGINAL SAMPLE GATE OK',json.dumps(dict(experiment=EXPERIMENT,case=case,originals=result['originals']),sort_keys=True),flush=True)

def cleanup(mode,uid):
    sys.path.insert(0,str(CI/'exact-uuid-cleanup-v2-draft'))
    import cleanup as c
    identity=dict(uuid=c.identity(uid),runtime=c.RUNTIME,experiment=EXPERIMENT)
    if mode=='created':print('A03_CREATED',json.dumps(identity,sort_keys=True),flush=True);return
    r=c.cleanup(uid);print('A03_CLEANUP',json.dumps(dict(identity,report=r),sort_keys=True),flush=True)
    raise SystemExit(0 if r['cleanupConfirmed'] is True else 1)
if __name__=='__main__':
    args=sys.argv[1:]
    if args==['prepare']:prepare()
    elif len(args)==3 and args[0]=='record':record(args[1],args[2])
    elif len(args)==2 and args[0]=='gate':gate(args[1])
    elif len(args)==2 and args[0] in ('created','cleanup'):cleanup(*args)
    else:raise SystemExit(2)
