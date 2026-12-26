"""Dormant A07 actual phone runner: exact combined35 product, passive UI marks."""
import argparse,hashlib,importlib.util,json,math,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
DIR=Path("ci/a07-progress-native-v2-draft")
ROOT=Path.cwd()
OUT=Path("citation-proof")
TEST=Path("DuoReaderUITests/ProgressRotationTests.swift")
DRAFT=Path("ci/a07-progress-preview-draft/ProgressRotationTests.swift")
CASE="DuoReaderUITests/ProgressRotationTests/testRealPhoneScrubRotationCancelConfirmAndReopen"
EXPERIMENT="actual-a07-progress-orientation-v2"
CLIPS=("01-cancel","02-confirm")
STAGES=("initial","manual-cancel","landscape-cancel","portrait-cancel","history-one","confirm-twelve","history-two","reopen-twelve","reopen-history-two")
STAGE_CLIPS=(STAGES[:5],STAGES[5:])
FINAL_MAP="8297fbe093866984bd12f96c6794d5726e82e2f1ad7e0cf604cc7254e9765e06"
GENERATED="842c128b42a6967b5401158b058ca49112e529f9de0b22439e2101ed636c1aa9"
SOURCE_SHA="6ea3beac17ce130c4a5b564d3bb2902610e7b16c85684a56f5b0cffebfc51e8e"
PINS={
str(DRAFT):"13a2ce356c94b739a5047b8aff32deb579ea04daaf6c744d23b333be1d256b17",
"ci/combined35-compile-draft/run.py":"19d5b0f81ff80fc7697ad143f4b2cc325fa1cf7e9c4a3b6580e9ab0db8f18fe8",
"ci/combined35-compile-draft/check.py":"86581f0944f1df87f21260de91ebacf4caf3f8567a80ab040765daa52592c73a",
"ci/combined35-compile-draft/manifest.json":"5cb0ba4cec2546ba3c44471f2588cb10f8329af4e5c445fe1ef2e8c49f9af261",
"ci/modular-compile-final-audit-draft/audit.py":"17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927",
"ci/cancel-decoder-preflight-draft/decoder.py":"26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710",
"ci/record_phone_layout.py":"66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9",
"ci/record_shelf76.py":"ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c",
"ci/phone_decode.swift":"b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5",
"ci/d09_original_gate.py":"fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
"ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
"ci/d09/d09.py":"af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22",
"ci/start-ab/ab.py":"9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2",
"ci/exact-uuid-cleanup-v2-draft/cleanup.py":"1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f",
"ci/strict-swift-filelist-draft/filelist.py":"920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d",
}
def need(ok,why):
    if not ok:raise RuntimeError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def regular(p):
    s=p.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1,"unsafe file "+str(p))
    return p.read_bytes()
def once(s,a,b):
    need(s.count(a)==1,"exact A07 source anchor drift "+a[:50]);return s.replace(a,b)
def load(root,path,name):
    p=root/path;need(sha(regular(p))==PINS[str(path)],"reviewed input drift "+str(path))
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
SIGNALS='''    private func folder() throws -> URL {
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        return folder
    }
    private func signal(_ folder: URL, _ clip: String, _ phase: String) throws {
        let file = folder.appendingPathComponent(clip + "." + phase)
        let epoch = Date().timeIntervalSince1970
        try Data(String(epoch).utf8).write(to: file, options: .atomic)
        print("A07_CAPTURE_ARM", clip, phase, epoch)
        let deadline = ProcessInfo.processInfo.systemUptime + 55
        while !FileManager.default.fileExists(atPath: file.appendingPathExtension("ack").path) {
            if ProcessInfo.processInfo.systemUptime > deadline {
                throw NSError(domain: "A07Recorder", code: 1)
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
    }
    private func mark(_ stage: String) {
        print("A07_STAGE", stage, Date().timeIntervalSince1970)
    }
'''
def generate(raw):
    need(sha(raw)==PINS[str(DRAFT)],"original A07 test drift")
    s=raw.decode()
    s=once(s,"    func testRealPhoneScrubRotationCancelConfirmAndReopen() throws {\n",SIGNALS+"    func testRealPhoneScrubRotationCancelConfirmAndReopen() throws {\n        let capture = try folder()\n        print(\"A07_CAPTURE_CASE\", \""+CASE+"\")\n")
    # Only observe the exact original successful UI operations, no injected state.
    old='''        openBook()
        verify(1, landscape: false)
        scrub()
        tap(app.buttons["取消"])
        XCTAssertTrue(slider.waitForNonExistence(timeout: 12))
        verify(1, landscape: false)
        scrub()
        device.orientation = .landscapeLeft
        XCTAssertTrue(slider.waitForNonExistence(timeout: 20))
        verify(1, landscape: true)
        scrub()
        device.orientation = .portrait
        XCTAssertTrue(slider.waitForNonExistence(timeout: 20))
        verify(1, landscape: false)
        atlas(1)
        scrub()
        tap(app.buttons["完成"])
        XCTAssertTrue(slider.waitForNonExistence(timeout: 12))
        verify(12, landscape: false)
        atlas(2)
        app.terminate()
        openBook()
        verify(12, landscape: false)
        atlas(2)
'''
    new='''        openBook()
        try signal(capture, "01-cancel", "start")
        verify(1, landscape: false)
        mark("initial")
        scrub()
        tap(app.buttons["取消"])
        XCTAssertTrue(slider.waitForNonExistence(timeout: 12))
        verify(1, landscape: false)
        mark("manual-cancel")
        scrub()
        device.orientation = .landscapeLeft
        XCTAssertTrue(slider.waitForNonExistence(timeout: 20))
        verify(1, landscape: true)
        mark("landscape-cancel")
        scrub()
        device.orientation = .portrait
        XCTAssertTrue(slider.waitForNonExistence(timeout: 20))
        verify(1, landscape: false)
        mark("portrait-cancel")
        atlas(1)
        mark("history-one")
        try signal(capture, "01-cancel", "end")
        try signal(capture, "02-confirm", "start")
        scrub()
        tap(app.buttons["完成"])
        XCTAssertTrue(slider.waitForNonExistence(timeout: 12))
        verify(12, landscape: false)
        mark("confirm-twelve")
        atlas(2)
        mark("history-two")
        app.terminate()
        openBook()
        verify(12, landscape: false)
        mark("reopen-twelve")
        atlas(2)
        mark("reopen-history-two")
        try signal(capture, "02-confirm", "end")
'''
    return once(s,old,new).encode()
def decoder_source(raw):
    need(sha(raw)==PINS["ci/phone_decode.swift"],"original decoder drift")
    return once(once(raw.decode(),'["01-categories", "02-tools"]',json.dumps(CLIPS)),
                "kCVPixelFormatType_32BGRA","kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange").encode()
def material(root,ref):
    c=load(root,"ci/combined35-compile-draft/check.py","combined35_a07")
    third,prior,old,follow,m,g,first=c.load(root,ref)
    initial,final=follow.reconstruct(root,ref)
    need(len(initial)==len(final)==35 and sha(canonical({n:sha(v) for n,v in final.items()}))==FINAL_MAP,"exact complete combined35 source")
    return old,follow,g,initial,final
def prepare(root,ref):
    need(not sp.check_output(["git","status","--short","--untracked-files=all"],cwd=root),"clean disposable checkout required")
    for p,h in PINS.items():need(sha(regular(root/p))==h,"pinned source drift "+p)
    for mode in ("check","prepare"):sp.run([sys.executable,"-I","-B","ci/combined35-compile-draft/run.py",mode,"--ref",ref],cwd=root,check=True)
    old,follow,g,initial,final=material(root,ref)
    old.verify_prepared(root,ref,follow,g)
    target=root/TEST
    need(not target.exists() and not target.is_symlink(),"A07 test path already exists")
    generated=generate(regular(root/DRAFT));need(sha(generated)==GENERATED,"generated test digest")
    target.write_bytes(generated);target.chmod(0o644)
    rec=root/"ci/record_shelf76.py";raw=regular(rec).decode()
    rec.write_text(once(once(raw,'event(name, "request", display=screen, runner=float(start.read_text()))','event(name, "request", display=screen, codec="hevc", runner=float(start.read_text()))'),'"--codec=h264"','"--codec=hevc"'))
    dec=root/"ci/phone_decode.swift";source=decoder_source(regular(dec));need(sha(source)==SOURCE_SHA,"prepared decoder digest");dec.write_bytes(source)
    print("A07_CAPTURE_EXPERIMENT",EXPERIMENT,GENERATED,FINAL_MAP,flush=True)
def decoder(root):
    d=load(root,"ci/cancel-decoder-preflight-draft/decoder.py","a07_decoder")
    need(d.COMPILE_TIMEOUT==300 and d.DECODE_TIMEOUT==420,"decoder limits")
    d.SOURCE_SHA=SOURCE_SHA;return d
def generated_scope(root,ref):
    _,_,g,initial,final=material(root,ref)
    initial[str(TEST)]=None;final[str(TEST)]=generate(regular(root/DRAFT))
    need(sha(final[str(TEST)])==GENERATED,"exact A07 test")
    audit=load(root,"ci/modular-compile-final-audit-draft/audit.py","a07_audit")
    class Proxy:
        def __getattr__(self,n):return getattr(g,n)
        def reconstruct(self,*a):return initial,final
    audit.gate=Proxy()
    return final,audit.verify(root,ref)
def verify_built(root,ref,report=True):
    final,plists=generated_scope(root,ref)
    build=root/"build"/"Build";products=build/"Products"/"Debug-iphonesimulator";app=products/"DuoReader.app"
    for p in (app/"DuoReader",app/"PlugIns/BookShare.appex/BookShare"):
        need(p.is_file() and p.stat().st_size>0,"missing native compiled product")
    need(any(p.is_file() and p.stat().st_size>0 for p in products.rglob("DuoReaderUITests.xctest/DuoReaderUITests")),"missing native test binary")
    f=load(root,"ci/strict-swift-filelist-draft/filelist.py","a07_exact_filelists")
    filelists=f.verify(root,final,build/"Intermediates.noindex")
    if report:
        print("A07_COMPILED_SOURCE_BOUND",FINAL_MAP,GENERATED,flush=True)
        print("A07_COMPILED_PLISTS",json.dumps(plists,sort_keys=True),flush=True)
        print("A07_COMPILED_FILELISTS",json.dumps(filelists,sort_keys=True),flush=True)
    return plists,filelists
def verify_final(root,ref):
    log=regular(root/OUT/"run.log").decode("utf8","strict").splitlines()
    rows=[x[len("A07_COMPILED_PLISTS "):] for x in log if x.startswith("A07_COMPILED_PLISTS ")]
    need(len(rows)==1,"missing or repeated built plist binding")
    listed=[x[len("A07_COMPILED_FILELISTS "):] for x in log if x.startswith("A07_COMPILED_FILELISTS ")]
    need(len(listed)==1,"missing or repeated built filelist binding")
    plists,filelists=verify_built(root,ref,False)
    need(canonical(plists)==canonical(json.loads(rows[0])),"generated plist bytes changed during native")
    need(canonical(filelists)==canonical(json.loads(listed[0])),"compiler filelists changed during native")
    print("A07_FINAL_SOURCE_BOUND",FINAL_MAP,GENERATED,json.dumps(plists,sort_keys=True),flush=True)
    print("A07_FINAL_FILELISTS",json.dumps(filelists,sort_keys=True),flush=True)
def modules(root):
    sys.path[:0]=[str(root/"ci/d09"),str(root/"ci")]
    import d09,record_phone_layout as phone,record_shelf76 as recorder,d09_original_gate as original
    return d09,phone,recorder,original
def record(root,bundle):
    d09,phone,recorder,_=modules(root);wait=phone.wait_for
    def changed(test,folder,pattern,since):
        if pattern=="*/Documents/phone-layout-*/01-categories.start":pattern="*/Documents/phone-layout-*/01-cancel.start"
        return wait(test,folder,pattern,since)
    phone.wait_for,phone.CASE,phone.NAMES=changed,CASE,CLIPS
    sys.argv=["record_phone_layout.py",bundle]
    try:phone.main()
    finally:
        for name in CLIPS:
            movie=OUT/(name+".mp4")
            if movie.is_file():recorder.event(name,"original",sha256=d09.movie_digest(movie))
def cleanup(root,mode,uid):
    c=load(root,"ci/exact-uuid-cleanup-v2-draft/cleanup.py","a07_cleanup")
    identity=dict(uuid=c.identity(uid),runtime=c.RUNTIME,experiment=EXPERIMENT)
    if mode=="created":print("A07_CREATED",json.dumps(identity,sort_keys=True),flush=True);return
    report=c.cleanup(uid);print("A07_CLEANUP",json.dumps(dict(identity,report=report),sort_keys=True),flush=True)
    raise SystemExit(0 if report["cleanupConfirmed"] is True else 1)
def binding(root,proof,require_gate):
    # Private replay recomputes exact test and frozen source-map identity
    # from reviewed support, not merely the supplied run log marker.
    need(sha(generate(regular(root/DRAFT)))==GENERATED,"replay generated test drift")
    manifest=regular(root/"ci/combined35-compile-draft/manifest.json")
    need(sha(manifest)==PINS["ci/combined35-compile-draft/manifest.json"] and sha(canonical(json.loads(manifest)["final"]))==FINAL_MAP,"replay combined35 source map")
    for p in ("ci/d09_original_gate.py","ci/original_sample_table.py","ci/d09/d09.py","ci/record_phone_layout.py"):
        need(sha(regular(root/p))==PINS[p],"replay original verifier input "+p)
    d09,_,_,original=modules(root);proof=Path(proof)
    log=d09.evidence_file(proof/"run.log",8<<20).decode("utf8","strict").splitlines()
    def unique(prefix,exact=None):
        rows=[(i,x[len(prefix):]) for i,x in enumerate(log) if x.startswith(prefix)]
        need(len(rows)==1,"missing or repeated "+prefix)
        if exact is not None:need(rows[0][1]==exact,"identity mismatch "+prefix)
        return rows[0]
    exp=unique("A07_CAPTURE_EXPERIMENT ",EXPERIMENT+" "+GENERATED+" "+FINAL_MAP)
    begin=unique("D09 DECODER_PREFLIGHT_BEGIN","")
    comp=unique("D09 DECODER_PREFLIGHT_OK ");created=unique("A07_CREATED ")
    build=unique("A07_COMPILED_SOURCE_BOUND ",FINAL_MAP+" "+GENERATED)
    plist=unique("A07_COMPILED_PLISTS ");plist_hashes=json.loads(plist[1])
    need(set(plist_hashes)=={"Config/Reader.plist","Config/Share.plist"} and all(re.fullmatch("[0-9a-f]{64}",v) is not None for v in plist_hashes.values()),"generated plist identities")
    lists=unique("A07_COMPILED_FILELISTS ");filelists=json.loads(lists[1])
    need(set(filelists)=={"DuoReader","DuoReaderUITests"},"exact compiled target lists")
    for target,count in (("DuoReader",34),("DuoReaderUITests",2)):
        row=filelists[target]
        need(set(row)=={"required","matchingFileSHA256"} and type(row["required"]) is int and row["required"]==count and isinstance(row["matchingFileSHA256"],list) and row["matchingFileSHA256"] and all(re.fullmatch(r"[0-9a-f]{64}",v) for v in row["matchingFileSHA256"]),"exact native filelist count/digest")
    boot=unique("A07_BOOT ");case=unique("A07_CAPTURE_CASE ",CASE)
    decode=unique("D09 PREFLIGHT_DECODER_EXECUTED ");closed=unique("A07_CLEANUP ")
    final=unique("A07_FINAL_SOURCE_BOUND ",FINAL_MAP+" "+GENERATED+" "+json.dumps(plist_hashes,sort_keys=True))
    final_lists=unique("A07_FINAL_FILELISTS ",json.dumps(filelists,sort_keys=True))
    order=[x[0] for x in (exp,begin,comp,created,build,plist,lists,boot,case,decode,closed,final,final_lists)]
    need(order==sorted(set(order)),"A07 compile/boot/case/cleanup chronology")
    toolchain=d09.evidence_file(proof/"toolchain.txt",1024)
    cb=json.loads(comp[1]);need(cb==json.loads(decode[1]) and set(cb)=={"source_sha256","toolchain_sha256","binary_sha256"} and cb["source_sha256"]==SOURCE_SHA and cb["toolchain_sha256"]==sha(toolchain) and re.fullmatch("[0-9a-f]{64}",cb["binary_sha256"]) is not None,"decoder binding")
    arms=[];marks=[]
    for i,line in enumerate(log):
        if line.startswith("A07_CAPTURE_ARM "):
            x=line.split();need(len(x)==4,"arm marker");arms.append((i,x[1],x[2],float(x[3])))
        if line.startswith("A07_STAGE "):
            x=line.split();need(len(x)==3,"stage marker");marks.append((i,x[1],float(x[2])))
    need([(x[1],x[2]) for x in arms]==[(n,p) for n in CLIPS for p in ("start","end")] and tuple(x[1] for x in marks)==STAGES,"exact progress UI marks")
    need(all(math.isfinite(x[-1]) for x in arms+marks) and case[0]<arms[0][0]<arms[-1][0]<decode[0],"actual arms order")
    for i,expected in enumerate(STAGE_CLIPS):
        start,end=arms[2*i:2*i+2];subset=[m for m in marks if m[1] in expected]
        need(all(start[0]<x[0]<end[0] and start[-1]<x[-1]<end[-1] for x in subset) and all(a[-1]<b[-1] for a,b in zip(subset,subset[1:])),"progress marks outside capture")
    events=[json.loads(s,object_pairs_hook=d09.unique_pairs) for s in d09.evidence_file(proof/"clips.jsonl",128<<10).decode().splitlines()]
    need([(x[1],x[2],x[3]) for x in arms]==[(e["clip"],"start" if e["phase"]=="request" else "end",e["runner"]) for e in events if e["phase"] in ("request","result")],"arms/recorder identity mismatch")
    b=json.loads(boot[1]);steps=b.get("bootSteps",[]);names=[x.get("step") for x in steps]
    need(b.get("stage")=="boot-freshness" and names in (["command","status","list","model","runtime","freshness"],["command","status","list","list-retry","model","runtime","freshness"]),"actual boot stages")
    for step in steps:
        want="timeout" if step["step"]=="list" and "list-retry" in names else "ok"
        need(step.get("status")==want or step["step"]=="command" and step.get("status")=="nonzero","failed boot stage")
    phone=d09.read_json(proof/"phone.json");identity=dict(uuid=phone["udid"].lower(),runtime=phone["runtime"],experiment=EXPERIMENT)
    report={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
    need(canonical(json.loads(created[1]))==canonical(identity) and canonical(json.loads(closed[1]))==canonical(dict(identity,report=report)),"exact UUID cleanup")
    checks=dict(experiment=EXPERIMENT,case=CASE,sourceMap=FINAL_MAP,generatedTest=GENERATED,strictCleanup=True,normalPhoneUI=True)
    need(canonical(d09.read_json(proof/"checks.json"))==canonical(checks),"actual source/route checks")
    original.CASES={CASE};original.CLIPS=CLIPS
    original.MEMBERS={n+".mp4" for n in CLIPS}|{"run.log","toolchain.txt","phone.json","displays.txt","clips.jsonl","checks.json","summary.json","pts.txt"}
    result=original.verify(proof,case=CASE)
    need(result["mode"]=="pre-seal","old manifest prohibited")
    # Independent metadata plausibility only, exact K2/D06 two-second
    # lower/upper tolerance, no optical timestamp assertion or repair.
    decoded=original.decoder_rows(d09.evidence_file(proof/"pts.txt",4<<20));coverage={}
    for i,name in enumerate(CLIPS):
        ev=[e for e in events if e["clip"]==name]
        request,ready,stop=(float(ev[j]["epoch"]) for j in (0,1,4))
        relevant=[t for _,stage,t in marks if stage in STAGE_CLIPS[i]]
        need(ready<=min(relevant),"progress UI mark before actual recorder ready")
        values=decoded[name];first=values[0];span=values[-1]-first
        minimum=max(0.,max(relevant)-ready-2.);maximum=stop-request+2.
        need(-.01<=first<=1. and span>0 and minimum<=span<=maximum,"original duration incompatible with required progress UI interval "+name)
        coverage[name]=dict(firstPTS=first,decodedSpan=span,minimumDuration=minimum,maximumDuration=maximum,toleranceSeconds=2.)
    if require_gate:
        marker=unique("A07 ORIGINAL SAMPLE GATE OK ");spanmark=unique("A07 ORIGINAL SPAN PLAUSIBILITY OK ")
        need(final_lists[0]<marker[0]<spanmark[0] and canonical(json.loads(marker[1]))==canonical(result["originals"]) and canonical(json.loads(spanmark[1]))==canonical(coverage),"actual original gate/span marker")
    return dict(identity,sourceMap=FINAL_MAP,generatedTest=GENERATED,decoder=cb,generatedPlists=plist_hashes,filelists=filelists,marks=[dict(stage=n,epoch=t) for _,n,t in marks],originals=result["originals"],coverage=coverage)
def gate(root):
    checks=dict(experiment=EXPERIMENT,case=CASE,sourceMap=FINAL_MAP,generatedTest=GENERATED,strictCleanup=True,normalPhoneUI=True)
    with (OUT/"checks.json").open("x") as f:json.dump(checks,f,sort_keys=True)
    out=binding(root,OUT,False);print("A07 ORIGINAL SAMPLE GATE OK",json.dumps(out["originals"],sort_keys=True),flush=True)
    print("A07 ORIGINAL SPAN PLAUSIBILITY OK",json.dumps(out["coverage"],sort_keys=True),flush=True)
def run_disposable(root,ref):
    need(re.fullmatch("[0-9a-f]{40}",ref) is not None and sp.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip()==ref,"exact activation ref")
    need(not (root/OUT).exists() and not (root/OUT).is_symlink(),"old evidence prohibited")
    d=decoder(root)
    with tempfile.TemporaryDirectory(prefix="a07-native-") as t:
        env=dict(os.environ,**{d.ENV:str(Path(t).resolve()/"decoder"),"A07_PREP_LOG":str(Path(t).resolve()/"prepare.log")})
        Path(env[d.ENV]).mkdir(mode=0o700)
        sp.run(["bash",str(DIR/"run.sh"),ref],cwd=root,env=env,check=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("run-disposable","prepare","verify-built","verify-final","compile","decode","record","created","cleanup","gate"));p.add_argument("value",nargs="?");a=p.parse_args()
    if a.mode=="run-disposable":run_disposable(ROOT,a.value)
    elif a.mode=="prepare":prepare(ROOT,a.value)
    elif a.mode=="verify-built":verify_built(ROOT,a.value)
    elif a.mode=="verify-final":verify_final(ROOT,a.value)
    elif a.mode=="compile":d=decoder(ROOT);d.compile_decoder(ROOT,d.folder_from_env())
    elif a.mode=="decode":d=decoder(ROOT);d.decode_originals(ROOT,d.folder_from_env())
    elif a.mode=="record":record(ROOT,a.value)
    elif a.mode in ("created","cleanup"):cleanup(ROOT,a.mode,a.value)
    else:gate(ROOT)
