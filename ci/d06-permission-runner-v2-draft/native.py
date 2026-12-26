"""D06 actual permission runner, exact source binder and original gate."""
import argparse,hashlib,importlib.util,json,math,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
DIR="ci/d06-permission-runner-v2-draft";SOURCE="ci/d06-permission-native-draft"
FREEZE="7d1fa7d6e941f94b96b3d48afc6b6696b7855932";TREE="3732012a8f00f36114c891ee0dc4e56ca253dea7"
CASE="DuoReaderUITests/D06PermissionTests/testRealOSLocationDenialAndSourceReopen"
EXPERIMENT="d06-real-os-location-denial-v2"
CLIPS=("01-permission","02-reopen")
OUT=Path("citation-proof")
GENERATED="f42bf6829c8e085c0dd790336925eed4992606c49d1773779e880766712c283e"
MAP="95b503f8d4e004bad449d29dd5bfc5bb773a4c77fa09c3c424d9b5595f6e7c0a"
DECODE="bec0295809a5e7321fb53b2539bc04485158d2d38fc759f986c1eb8fda14915b"
REC="e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02"
PINS={
SOURCE+"/prepare.py":"0e18176c5b5f5b66a297a709699f343770b4d7eb25316c0b6dc62d7c7ced4883",
SOURCE+"/D06PermissionTests.swift":"5b140f7e574c2e401f5773d8485e593d712c361aab2df47f533912cf545661dd",
SOURCE+"/audit.py":"389ba2f491f31a79c1a416d886acf01027c2969a91d23699ae9a268238a3b0fb",
SOURCE+"/README.md":"db7a5cafbbfadebe4378124346ce173080f56e7f03ff9e9fc03c0d2bc0572861",
SOURCE+"/test_candidate.py":"4fc81c31a402da851aa0cbe0a21868e6aa75a0ea15a5b27f8ecfd5d233e26a9f",
"ci/record_shelf76.py":"ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c",
"ci/phone_decode.swift":"b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5",
"ci/record_phone_layout.py":"66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9",
"ci/start-ab/ab.py":"9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2",
"ci/d09/d09.py":"af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22",
"ci/d09_original_gate.py":"fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
"ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
"ci/cancel-decoder-preflight-draft/decoder.py":"26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710",
"ci/exact-uuid-cleanup-v2-draft/cleanup.py":"1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f",
"ci/modular-compile-final-audit-draft/audit.py":"17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927",
"ci/strict-swift-filelist-draft/filelist.py":"920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d",
"ci/a06-owned-cold-native-draft/bound.py":"a70e2a320f55e7fce85b7f15d58e25b17b0544208e39b0e3bd8c29c1758072a3",
}
CLEAN={"steps":{"shutdown":"ok","delete":"ok","cleanupVerify":"ok"},"observations":{"cleanupVerify":"absent"},"shutdownConfirmed":True,"deleteConfirmed":True,"shutdownStateObserved":False,"cleanupAbsenceConfirmed":True,"cleanupConfirmed":True}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=60)
def regular(path,limit=8<<20):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,"unsafe evidence")
        v=f.read(limit+1);b=os.fstat(f.fileno());need(len(v)==a.st_size==b.st_size and a.st_mtime_ns==b.st_mtime_ns and a.st_ctime_ns==b.st_ctime_ns,"changed evidence");return v
def pin(root,path,ref=None):
    raw=regular(root/path);need(sha(raw)==PINS[path],"exact input "+path)
    if ref:need(sha(git(root,"show",ref+":"+path))==PINS[path],"exact committed input "+path)
    return raw
def module(root,path,name):
    pin(root,path);s=importlib.util.spec_from_file_location(name,root/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def once(s,a,b):
    need(s.count(a)==1,"exact capture anchor drift");return s.replace(a,b)
SIGNAL='''    private func recorderFolder() throws -> URL {
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        return folder
    }
    private func signal(_ folder: URL, _ clip: String, _ phase: String) throws {
        let file = folder.appendingPathComponent(clip + "." + phase)
        XCTAssertFalse(FileManager.default.fileExists(atPath: file.path))
        let epoch = Date().timeIntervalSince1970
        try Data(String(epoch).utf8).write(to: file, options: .atomic)
        print("D06_CAPTURE_ARM", clip, phase, epoch)
        let deadline = ProcessInfo.processInfo.systemUptime + 55
        while !FileManager.default.fileExists(atPath: file.appendingPathExtension("ack").path) {
            if ProcessInfo.processInfo.systemUptime > deadline {
                XCTFail("Actual recorder did not acknowledge")
                throw NSError(domain: "D06Recorder", code: 1)
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
    }
'''
def generate(raw):
    need(sha(raw)==PINS[SOURCE+"/D06PermissionTests.swift"],"original UI fixture drift")
    s=raw.decode()
    a="    func testRealOSLocationDenialAndSourceReopen() throws {\n"
    s=once(s,a,SIGNAL+a+'        let capture = try recorderFolder()\n        print("D06_CAPTURE_CASE", "'+CASE+'")\n')
    s=once(s,'        try tap(app.buttons["library-store"], "real store")','        try signal(capture, "01-permission", "start")\n        try tap(app.buttons["library-store"], "real store")')
    s=once(s,'        try close("first-close")','        try close("first-close")\n        try signal(capture, "01-permission", "end")\n        try signal(capture, "02-reopen", "start")')
    s=once(s,'        try close("second-close")','        try close("second-close")\n        try signal(capture, "02-reopen", "end")')
    return s.encode()
def capture(root,ref):
    rec=git(root,"show",ref+":ci/record_shelf76.py")
    dec=git(root,"show",ref+":ci/phone_decode.swift")
    need(sha(rec)==PINS["ci/record_shelf76.py"] and sha(dec)==PINS["ci/phone_decode.swift"],"exact capture originals")
    rec=once(once(rec.decode(),'event(name, "request", display=screen, runner=float(start.read_text()))','event(name, "request", display=screen, codec="hevc", runner=float(start.read_text()))'),'"--codec=h264"','"--codec=hevc"').encode()
    dec=once(once(dec.decode(),'["01-categories", "02-tools"]',json.dumps(CLIPS)),"kCVPixelFormatType_32BGRA","kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange").encode()
    return {"ci/record_shelf76.py":rec,"ci/phone_decode.swift":dec}
def material(root,ref,verify=True):
    need(re.fullmatch(r"[0-9a-f]{40}",ref) and git(root,"show","-s","--format=%T",FREEZE).decode().strip()==TREE,"exact frozen D06 source tree")
    git(root,"merge-base","--is-ancestor",FREEZE,ref)
    need(git(root,"ls-tree","-r",FREEZE,"--",SOURCE)==git(root,"ls-tree","-r",ref,"--",SOURCE),"D06 source package drift")
    for n in PINS:
        if n not in ("ci/record_shelf76.py","ci/phone_decode.swift"):pin(root,n,ref)
    src=module(root,SOURCE+"/prepare.py","d06_source")
    old,g,initial,final=src.reconstruct(root,ref)
    generated=generate(final[src.FIXTURE]);final[src.FIXTURE]=generated
    captures=capture(root,ref)
    if verify:need(sha(generated)==GENERATED and sha(canonical({n:sha(v) for n,v in final.items()}))==MAP and sha(captures["ci/record_shelf76.py"])==REC and sha(captures["ci/phone_decode.swift"])==DECODE,"exact source/capture map")
    return old,g,initial,final,captures
def source_binding(ref):
    return dict(commit=ref,experiment=EXPERIMENT,case=CASE,sourceMap=MAP,generatedTest=GENERATED,recorder=REC,decoder=DECODE)
def prepare(root,ref):
    need(not git(root,"status","--short","--untracked-files=all"),"clean disposable checkout")
    old,g,initial,final,captures=material(root,ref)
    class Overlay:
        def reconstruct(self,*a):return initial,final
    old.prepare(root,ref,Overlay(),g)
    for n,v in captures.items():
        pin(root,n,ref);(root/n).write_bytes(v)
    print("D06_NATIVE_SOURCE",json.dumps(source_binding(ref),sort_keys=True),flush=True)
def generated_scope(root,ref):
    _,g,initial,final,captures=material(root,ref)
    for n,v in captures.items():need(regular(root/n)==v,"capture source drift")
    a=module(root,"ci/modular-compile-final-audit-draft/audit.py","d06_generated_audit")
    class Proxy:
        def __getattr__(self,n):return getattr(g,n)
        def reconstruct(self,*a):return initial,final
    a.gate=Proxy()
    return final,a.verify(root,ref)
def built(root,ref):
    final,plists=generated_scope(root,ref)
    build=root/"build/Build";products=build/"Products/Debug-iphonesimulator";app=products/"DuoReader.app"
    for n in (app/"DuoReader",app/"PlugIns/BookShare.appex/BookShare"):regular(n,256<<20)
    tests=list(products.rglob("DuoReaderUITests.xctest/DuoReaderUITests"));need(len(tests)==1,"exact compiled XCTest");regular(tests[0],256<<20)
    f=module(root,"ci/strict-swift-filelist-draft/filelist.py","d06_filelists")
    return dict(source=source_binding(ref),plists=plists,filelists=f.verify(root,final,build/"Intermediates.noindex"))
def generated_before(root,ref):
    _,plists=generated_scope(root,ref)
    print("D06_GENERATED_BEFORE",json.dumps(plists,sort_keys=True),flush=True)
def verify_built(root,ref,final=False):
    result=built(root,ref)
    log=regular(root/OUT/"run.log").decode("utf8","strict").splitlines()
    before=[x[len("D06_GENERATED_BEFORE "):] for x in log if x.startswith("D06_GENERATED_BEFORE ")]
    need(len(before)==1 and canonical(parse(before[0]))==canonical(result["plists"]),"generated plist changed during build")
    if final:
        prior=[x[len("D06_NATIVE_BUILT "):] for x in log if x.startswith("D06_NATIVE_BUILT ")]
        need(len(prior)==1 and canonical(parse(prior[0]))==canonical(result),"post-native build/source drift")
    print("D06_NATIVE_FINAL" if final else "D06_NATIVE_BUILT",json.dumps(result,sort_keys=True),flush=True)
def parse(x):
    def pairs(items):
        out={}
        for k,v in items:need(k not in out,"duplicate JSON");out[k]=v
        return out
    return json.loads(x,object_pairs_hook=pairs,parse_constant=lambda x: (_ for _ in ()).throw(RuntimeError("nonfinite JSON")))
def decoder(root):
    d=module(root,"ci/cancel-decoder-preflight-draft/decoder.py","d06_decoder");need(d.COMPILE_TIMEOUT==300 and d.DECODE_TIMEOUT==420,"exact decoder time bounds");d.SOURCE_SHA=DECODE;return d
def modules(root,live=False):
    for n in ("ci/d09/d09.py","ci/d09_original_gate.py","ci/original_sample_table.py","ci/record_phone_layout.py"):pin(root,n)
    if live:need(sha(regular(root/"ci/record_shelf76.py"))==REC,"prepared recorder")
    else:pin(root,"ci/record_shelf76.py")
    sys.path[:0]=[str(root/"ci/d09"),str(root/"ci")]
    import d09,record_phone_layout as phone,record_shelf76 as recorder,d09_original_gate as original
    return d09,phone,recorder,original
def record(root,bundle):
    d09,phone,recorder,_=modules(root,True);wait=phone.wait_for
    def changed(test,folder,pattern,since):
        if pattern=="*/Documents/phone-layout-*/01-categories.start":pattern="*/Documents/phone-layout-*/01-permission.start"
        return wait(test,folder,pattern,since)
    phone.wait_for,phone.CASE,phone.NAMES=changed,CASE,CLIPS
    sys.argv=["record_phone_layout.py",bundle]
    try:phone.main()
    finally:
        for n in CLIPS:
            movie=OUT/(n+".mp4")
            if movie.is_file():recorder.event(n,"original",sha256=d09.movie_digest(movie))
def cleanup(root,uid,created=False):
    c=module(root,"ci/exact-uuid-cleanup-v2-draft/cleanup.py","d06_cleanup")
    identity=dict(uuid=c.identity(uid),runtime=c.RUNTIME,experiment=EXPERIMENT)
    if created:print("D06_CREATED",json.dumps(identity,sort_keys=True),flush=True);return
    log=regular(root/OUT/"run.log").decode("utf8","strict").splitlines()
    need(log.count("D06_CREATED "+json.dumps(identity,sort_keys=True))==1,"owned created UUID unbound")
    report=c.cleanup(uid);print("D06_CLEANUP",json.dumps(dict(identity,report=report),sort_keys=True),flush=True)
    need(canonical(report)==canonical(CLEAN),"strict exact UUID cleanup failed")
def collect(root,uid):
    c=module(root,"ci/exact-uuid-cleanup-v2-draft/cleanup.py","d06_collect_identity");actual=c.identity(uid)
    phone=parse(regular(root/OUT/"phone.json",4096))
    need(phone["udid"].lower()==actual and phone["case"]==CASE,"wrong actual device before app audit")
    raw=sp.check_output(["xcrun","simctl","get_app_container",uid,"com.jin.duoreader","data"],text=True,timeout=40).strip()
    folder=Path(raw).resolve(strict=True);parts=folder.parts
    need(folder.is_dir() and "Devices" in parts,"wrong app data container")
    i=parts.index("Devices")
    need(len(parts)==i+7 and parts[i+1].lower()==actual and tuple(parts[i+2:i+6])==("data","Containers","Data","Application") and re.fullmatch(r"[A-Fa-f0-9-]{36}",parts[i+6]),"wrong exact app container")
    evidence=regular(folder/"tmp/shelf-events.tsv")
    # Preserve actual raw even if route validation subsequently fails.
    with (root/OUT/"permission-audit.tsv").open("xb") as f:f.write(evidence)
    print("D06_NATIVE_AUDIT_COLLECTED",json.dumps(dict(bytes=len(evidence),sha256=sha(evidence)),sort_keys=True),flush=True)
    a=module(root,SOURCE+"/audit.py","d06_permission_audit")
    a.validate(regular(root/OUT/"run.log").decode("utf8","strict"),evidence.decode("utf8","strict"))
def binding(root,proof,ref,require_gate):
    # Rebuild exact source map from committed inputs, never trust log alone.
    material(root,ref)
    proof=Path(proof);raw=regular(proof/"run.log").decode("utf8","strict");lines=raw.splitlines()
    def unique(prefix,exact=None):
        rows=[(i,x[len(prefix):]) for i,x in enumerate(lines) if x.startswith(prefix)]
        need(len(rows)==1,"missing or duplicate "+prefix)
        if exact is not None:need(rows[0][1]==exact,"wrong "+prefix)
        return rows[0]
    src=unique("D06_NATIVE_SOURCE ");begin=unique("D09 DECODER_PREFLIGHT_BEGIN","");comp=unique("D09 DECODER_PREFLIGHT_OK ")
    create=unique("D06_CREATED ");before=unique("D06_GENERATED_BEFORE ");builtrow=unique("D06_NATIVE_BUILT ");boot=unique("D06_BOOT ");case=unique("D06_CAPTURE_CASE ",CASE)
    collected=unique("D06_NATIVE_AUDIT_COLLECTED ");closed=unique("D06_CLEANUP ");decode=unique("D09 PREFLIGHT_DECODER_EXECUTED ");final=unique("D06_NATIVE_FINAL ")
    order=[x[0] for x in (src,begin,comp,create,before,builtrow,boot,case,collected,closed,decode,final)]
    need(order==sorted(set(order)),"actual prepare/compile/boot/UI/cleanup/decoder order")
    need(canonical(parse(src[1]))==canonical(source_binding(ref)),"exact source activation binding")
    build=parse(builtrow[1]);need(canonical(build)==canonical(parse(final[1])) and set(build)=={"source","plists","filelists"} and canonical(build["source"])==canonical(source_binding(ref)),"post native compiled scope binding")
    hashes=build["plists"];need(canonical(parse(before[1]))==canonical(hashes),"generated plist before/after binding");need(set(hashes)=={"Config/Reader.plist","Config/Share.plist"} and all(re.fullmatch(r"[0-9a-f]{64}",v) for v in hashes.values()),"generated plist binding")
    need(set(build["filelists"])=={"DuoReader","DuoReaderUITests"},"exact compiled target filelists")
    for target,count in (("DuoReader",29),("DuoReaderUITests",2)):
        row=build["filelists"][target];need(set(row)=={"required","matchingFileSHA256"} and type(row["required"]) is int and row["required"]==count and isinstance(row["matchingFileSHA256"],list) and row["matchingFileSHA256"] and all(re.fullmatch(r"[0-9a-f]{64}",h) for h in row["matchingFileSHA256"]),"exact filelist count/digest")
    cb=parse(comp[1]);need(canonical(cb)==canonical(parse(decode[1])) and set(cb)=={"source_sha256","toolchain_sha256","binary_sha256"} and cb["source_sha256"]==DECODE and cb["toolchain_sha256"]==sha(regular(proof/"toolchain.txt",1024)) and re.fullmatch(r"[0-9a-f]{64}",cb["binary_sha256"]),"precompiled native decoder binding")
    b=parse(boot[1]);steps=b.get("bootSteps",[]);names=[x.get("step") for x in steps]
    need(b.get("stage")=="boot-freshness" and names in (["command","status","list","model","runtime","freshness"],["command","status","list","list-retry","model","runtime","freshness"]),"actual boot freshness")
    for x in steps:
        want="timeout" if x["step"]=="list" and "list-retry" in names else "ok"
        need(x.get("status")==want or x["step"]=="command" and x.get("status")=="nonzero","actual boot failed")
    phone=parse(regular(proof/"phone.json",4096));identity=dict(uuid=phone["udid"].lower(),runtime=phone["runtime"],experiment=EXPERIMENT)
    need(phone["case"]==CASE and canonical(parse(create[1]))==canonical(identity) and canonical(parse(closed[1]))==canonical(dict(identity,report=CLEAN)),"exact UUID cleanup")
    evidence=regular(proof/"permission-audit.tsv")
    need(canonical(parse(collected[1]))==canonical(dict(bytes=len(evidence),sha256=sha(evidence))),"actual audit byte binding")
    audit=module(root,SOURCE+"/audit.py","d06_replay_audit")
    audit.validate(raw,evidence.decode("utf8","strict"))
    arms=[];ui=[]
    for i,line in enumerate(lines):
        if line.startswith("D06_CAPTURE_ARM "):
            v=line.split();need(len(v)==4,"arm marker");arms.append((i,v[1],v[2],float(v[3])))
        m=re.fullmatch(r"\s*D06_PERMISSION_(STATE|MARK) ([a-z-]+) ([0-9.]+).*",line)
        if m:ui.append((i,m[2],float(m[3])))
    need([(x[1],x[2]) for x in arms]==[(n,p) for n in CLIPS for p in ("start","end")] and all(math.isfinite(x[-1]) for x in arms+ui),"exact original arms")
    need(case[0]<arms[0][0]<arms[1][0]<arms[2][0]<arms[3][0]<collected[0] and [x[-1] for x in arms]==sorted(set(x[-1] for x in arms)),"original arm chronology")
    groups=(("before","permission-tap","native-deny-tap","denied","english","first-close-tap","first-close-returned"),("reopened","recheck","second-close-tap","second-close-returned"))
    events=[parse(x) for x in regular(proof/"clips.jsonl",128<<10).decode().splitlines()]
    need([(x[1],x[2],x[3]) for x in arms]==[(e["clip"],"start" if e["phase"]=="request" else "end",e["runner"]) for e in events if e["phase"] in ("request","result")],"exact arm/recorder timing")
    for i,names in enumerate(groups):
        start,end=arms[2*i:2*i+2];rows=[x for x in ui if x[1] in names]
        ready=[e["epoch"] for e in events if e["clip"]==CLIPS[i] and e["phase"]=="ready"]
        # Ready is emitted before ACK publication. Released is logged after
        # ACK, so an immediate UI action can race that later log timestamp.
        need(len(ready)==1 and tuple(x[1] for x in rows)==names and all(start[0]<x[0]<end[0] and start[-1]<ready[0]<=x[-1]<end[-1] for x in rows),"permission action outside actual ready original arm")
    checks=dict(source=source_binding(ref),strictCleanup=True,actualOSDenial=True,physicalLocationEvidence=False,staleCallbackClaim=False,providerAccessClaim=False)
    need(canonical(parse(regular(proof/"checks.json",16384)))==canonical(checks),"actual receipt checks")
    live=sha(regular(root/"ci/record_shelf76.py"))==REC
    _,_,_,original=modules(root,live)
    original.CASES={CASE};original.CLIPS=CLIPS
    original.MEMBERS={n+".mp4" for n in CLIPS}|{"run.log","toolchain.txt","phone.json","displays.txt","clips.jsonl","checks.json","summary.json","pts.txt","permission-audit.tsv"}
    result=original.verify(proof,case=CASE)
    need(result["mode"]=="pre-seal","old receipt cannot be substituted")
    # Metadata plausibility, same bounded two-second tolerance as the
    # independent K2 original checkpoint gate. No optical frame alignment,
    # max-gap relaxation, sample repair, or new inferred sample.
    decoded=original.decoder_rows(regular(proof/"pts.txt",4<<20))
    coverage={}
    for i,name in enumerate(CLIPS):
        ev=[e for e in events if e["clip"]==name]
        request,ready,stop=(float(ev[j]["epoch"]) for j in (0,1,4))
        last=max(x[-1] for x in ui if x[1] in groups[i])
        values=decoded[name];first=values[0];span=values[-1]-first
        minimum=max(0.,last-ready-2.);maximum=stop-request+2.
        need(-.01<=first<=1. and span>0 and minimum<=span<=maximum,"original duration incompatible with required permission UI interval "+name)
        coverage[name]=dict(firstPTS=first,decodedSpan=span,minimumDuration=minimum,maximumDuration=maximum,toleranceSeconds=2.)
    if require_gate:
        gate=unique("D06 ORIGINAL SAMPLE GATE OK ");spanmark=unique("D06 ORIGINAL SPAN PLAUSIBILITY OK ")
        need(final[0]<gate[0]<spanmark[0] and canonical(parse(gate[1]))==canonical(result["originals"]) and canonical(parse(spanmark[1]))==canonical(coverage),"original gate/span marker mismatch")
    return dict(identity,source=source_binding(ref),build=build,decoder=cb,audit=sha(evidence),originals=result["originals"],coverage=coverage,physicalLocationEvidence=False,staleCallbackClaim=False,providerAccessClaim=False)
def gate(root,ref):
    checks=dict(source=source_binding(ref),strictCleanup=True,actualOSDenial=True,physicalLocationEvidence=False,staleCallbackClaim=False,providerAccessClaim=False)
    with (root/OUT/"checks.json").open("x") as f:json.dump(checks,f,sort_keys=True)
    result=binding(root,root/OUT,ref,False)
    print("D06 ORIGINAL SAMPLE GATE OK",json.dumps(result["originals"],sort_keys=True),flush=True)
    print("D06 ORIGINAL SPAN PLAUSIBILITY OK",json.dumps(result["coverage"],sort_keys=True),flush=True)
def run(root,ref):
    need(git(root,"rev-parse","HEAD").decode().strip()==ref and not (root/OUT).exists() and not (root/OUT).is_symlink(),"exact fresh activation")
    d=decoder(root)
    with tempfile.TemporaryDirectory(prefix="d06-native-") as t:
        folder=Path(t).resolve();dec=folder/"decoder";dec.mkdir(mode=0o700)
        env=dict(os.environ,**{d.ENV:str(dec),"D06_PREP_LOG":str(folder/"prepare.log")})
        sp.run(["bash",str(root/DIR/"run.sh"),ref],cwd=root,env=env,check=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("run-disposable","prepare","compile","record","created","cleanup","collect","generated-before","built","final","decode","gate"));p.add_argument("value",nargs="?");a=p.parse_args()
    if a.mode=="run-disposable":run(ROOT,a.value)
    elif a.mode=="prepare":prepare(ROOT,a.value)
    elif a.mode=="record":record(ROOT,a.value)
    elif a.mode in ("created","cleanup"):cleanup(ROOT,a.value,a.mode=="created")
    elif a.mode=="collect":collect(ROOT,a.value)
    elif a.mode=="generated-before":generated_before(ROOT,a.value)
    elif a.mode in ("built","final"):verify_built(ROOT,a.value,a.mode=="final")
    elif a.mode=="compile":d=decoder(ROOT);d.compile_decoder(ROOT,d.folder_from_env())
    elif a.mode=="decode":d=decoder(ROOT);d.decode_originals(ROOT,d.folder_from_env())
    else:gate(ROOT,a.value)
