"""Dormant exact imported RTL native/receipt adapter. No invocation on import."""
import argparse,ast,hashlib,importlib.util,json,math,os,plistlib,re,stat,subprocess as sp,sys
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/a03-owned-rtl-runner-draft";SOURCE="ci/a03-owned-rtl-native-draft"
FREEZE="ac965b7962da917ba29104f6d65e7930de632ea6";TREE="9149b04ab0b55254967f0b94120b6ef3b4770af2"
CASE="DuoReaderUITests/A03OwnedRTLTests/testActualFilesOwnedRTLToolbar";EXPERIMENT="a03-owned-rtl-real-files-v1"
CLIPS=("01-export","02-import");OUT=Path("citation-proof")
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
CAPTURE={"ci/record_shelf76.py":"e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02","ci/phone_decode.swift":"8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5"}
PINS={
SOURCE+"/A03OwnedRTLTests.swift":"d8fa94b6a7593e2c2078139dcb120a214d2e9d4310f6516673a9b2ff14f99921",
SOURCE+"/OwnedRTLHelpers.swift.in":"a994494268f26f16ed455fe4054533a76e9642258ead2af36dd01eb847123078",
SOURCE+"/OwnedRTLTail.swift.in":"455c4acfaa8fc81126b85bb55af8dd9c3e40f2a0c5c1c839541e57a5fd9d2922",
SOURCE+"/README.md":"965365b155ec483a61072c18ffc817a0f7fea5c5083e00c1006ff3b27e322952",
SOURCE+"/host.py":"ee22524c33f9ca0d1655a164bb24a921905fc4a077becd2832b901d9c65b119c",
SOURCE+"/manifest.json":"5df16240b51423e1ab5a7a9b1b67d12ef811e7d504075fe2ce06195d96589754",
SOURCE+"/source.py":"d978fb307c54225482b5ad6e2b81aa9409e379f7f9630c5e0e60f332fae5c947",
SOURCE+"/test_candidate.py":"12c404e801f155fc385998136abec321d62ebabc9c71175f017e79e4512c3998",
"ci/a06-owned-cold-native-draft/source.py":"094ceb811d5030a6ec314759fb395e96054c5aec451126511013919676374da5",
"ci/a06-owned-cold-native-draft/bound.py":"a70e2a320f55e7fce85b7f15d58e25b17b0544208e39b0e3bd8c29c1758072a3",
"ci/a06-owned-cold-native-draft/native.py":"b1cc1ef734aad85faf5d85c2f56667a73719079dcbc96fc2cda8b7be216eb8f4",
"ci/modular-compile-final-audit-draft/audit.py":"17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927",
"ci/modular-compile-gate-draft/gate.py":"032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4",
"ci/strict-swift-filelist-draft/filelist.py":"920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d",
"ci/cancel-decoder-preflight-draft/decoder.py":"26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710",
"ci/record_phone_layout.py":"66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9",
"ci/record_shelf76.py":"ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c",
"ci/phone_decode.swift":"b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5",
"ci/d09_original_gate.py":"fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
"ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
"ci/d09/d09.py":"af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22",
"ci/d09/Donor/Courier.swift":"e19ed3bee49633996e1e7336b91c725b6a6360ea4f271096a087dee42ff2d2d0",
"ci/d09/Donor/project.yml":"eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157",
"ci/d09/seal.py":"906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f",
"ci/start-ab/ab.py":"9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2",
"ci/archive-live-generated-v5-draft/structural.py":"a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317",
"ci/exact-uuid-cleanup-v2-draft/cleanup.py":"1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f"}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def unique(rows):
    d={}
    for k,v in rows:need(k not in d,"duplicate proof field");d[k]=v
    return d
def parse(b):return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite proof")))
def num(v):
    need(type(v) in (float,int) and math.isfinite(v),"invalid finite time");return float(v)
def regular(p,limit=256<<20):
    p=Path(p);need(p.resolve()==p,"unsafe linked input")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,"unsafe bounded regular input")
        b=f.read(limit+1);z=os.fstat(f.fileno())
    need(len(b)==a.st_size==z.st_size and (a.st_ino,a.st_dev,a.st_mtime_ns,a.st_ctime_ns)==(z.st_ino,z.st_dev,z.st_mtime_ns,z.st_ctime_ns),"input changed")
    return b
def git(root,*args):return sp.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=120)
def pinned(root,ref,p,live=False):
    h=PINS[p];need(sha(git(root,"show",FREEZE+":"+p))==sha(git(root,"show",ref+":"+p))==h,"exact historical input drift "+p)
    raw=regular(root/p);need(sha(raw)==(CAPTURE[p] if live and p in CAPTURE else h),"exact working input drift "+p);return raw
def inputs(root,ref,live=False):
    need(re.fullmatch("[0-9a-f]{40}",ref) and git(root,"rev-parse","HEAD").decode().strip()==ref,"exact detached source ref")
    git(root,"merge-base","--is-ancestor",FREEZE,ref)
    need(git(root,"show","-s","--format=%T",FREEZE).decode().strip()==TREE,"exact source freeze")
    for p in PINS:pinned(root,ref,p,live)
def load(root,ref,p,name,live=False):
    pinned(root,ref,p,live);spec=importlib.util.spec_from_file_location(name,root/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def manifest(root,ref):
    m=parse(pinned(root,ref,SOURCE+"/manifest.json"))
    need(m["case"]==CASE and len(m["final"])==len(m["initial"])==38,"exact imported RTL source scope")
    return m
def scope(root,ref,generated):
    m=manifest(root,ref);initial=m["initial"]
    tracked={n for n,v in initial.items() if v is not None};new=set(initial)-tracked
    d=lambda raw:set(raw.decode().rstrip("\0").split("\0"))-{""}
    actual=d(git(root,"diff","--no-ext-diff","--name-only","-z",ref,"--",*SCOPE))
    extra=d(git(root,"ls-files","--others","-z","--",*SCOPE))
    need(actual==tracked and extra==new|({"Config/Reader.plist","Config/Share.plist"} if generated else set()),"prepared exact product scope")
    final={}
    for n,h in m["final"].items():
        p=root/n;raw=regular(p);need(sha(raw)==h and stat.S_IMODE(p.lstat().st_mode)==0o644,"exact prepared postimage "+n);final[n]=raw
    return initial,final
def capture_prepare(root,ref):
    inputs(root,ref);scope(root,ref,False)
    a=load(root,ref,"ci/a06-owned-cold-native-draft/source.py","a03_owned_capture_a06")
    raw=a.capture_sources(regular(root/"ci/record_shelf76.py"),regular(root/"ci/phone_decode.swift"))
    need({p:sha(b) for p,b in raw.items()}==CAPTURE,"exact HEVC capture/decoder postimages")
    for p,b in raw.items():(root/p).write_bytes(b)
    inputs(root,ref,True);scope(root,ref,False)
    print("A03_OWNED_CAPTURE_SOURCE",canonical(dict(experiment=EXPERIMENT,case=CASE,manifest=PINS[SOURCE+"/manifest.json"],capture=CAPTURE)).decode(),flush=True)
def audit(root,ref,prior=None):
    initial,final=scope(root,ref,True)
    path="ci/modular-compile-gate-draft/gate.py";g=load(root,ref,path,"gate")
    saved=sys.modules.get("gate");sys.modules["gate"]=g
    try:a=load(root,ref,"ci/modular-compile-final-audit-draft/audit.py","a03_owned_audit")
    finally:
        if saved is None:sys.modules.pop("gate",None)
        else:sys.modules["gate"]=saved
    class Proxy:
        def __getattr__(self,n):return getattr(g,n)
        def reconstruct(self,*args):return initial,final
    a.gate=Proxy()
    return a.verify(root,ref,prior)
def log_one(log,prefix):
    rows=[(i,x[len(prefix):]) for i,x in enumerate(log.splitlines()) if x.startswith(prefix)]
    need(len(rows)==1,"missing/repeated "+prefix);return rows[0]
def proof_log(root):return regular(root/OUT/"run.log",8<<20).decode("utf-8","strict")
def generated_before(root,ref):
    inputs(root,ref,True);p=audit(root,ref)
    print("A03_OWNED_GENERATED_BEFORE",canonical(p).decode(),flush=True)
def build_identity(root,ref):
    inputs(root,ref,True);prior=parse(log_one(proof_log(root),"A03_OWNED_GENERATED_BEFORE ")[1]);p=audit(root,ref,prior)
    m=manifest(root,ref);products=root/"build/Build/Products/Debug-iphonesimulator";app=products/"DuoReader.app";runner=products/"DuoReaderUITests-Runner.app";test=runner/"PlugIns/DuoReaderUITests.xctest";share=app/"PlugIns/BookShare.appex"
    donor=root/"ci/d09/Donor/donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app"
    bundles=(("com.jin.duoreader",app),("com.jin.duoreader.share",share),("com.jin.duoreader.uitests.xctrunner",runner),("com.jin.duoreader.uitests",test),("com.jin.orbitcourier",donor))
    binaries={}
    for bid,path in bundles:
        info=plistlib.loads(regular(path/"Info.plist",1<<20));need(info.get("CFBundleIdentifier")==bid,"actual compiled bundle identifier")
        exe=info.get("CFBundleExecutable");need(type(exe) is str and Path(exe).name==exe,"compiled executable name")
        f=path/exe;need(sp.check_output(["xcrun","lipo","-archs",str(f)],text=True,timeout=30).strip()=="arm64","compiled binary architecture")
        binaries[bid]=sha(regular(f))
    plans=list((root/"build/Build/Products").glob("DuoReader*.xctestrun"));need(len(plans)==1,"exact compiled native plan")
    plan=plans[0]
    filelist=load(root,ref,"ci/strict-swift-filelist-draft/filelist.py","a03_owned_exact_list")
    lists=filelist.verify(root,m["final"],root/"build/Build/Intermediates.noindex")
    return dict(experiment=EXPERIMENT,case=CASE,manifest=PINS[SOURCE+"/manifest.json"],generated=p,binaries=binaries,planSHA256=sha(regular(plan,2<<20)),swiftFileLists=lists),plan
def generated_after(root,ref):
    value,_=build_identity(root,ref);print("A03_OWNED_BUILD_BOUND",canonical(value).decode(),flush=True)
def modules(root,ref,live):
    inputs(root,ref,live);sys.path[:0]=[str(root/"ci/d09"),str(root/"ci")]
    import d09,record_phone_layout as phone,record_shelf76 as recorder,d09_original_gate as original
    return d09,phone,recorder,original
def record(root,ref,bundle):
    binding,plan=build_identity(root,ref);need(binding==parse(log_one(proof_log(root),"A03_OWNED_BUILD_BOUND ")[1]) and Path(bundle).resolve()==plan.resolve(),"exact native compiled plan/source before recording")
    d09,phone,_,_=modules(root,ref,True);d09.CASE=CASE
    old_confirm=phone.confirm
    def confirm(*args):
        row=old_confirm(*args);need(row.get("name")=="PhoneLayout","dedicated fresh phone name");return row
    phone.confirm=confirm
    try:d09.record(str(plan))
    finally:phone.confirm=old_confirm
    after,_=build_identity(root,ref);need(after==binding,"compiled native source/build changed during recording")
    print("A03_OWNED_BUILD_UNCHANGED",sha(canonical(after)),flush=True)
def decoder(root,ref,action):
    inputs(root,ref,True);d=load(root,ref,"ci/cancel-decoder-preflight-draft/decoder.py","a03_owned_bound_decoder")
    d.SOURCE_SHA=CAPTURE["ci/phone_decode.swift"]
    if action=="compile":d.compile_decoder(root,d.folder_from_env())
    else:d.decode_originals(root,d.folder_from_env())
def cleanup(root,ref,mode,uid):
    c=load(root,ref,"ci/exact-uuid-cleanup-v2-draft/cleanup.py","a03_owned_cleanup")
    identity=dict(uuid=c.identity(uid),runtime=c.RUNTIME,experiment=EXPERIMENT)
    if mode=="created":print("A03_OWNED_CREATED",canonical(identity).decode(),flush=True);return
    need(parse(log_one(proof_log(root),"A03_OWNED_CREATED ")[1])==identity,"exact fresh phone cleanup identity")
    report=c.cleanup(uid);print("A03_OWNED_CLEANUP",canonical(dict(identity,report=report)).decode(),flush=True)
    need(report.get("cleanupConfirmed") is True,"strict fresh exact UUID cleanup failure")
def boot(root,ref,uid):
    _,phone,_,_=modules(root,ref,True);ab=load(root,ref,"ci/start-ab/ab.py","a03_owned_boot");r={}
    try:ab.boot_device(uid,r,phone,retry_list=True)
    finally:print("A03_OWNED_BOOT",canonical(r).decode(),flush=True)
def check_boot(b):
    steps=b.get("bootSteps",[]);names=[x.get("step") for x in steps]
    need(b.get("stage")=="boot-freshness" and names in (["command","status","list","model","runtime","freshness"],["command","status","list","list-retry","model","runtime","freshness"]),"fresh native boot steps")
    for x in steps:
        expected="timeout" if x["step"]=="list" and "list-retry" in names else "ok"
        need(x.get("status")==expected or x["step"]=="command" and x.get("status")=="nonzero","native boot step not confirmed")
def actual_test_tree(root,ref,raw,summary,phone):
    # Exact already-reviewed Apple XCResult test tree validator.
    body=ast.parse(pinned(root,ref,"ci/archive-live-generated-v5-draft/structural.py"))
    nodes=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=="actual_tests"]
    need(len(nodes)==1,"exact actual test tree predicate")
    env=dict(json=json,unique=unique,need=need,CASE=CASE)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"actual_tests","exec"),env)
    return env["actual_tests"](raw,summary,dict(phone,name="PhoneLayout"))
def native_test_tree(root,ref,path):
    raw=regular(Path(path).resolve(),2<<20)
    summary=parse(regular(root/OUT/"summary.json",2<<20));phone=parse(regular(root/OUT/"phone.json",4096))
    actual_test_tree(root,ref,raw,summary,phone)
    print("A03_OWNED_NATIVE_TESTS",canonical(parse(raw)).decode(),flush=True)
def timeline(log,events,pts,summary,required):
    """Gross metadata time coverage, no claim of frame content or dense cadence."""
    stages=[]
    for line in log.splitlines():
        match=re.fullmatch(r"D09 ([^ ]+) ([0-9]+(?:\.[0-9]+)?)",line)
        if match and (match[1] in required[0] or match[1] in required[1]):stages.append((match[1],num(float(match[2]))))
    expect=tuple(required[0])+tuple(required[1])
    need(tuple(n for n,t in stages)==expect,"exact required UI stage timestamps")
    need(all(a[1]<=b[1] for a,b in zip(stages,stages[1:])),"UI marker chronology")
    start,finish=num(summary["startTime"]),num(summary["finishTime"])
    need(start<=stages[0][1]<=stages[-1][1]<=finish,"actual UI epochs outside XCTest")
    result={}
    for name,markers in zip(CLIPS,(stages[:len(required[0])],stages[len(required[0]):])):
        rows=[e for e in events if e["clip"]==name];need([e["phase"] for e in rows]==["request","ready","released","result","stop","original"],"exact actual original handshake")
        req,ready,release,end,stop,_=rows
        earliest=num(req["epoch"]);last=num(stop["epoch"])
        before,after=markers[0][1],markers[-1][1]
        need(num(req["runner"])<=earliest<=num(ready["epoch"])<=before<=after<=num(end["runner"])<=last,"actual marker outside recording process bounds")
        stamps=pts[name];span=num(stamps[-1])-num(stamps[0])
        need(abs(num(stamps[0]))<=1 and 0<span<=last-earliest+0.001,"original media origin/span incompatible with recording process")
        # No absolute media/host synchronization is supplied by recordVideo.
        # Given relative media clock and samples during the owned process,
        # possible first sample epoch is [request, stop - span]. A 1ms
        # floating-point tolerance is for timestamp arithmetic only.
        latest=last-span
        need(latest<=before+0.001 and earliest+span>=after-0.001,"original sample span does not necessarily bracket required UI epochs")
        result[name]=dict(scope="gross-original-metadata-span-only",requiredMarkers=len(markers),spanSeconds=span,originUncertaintySeconds=max(0,latest-earliest),maxGapSeconds=max(b-a for a,b in zip(stamps,stamps[1:])))
    return result
def binding(root,ref,proof,*,live=False,run=None,commit=None):
    d09,_,_,original=modules(root,ref,live);proof=Path(proof).resolve();log=regular(proof/"run.log",8<<20).decode("utf-8","strict")
    h=load(root,ref,SOURCE+"/host.py","a03_owned_host");detail=h.validate_log(log)
    expected=dict(experiment=EXPERIMENT,case=CASE,manifest=PINS[SOURCE+"/manifest.json"],capture=CAPTURE)
    src=log_one(log,"A03_OWNED_CAPTURE_SOURCE ");begin=log_one(log,"D09 DECODER_PREFLIGHT_BEGIN");comp=log_one(log,"D09 DECODER_PREFLIGHT_OK ");created=log_one(log,"A03_OWNED_CREATED ");generated=log_one(log,"A03_OWNED_GENERATED_BEFORE ");build=log_one(log,"A03_OWNED_BUILD_BOUND ");booted=log_one(log,"A03_OWNED_BOOT ");unchanged=log_one(log,"A03_OWNED_BUILD_UNCHANGED ");storage=log_one(log,"A03_OWNED_STORAGE ");tests=log_one(log,"A03_OWNED_NATIVE_TESTS ");closed=log_one(log,"A03_OWNED_CLEANUP ");decoded=log_one(log,"D09 PREFLIGHT_DECODER_EXECUTED ")
    first=log_one(log,"D09 owned-rtl-read ");last=log_one(log,"D09 owned-rtl-reopened-original ")
    indices=[x[0] for x in (src,begin,comp,created,generated,build,booted,first,last,unchanged,storage,tests,closed,decoded)]
    need(indices==sorted(set(indices)) and begin[1]=="" and parse(src[1])==expected,"actual source/toolchain/native/decoder chronology")
    bind=parse(comp[1]);need(type(bind) is dict and set(bind)=={"source_sha256","binary_sha256","toolchain_sha256"} and bind["source_sha256"]==CAPTURE["ci/phone_decode.swift"] and bind["toolchain_sha256"]==sha(regular(proof/"toolchain.txt",1024)) and all(type(v) is str and re.fullmatch("[0-9a-f]{64}",v) for v in bind.values()) and bind==parse(decoded[1]),"actual precompiled decoder identity")
    buildvalue=parse(build[1]);need(type(buildvalue) is dict and set(buildvalue)=={"experiment","case","manifest","generated","binaries","planSHA256","swiftFileLists"} and all(buildvalue[k]==expected[k] for k in ("experiment","case","manifest")) and sha(canonical(buildvalue))==unchanged[1],"native pre/post build source binding")
    plists=buildvalue["generated"];need(plists==parse(generated[1]) and set(plists)=={"Config/Reader.plist","Config/Share.plist"},"native generated plist before/after binding")
    binaries=buildvalue["binaries"];need(set(binaries)=={"com.jin.duoreader","com.jin.duoreader.share","com.jin.duoreader.uitests","com.jin.duoreader.uitests.xctrunner","com.jin.orbitcourier"} and all(type(v) is str and re.fullmatch("[0-9a-f]{64}",v) for v in [*plists.values(),*binaries.values(),buildvalue["planSHA256"]]),"native exact binary identity schema")
    lists=buildvalue["swiftFileLists"];m=manifest(root,ref)
    need(set(lists)=={"DuoReader","DuoReaderUITests"},"exact compiler input list targets")
    for target in lists:
        row=lists[target];n=sum(p.startswith(target+"/") for p in m["final"])
        need(set(row)=={"required","matchingFileSHA256"} and row["required"]==n and type(row["matchingFileSHA256"]) is list and row["matchingFileSHA256"] and all(re.fullmatch("[0-9a-f]{64}",v) for v in row["matchingFileSHA256"]),"exact compiler input list binding")
    check_boot(parse(booted[1]))
    phone=parse(regular(proof/"phone.json",4096));identity=dict(uuid=phone["udid"].lower(),runtime=phone["runtime"],experiment=EXPERIMENT)
    report={"steps":{"shutdown":"ok","delete":"ok","cleanupVerify":"ok"},"observations":{"cleanupVerify":"absent"},"shutdownConfirmed":True,"deleteConfirmed":True,"shutdownStateObserved":False,"cleanupAbsenceConfirmed":True,"cleanupConfirmed":True}
    need(parse(created[1])==identity and parse(closed[1])==dict(identity,report=report),"exact created/recorded/cleaned simulator identity")
    d09.CASE=CASE;d09.OUT=proof;d09.validate(hevc=True)
    original.CASES={CASE}
    # Sole original strict sample-table/decoder/digest check; no repair.
    actual=original.verify(proof,case=CASE,manifest_run=run,manifest_commit=commit)
    required=(("export","save-root","save"),("enter","inventory-dismissed","reader-root","reader-select","reader-returned","inventory-restored",*h.STAGES))
    # The returned shelf stage occurs after original import; all exact
    # required markers are checked against the correct original clip.
    events=[parse(x) for x in regular(proof/"clips.jsonl",128<<10).splitlines()]
    pts=original.decoder_rows(regular(proof/"pts.txt",4<<20));summary=parse(regular(proof/"summary.json",2<<20))
    actual_test_tree(root,ref,tests[1].encode(),summary,phone)
    coverage=timeline(log,events,pts,summary,required)
    markers=("D09 ORIGINAL SAMPLE GATE OK ","A03_OWNED_ORIGINAL_TIME_COVERAGE ","A03_OWNED_RTL_STRUCTURAL_NATIVE_ONLY_OK")
    if run is None:
        need(not any(line.startswith(markers) for line in log.splitlines()),"prior success marker in fresh pre-seal proof")
    else:
        strict=log_one(log,markers[0]);time=log_one(log,markers[1]);final=log_one(log,markers[2])
        need(decoded[0]<strict[0]<time[0]<final[0] and final[1]=="" and parse(strict[1])==dict(actual,mode="pre-seal") and parse(time[1])==coverage,"authenticated replay prior success marker mismatch")
    return dict(original=actual,coverage=coverage,owned=detail,scope="native-import-synthetic-geometry-visible-first-anchor-only",visualReview="not-evaluated")
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("capture","audit-before","audit-after","compile","decode","created","cleanup","boot","record","test-tree","gate","replay","pins"));p.add_argument("--ref",required=True);p.add_argument("--arg");p.add_argument("--proof",type=Path,default=OUT);p.add_argument("--run");a=p.parse_args();root=Path.cwd()
    if a.mode=="capture":capture_prepare(root,a.ref)
    elif a.mode=="audit-before":generated_before(root,a.ref)
    elif a.mode=="audit-after":generated_after(root,a.ref)
    elif a.mode in ("compile","decode"):decoder(root,a.ref,a.mode)
    elif a.mode in ("created","cleanup"):cleanup(root,a.ref,a.mode,a.arg)
    elif a.mode=="boot":boot(root,a.ref,a.arg)
    elif a.mode=="record":record(root,a.ref,a.arg)
    elif a.mode=="test-tree":native_test_tree(root,a.ref,a.arg)
    elif a.mode=="pins":inputs(root,a.ref)
    else:
        live=a.mode=="gate";need((live and a.run is None and a.proof==OUT) or (not live and re.fullmatch("[0-9]{1,20}",a.run or "")),"exact live or authenticated replay scope")
        result=binding(root,a.ref,a.proof,live=live,run=a.run,commit=None if live else a.ref)
        print("D09 ORIGINAL SAMPLE GATE OK",canonical(result["original"]).decode(),flush=True)
        print("A03_OWNED_ORIGINAL_TIME_COVERAGE",canonical(result["coverage"]).decode(),flush=True)
        print("A03_OWNED_RTL_STRUCTURAL_NATIVE_ONLY_OK",flush=True)
if __name__=="__main__":main()
