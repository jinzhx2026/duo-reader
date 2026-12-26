"""Isolated strict actual TXT Files Share/Open and second cold persistence."""
import ast, hashlib, json, math, os, re, stat, subprocess as sp, sys, time
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(CI/x) for x in ("share-format-matrix","share-route-draft","d09","start-ab","epub-d09","duo-files-picker-draft")]+[str(CI)]
import matrix as m
import share_native as smoke
import d09
import ab
OUT=Path("citation-proof")
EXPERIMENT="actual-txt-share-open-cold-v1"
TEST_SHA="1e3833bea214599725c9b7d4cf40895f0bc2becd455e17f7e2c8c61d037cb583"
OBSERVERS={
 "share":("Share/ShareViewController.swift","8328838cfad77a0fdca93b0c1192e6e6cbd6136a9e5702ba4ba7e1256a04a9ad"),
 "open":("DuoReader/DuoReaderApp.swift","ca4891990a177c5154a8155984e91b2109d0b10fca7def0415c7d33b0ff2e98c"),
}
SPEC=m.SPECS["txt"]
DURABLE="Library/Application Support/"+smoke.OPEN_MARKER
STAGES=("first","stopped","reopened")
PHASES=("before-restart","terminated","after-restart")
CORE={"prelaunch","archive_bytes","archive_single","catalog","no_pending","group_drained"}
PINS={
 "d09_original_gate.py":"fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
 "original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
 "test_d09_original_gate.py":"b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8",
 "share-format-matrix/matrix.py":"296a71bb3793834dc95b2bf97115fbe9befa9dd6865f2a2043942095201bce95",
 "duo-files-picker-draft/picker_prepare.py":"05e46975542b09d95505939fd88239ca1673d0bae415344f173a39bd461df7ec",
 "start-ab/ab.py":"9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2",
}
def need(ok,msg): d09.require(ok,msg)
def verify_inputs():
    m.verify_inputs()
    for name,digest in PINS.items():
        p=CI/name
        need(p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==digest,"persistence input drift "+name)
def proven_reader_root():
    tree=ast.parse((CI/"duo-files-picker-draft/picker_prepare.py").read_text())
    nodes=[node for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="READER_ROOT" for x in node.targets)]
    need(len(nodes)==1,"readerRoot source drift")
    return ast.literal_eval(nodes[0].value)
def rewrite_test(source):
    need(hashlib.sha256(source.encode()).hexdigest()==m.PINS["share-route-draft/NativeShareTests.swift"],"smoke test drift")
    start="    private func atRoot("
    end="    private func document("
    need(source.count(start)==source.count(end)==1,"root helper drift")
    prefix,tail=source.split(start,1)
    _,after=tail.split(end,1)
    code=prefix+proven_reader_root()+Path(__file__).with_name("save_root.swift.txt").read_text()+end+after
    code=m.replace(code,'        root(donor, "save")','        guard saveRoot(donor) else { return }',2)
    code=m.replace(code,'        root(files, "files")','        guard readerRoot(files, "files") else { return }')
    code=m.replace(code,'        root(files, "open-files")','        guard readerRoot(files, "open-files") else { return }')
    old='        try signal("02-import", "end")'
    code=m.replace(code,old,Path(__file__).with_name("restart.swift.txt").read_text()+old,2)
    need("private func atRoot(" not in code and "root(files," not in code and "root(donor," not in code,"old ambiguous root survived")
    return code
def prepare(route):
    verify_inputs()
    m.prepare(route,"txt")
    test=Path("DuoReaderUITests/NativeShareTests.swift")
    test.write_text(rewrite_test(test.read_text()))
    need(hashlib.sha256(test.read_bytes()).hexdigest()==TEST_SHA,"generated cold test drift")
    if route=="open":
        app=Path("DuoReader/DuoReaderApp.swift")
        old='let marker = FileManager.default.temporaryDirectory.appendingPathComponent("d09-os-open-observed")'
        new='let marker = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("d09-os-open-observed")'
        app.write_text(m.replace(app.read_text(),old,new))
    observer,sha=OBSERVERS[route]
    need(hashlib.sha256(Path(observer).read_bytes()).hexdigest()==sha,"generated route observer drift")
    print("PERSIST_EXPERIMENT",EXPERIMENT,route,TEST_SHA,sha,flush=True)
def route_type(route,data,group,pre):
    # First event marker outside app group inbox and durable outside Collection;
    # duplicate callback rewrites invalid/duplicate, never silently accepted.
    open_mark=data/DURABLE
    group_mark=group/m.TYPE_MARK
    tmp=data/"tmp"/smoke.OPEN_MARKER
    need(d09.absent(tmp),"unexpected old temporary observer")
    if route=="share":
        need(d09.absent(open_mark),"unexpected OS open callback")
        actual=m.observed_type(group_mark,SPEC)
        need(actual in SPEC.identifiers and actual==pre.get("identifier"),"Share type changed or missing")
    else:
        need(d09.absent(group_mark),"unexpected Share type marker")
        actual=m.observed_type(open_mark,SPEC)
        need(actual in SPEC.identifiers,"actual OS-open durable callback missing or repeated")
    return actual
def storage(route,data,group,pre):
    flags=m.flags(route,"txt",data,group,pre)
    need(set(flags)==CORE|{"native_type"} and all(flags[k] is True for k in CORE),"persistence core storage mismatch")
    return {"core":{k:flags[k] for k in sorted(CORE)},"type":route_type(route,data,group,pre)}
def bounded_container(kind):
    # Same exact path/identity checks as smoke, with bounded host acknowledgement.
    udid=os.environ["PHONE_UDID"]
    need(re.fullmatch(r"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}",udid),"bad simulator UUID")
    raw=sp.check_output(["xcrun","simctl","get_app_container",udid,smoke.BUNDLE,kind],text=True,timeout=8).strip()
    p=Path(raw)
    need(p.is_absolute() and p.is_dir(),"app container unavailable")
    resolved=p.resolve(strict=True)
    prefix=Path.home()/"Library/Developer/CoreSimulator/Devices"/udid/"data/Containers"
    expected=(prefix/("Shared/AppGroup" if kind==smoke.GROUP else "Data/Application")).resolve()
    need(resolved.parent==expected,"wrong simulator/container")
    return resolved
def pids():
    udid=os.environ["PHONE_UDID"]
    raw=sp.check_output(["/bin/ps","-ww","-axo","pid=,comm="],text=True,timeout=5)
    return ab.process_ids(raw,udid)
def validate_snapshot(stage,receipt,earlier):
    need(set(receipt)=={"core","type","pids"} and set(receipt["core"])==CORE and all(v is True for v in receipt["core"].values()),"checkpoint shape/storage")
    need(receipt["type"] in SPEC.identifiers,"checkpoint actual type")
    ids=receipt["pids"]
    need(isinstance(ids,list) and all(type(x) is int and x>0 for x in ids),"checkpoint PID shape")
    if stage=="first":
        need(not earlier and len(ids)==1,"first unique reader process")
    elif stage=="stopped":
        need(set(earlier)=={"first"} and ids==[],"reader did not truly stop")
    elif stage=="reopened":
        need(set(earlier)=={"first","stopped"} and len(ids)==1 and ids!=earlier["first"]["pids"],"reader did not have distinct second process")
    else: raise RuntimeError("unknown checkpoint")
    if earlier: need(receipt["type"]==earlier["first"]["type"],"route marker altered across restart")
def checkpoint(stage,route,pre,earlier,data,group):
    # Storage collection and process observer are read-only; the test is blocked
    # at a real UI-signaled barrier until both actual conditions hold.
    deadline=time.monotonic()+25
    last=None
    while time.monotonic()<deadline:
        try:
            view=storage(route,data,group,pre)
            view["pids"]=pids()
            validate_snapshot(stage,view,earlier)
            return view
        except (OSError,RuntimeError,sp.SubprocessError) as e:
            last=type(e).__name__
            time.sleep(.2)
    raise RuntimeError("checkpoint not verified: "+stage+" ("+str(last)+")")
def record(route,bundle):
    import record_phone_layout as phone
    import record_shelf76 as recorder
    d09.CASE=m.case(route,"txt")
    original_clip=phone.clip
    original_wait=recorder.wait_for
    pre={}; checkpoints={}; context={}
    def observed(name,*args):
        if name=="02-import":
            context["group"]=bounded_container(smoke.GROUP)
            pre.update(m.precheck(route,"txt",context["group"]))
            need(pids()==[],"reader process already running before actual cold ingress")
            print("PERSIST_COLD",route,"no-reader-process",flush=True)
            (OUT/"persistence-pre.json").write_text(json.dumps(pre,sort_keys=True))
            print("MATRIX_PRE",route,"txt",json.dumps(pre,sort_keys=True),flush=True)
        return original_clip(name,*args)
    def wait(test,directory,pattern,since):
        if pattern=="02-import.end":
            previous=since
            for stage,phase in zip(STAGES,PHASES):
                path=original_wait(test,directory,"02-import."+phase,previous)
                epoch=float(d09.evidence_file(path,64))
                need(math.isfinite(epoch) and epoch>=previous,"stale checkpoint signal")
                if "data" not in context: context["data"]=bounded_container("data")
                receipt=checkpoint(stage,route,pre,checkpoints,context["data"],context["group"])
                checkpoints[stage]=receipt
                (OUT/"persistence-checkpoints.json").write_text(json.dumps(checkpoints,sort_keys=True))
                print("PERSIST_CHECK",stage,json.dumps(receipt,sort_keys=True),flush=True)
                recorder.ack(path)
                previous=epoch
            return original_wait(test,directory,pattern,previous)
        return original_wait(test,directory,pattern,since)
    phone.clip=observed
    recorder.wait_for=wait
    try: d09.record(bundle)
    finally:
        phone.clip=original_clip
        recorder.wait_for=original_wait
def verified_checkpoints(receipts):
    need(isinstance(receipts,dict) and set(receipts)==set(STAGES),"incomplete cold checkpoints")
    earlier={}
    for stage in STAGES:
        validate_snapshot(stage,receipts[stage],earlier)
        earlier[stage]=receipts[stage]
    return receipts["first"]["type"]
def contract(result):
    keys=CORE|{"native_type","first_storage","stopped_storage","second_storage","distinct_processes","source_original"}
    need(isinstance(result,dict) and set(result)==keys and all(v is True for v in result.values()),"cold persistence acceptance")
def collect(route):
    pre=d09.read_json(OUT/"persistence-pre.json")
    receipts=d09.read_json(OUT/"persistence-checkpoints.json")
    first_type=verified_checkpoints(receipts)
    final=storage(route,smoke.container("data"),smoke.container(smoke.GROUP),pre)
    need(final["type"]==first_type,"final native route marker changed")
    logs=d09.evidence_file(OUT/"run.log",8<<20).decode(errors="replace")
    need(logs.count("D09 source-bytes-confirmed ")==1,"independent donor source bytes not confirmed")
    result=dict(final["core"],native_type=True,first_storage=True,stopped_storage=True,second_storage=True,distinct_processes=True,source_original=True)
    (OUT/"checks.json").write_text(json.dumps(result,sort_keys=True))
    contract(result)
    print("PERSIST_FINAL",route,final["type"],flush=True)
def validate_logs(route,logs):
    marks=list(m.marks(route,"txt"));marks.insert(1,"save-root")
    marks+=["before-restart","reader-terminated","second-launch","second-enter","second-inventory","second-collected","second-read","second-original-text","second-listen-enabled","after-restart","source-check-start","source-check-root","source-check-select","source-bytes-confirmed"]
    ordered=["D09 "+x+" " for x in marks]
    cold_at="D09 enter " if route=="share" else "D09 open-files-root "
    at=ordered.index(cold_at)
    ordered[at:at]=["PERSIST_COLD "+route+" no-reader-process","MATRIX_PRE "+route+" txt "]
    for phase,stage in zip(PHASES,STAGES):
        key={"before-restart":"before-restart","terminated":"reader-terminated","after-restart":"after-restart"}[phase]
        ordered.insert(ordered.index("D09 "+key+" ")+1,"PERSIST_CHECK "+stage+" ")
    cursor=0
    for key in ordered:
        pos=logs.find(key,cursor)
        need(pos>=cursor,"missing ordered route/cold/source mark: "+key)
        cursor=pos+len(key)
    experiment_line="PERSIST_EXPERIMENT "+EXPERIMENT+" "+route+" "+TEST_SHA+" "+OBSERVERS[route][1]
    need(logs.splitlines().count(experiment_line)==1,"wrong or missing explicit persistence preparation identity")
    need(logs.splitlines().count("PERSIST_COLD "+route+" no-reader-process")==1,"wrong or duplicate cold process receipt")
    need(logs.count("D09 source-bytes-confirmed ")==1,"wrong or duplicate donor re-read")
    pre=re.findall(r"(?m)^MATRIX_PRE "+route+r" txt (.+)$",logs)
    need(len(pre)==1,"missing/duplicate isolated initial receipt")
    if route=="open": need(json.loads(pre[0])=={"initial_group_empty":True},"wrong initial Open state")
    receipts={}
    for stage in STAGES:
        rows=re.findall(r"(?m)^PERSIST_CHECK "+stage+r" (.+)$",logs)
        need(len(rows)==1,"missing/duplicate host checkpoint")
        receipts[stage]=json.loads(rows[0])
    actual=verified_checkpoints(receipts)
    if route=="share":
        need(json.loads(pre[0])=={"one_staged":True,"bytes_match":True,"typed_provider":True,"identifier":actual},"wrong initial actual Share type")
    need(re.findall(r"(?m)^PERSIST_FINAL "+route+r" ([A-Za-z0-9.-]+)$",logs)==[actual],"final route evidence mismatch")
    for mark in ("SHARE_ROUTE_HOST_MATRIX_OK","SHARE_ROUTE_GENERATED_BUNDLES_OK"):
        need(mark in logs,"missing native host/bundle gate")
def validate(route):
    d09.CASE=m.case(route,"txt")
    original=d09.successful_checks
    d09.successful_checks=contract
    try: d09.validate(hevc=True)
    finally:d09.successful_checks=original
    validate_logs(route,d09.evidence_file(OUT/"run.log",8<<20).decode(errors="replace"))
def emit_run():
    verify_inputs()
    code=m.emit_run("txt")
    for mode in ("prepare","record","collect","validate"):
        code=m.replace(code,'ci/share-format-matrix/matrix.py '+mode+' "$route" txt','ci/share-persistence-draft/persistence.py '+mode+' "$route"')
    return code
if __name__=="__main__":
    mode,*args=sys.argv[1:]
    if mode=="emit-run":
        need(not args,"no emit arguments")
        sys.stdout.write(emit_run())
    else:
        route,*rest=args
        need(route in smoke.CASES,"actual route")
        if mode=="record":
            need(len(rest)==1,"bundle")
            record(route,rest[0])
        else:
            need(not rest,"extra arguments")
            {"prepare":prepare,"collect":collect,"validate":validate}[mode](route)
