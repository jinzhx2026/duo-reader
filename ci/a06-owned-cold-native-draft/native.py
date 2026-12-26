"""Actual A06 Files/cold read-only checkpoints and original recording checker."""
import argparse,hashlib,json,math,os,plistlib,re,stat,subprocess as sp,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
CI=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(CI/"d09"),str(CI/"start-ab"),str(CI)]
import d09,ab
sys.path.insert(0,str(Path(__file__).resolve().parent))
import source as src
OUT=Path("citation-proof");CASE=src.CASE
PHASES=("before-restart","terminated","after-restart")
STAGES=("first","stopped","reopened")
LOG_LIMIT=8<<20
DIGEST=d09.DIGEST
EXPECTED=d09.EXPECTED
NAME="OrbitHarbor"
BUNDLE="com.jin.duoreader"
def need(ok,msg):d09.require(ok,msg)
def read_container():
    udid=os.environ["PHONE_UDID"]
    need(re.fullmatch(r"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}",udid) is not None,"exact device UUID")
    raw=sp.check_output(["xcrun","simctl","get_app_container",udid,BUNDLE,"data"],text=True,timeout=8).strip()
    p=Path(raw);need(p.is_absolute() and p.is_dir(),"actual app data container unavailable")
    resolved=p.resolve(strict=True)
    expected=(Path.home()/"Library/Developer/CoreSimulator/Devices"/udid/"data/Containers/Data/Application").resolve()
    need(resolved.parent==expected,"wrong exact simulator app container")
    return resolved
def pids():
    raw=sp.check_output(["/bin/ps","-ww","-axo","pid=,comm="],text=True,timeout=5)
    return sorted(ab.process_ids(raw,os.environ["PHONE_UDID"]))
def storage(data):
    root=data/"Library/Application Support/Collection"
    need(root.is_dir() and not root.is_symlink(),"actual collection")
    file=root/(DIGEST+".txt")
    need(d09.evidence_file(file,len(EXPECTED))==EXPECTED,"exact original TXT")
    actual=[f.name for f in root.iterdir() if f.suffix.lower() in (".txt",".epub",".pdf",".docx")]
    need(actual==[file.name],"unexpected/duplicate archive")
    catalog=d09.read_json(root/"index.json")
    rows=catalog["volumes"]
    need(isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict) and all(rows[0].get(k)==v for k,v in {"id":DIGEST,"title":NAME,"file":file.name,"source":None}.items()),"exact single local volume")
    incoming=root/"Incoming"
    need(d09.absent(incoming) or incoming.is_dir() and not incoming.is_symlink() and not any(incoming.iterdir()),"incoming pending files")
    need(d09.evidence_file(data/src.PREFERENCE_CALLBACK,64)==b"single-match","durable actual single selected callback")
    return {"archive_bytes":True,"archive_single":True,"catalog":True,"no_pending":True,"durable_single_callback":True}
class UniqueDict(dict):
    def __setitem__(self,k,v):
        if k in self:raise ValueError("duplicate plist field")
        super().__setitem__(k,v)
def appearance(data):
    raw=d09.evidence_file(data/"Library/Preferences"/(BUNDLE+".plist"),1<<20)
    p=plistlib.loads(raw,dict_type=UniqueDict)
    need(type(p.get("desk.points")) is int and p["desk.points"]==22 and p.get("desk.stock")=="薄荷","persisted owned font/paper mismatch")
    dim=p.get("desk.dim")
    need(type(dim) in (int,float) and math.isfinite(dim) and abs(dim-0.18)<=1e-6,"persisted exact 82 percent brightness mismatch")
    return {"points":22,"paper":"薄荷","brightness":82}
def initial_checks(data):
    flags=d09.library(data)
    lifecycle={name:d09.lifecycle_marker(data/"tmp"/("d09-"+name),name=="selected") for name in ("handoff","created","cancelled","dismissed","selected")}
    if not d09.absent(data/"tmp/d09-cancelled"):lifecycle["cancelled"]=True
    checks=dict(flags,lifecycle=lifecycle);d09.successful_checks(checks)
    return checks
def validate_snapshot(stage,view,earlier):
    need(set(view)=={"storage","appearance","pids"} and view["storage"]=={"archive_bytes":True,"archive_single":True,"catalog":True,"no_pending":True,"durable_single_callback":True},"checkpoint storage")
    need(view["appearance"]=={"points":22,"paper":"薄荷","brightness":82},"checkpoint exact appearance")
    ids=view["pids"];need(isinstance(ids,list) and all(type(x) is int and x>0 for x in ids),"checkpoint PID shape")
    if stage=="first":need(not earlier and len(ids)==1,"first unique reader process")
    elif stage=="stopped":need(set(earlier)=={"first"} and ids==[],"reader not truly stopped")
    elif stage=="reopened":need(set(earlier)=={"first","stopped"} and len(ids)==1 and ids!=earlier["first"]["pids"],"distinct cold reader process")
    else:raise RuntimeError("unexpected checkpoint")
def checkpoint(stage,earlier,data):
    deadline=time.monotonic()+25;last=None
    while time.monotonic()<deadline:
        try:
            result={"storage":storage(data),"appearance":appearance(data),"pids":pids()}
            validate_snapshot(stage,result,earlier)
            if stage=="first":
                checks=initial_checks(data)
                with (OUT/"checks.json").open("x") as f:json.dump(checks,f,sort_keys=True)
            return result
        except (OSError,RuntimeError,ValueError,KeyError,TypeError,sp.SubprocessError) as error:
            last=type(error).__name__;time.sleep(.2)
    raise RuntimeError("checkpoint not verified "+stage+" "+str(last))
def record(bundle):
    import record_phone_layout as phone
    import record_shelf76 as recorder
    d09.CASE=CASE
    original_wait=recorder.wait_for;original_clip=phone.clip
    snapshots={};data=None
    def clip(name,*args):
        if name=="02-import":
            need(pids()==[],"reader already running before cold import")
            print("A06_COLD no-reader-process",flush=True)
        return original_clip(name,*args)
    def wait(test,directory,pattern,since):
        nonlocal data
        if pattern=="02-import.end":
            previous=since
            for stage,phase in zip(STAGES,PHASES):
                path=original_wait(test,directory,"02-import."+phase,previous)
                epoch=float(d09.evidence_file(path,64))
                need(math.isfinite(epoch) and epoch>=previous,"stale checkpoint signal")
                if data is None:data=read_container()
                need(read_container()==data,"app container changed across same installed reader")
                snapshot=checkpoint(stage,snapshots,data)
                snapshots[stage]=snapshot
                print("A06_CHECKPOINT",stage,json.dumps(snapshot,sort_keys=True),flush=True)
                recorder.ack(path);previous=epoch
            return original_wait(test,directory,pattern,previous)
        return original_wait(test,directory,pattern,since)
    phone.clip=clip;recorder.wait_for=wait
    try:d09.record(bundle)
    finally:phone.clip=original_clip;recorder.wait_for=original_wait
    need(set(snapshots)==set(STAGES),"missing live checkpoint")
def collect():
    # At final host storage check the XCTest may already have terminated
    # its app; distinct live/stopped/reopened PID evidence is from barriers.
    data=read_container()
    final={"storage":storage(data),"appearance":appearance(data)}
    print("A06_FINAL",json.dumps(final,sort_keys=True),flush=True)
    d09.successful_checks(d09.read_json(OUT/"checks.json"))
def validate_log(log,fixture_sha):
    lines=log.splitlines()
    need(lines.count("A06_SOURCE_PREPARED "+src.EXPERIMENT+" "+fixture_sha)==1,"exact source/case identity")
    need(lines.count("A06_COLD no-reader-process")==1,"cold import evidence")
    need(lines.count("A06_GENERATED_SCOPE audit-before")==1 and lines.count("A06_GENERATED_SCOPE audit-after")==1,"strict generated scope evidence")
    for path in ("Config/Reader.plist","Config/Share.plist"):
        hashes=re.findall(r"(?m)^GENERATED_PLIST "+re.escape(path)+r" ([0-9a-f]{64})$",log)
        need(len(hashes)==2 and hashes[0]==hashes[1],"generated plist byte identity across build")
    marks=("save-root","save","enter","a06-home-desk","a06-home-reading","a06-home-paper","a06-home-brightness","a06-home-done","inventory-dismissed","reader-root","reader-select","reader-returned","inventory-restored","original-text","listen-enabled","a06-owned-desk","a06-owned-font-decrease","a06-owned-paper","a06-brightness-adjust","a06-brightness-82","a06-owned-done","a06-return-library","a06-reverse-desk","a06-reverse-reading","a06-reverse-done","a06-settings-roundtrip","a06-before-restart","a06-reader-terminated","a06-second-launch","a06-second-enter","a06-second-inventory","a06-second-read","a06-second-original-text","a06-second-tools","a06-second-desk","a06-second-done","a06-cold-settings-verified")
    expected=["D09 "+x+" " for x in marks]
    for key,stage in (("a06-before-restart","first"),("a06-reader-terminated","stopped"),("a06-cold-settings-verified","reopened")):
        expected.insert(expected.index("D09 "+key+" ")+1,"A06_CHECKPOINT "+stage+" ")
    cursor=0
    for key in expected:
        pos=log.find(key,cursor)
        need(pos>=cursor and log.count(key)==1,"missing/duplicate/reordered real marker "+key.strip())
        cursor=pos+len(key)
    need(log.count("D09 reader-select ")==1,"repeated actual import selection")
    snapshots={}
    for stage in STAGES:
        prefix="A06_CHECKPOINT "+stage+" ";rows=[x[len(prefix):] for x in lines if x.startswith(prefix)]
        need(len(rows)==1,"checkpoint count")
        view=json.loads(rows[0],object_pairs_hook=d09.unique_pairs)
        validate_snapshot(stage,view,snapshots);snapshots[stage]=view
    finals=[x[len("A06_FINAL "):] for x in lines if x.startswith("A06_FINAL ")]
    need(len(finals)==1 and json.loads(finals[0],object_pairs_hook=d09.unique_pairs)=={k:snapshots["reopened"][k] for k in ("storage","appearance")},"final storage/appearance differs")
    clean=[x[len("A06_CLEANUP "):] for x in lines if x.startswith("A06_CLEANUP ")]
    need(len(clean)==1,"exact cleanup receipt count")
    result=json.loads(clean[0],object_pairs_hook=d09.unique_pairs)
    need(result=={"steps":{"shutdown":"ok","delete":"ok","cleanupVerify":"ok"},
        "observations":{"cleanupVerify":"absent"},"shutdownConfirmed":True,
        "deleteConfirmed":True,"shutdownStateObserved":False,
        "cleanupAbsenceConfirmed":True,"cleanupConfirmed":True},"exact cleanup not confirmed")
def validate(ref=None,proof=None,manifest_run=None,manifest_commit=None):
    global OUT
    if proof is not None:
        OUT=Path(proof);d09.OUT=OUT
        need(manifest_run is not None and manifest_commit is not None,"authenticated receipt identity required")
    # Historical d09 validator unchanged; exact new case substituted locally,
    # plus strict original table/decoder gate after actual checkpoint checks.
    m=d09.read_json(Path(src.DIR)/"manifest.json")
    need(src.sha((Path(src.DIR)/"manifest.json").read_bytes())==src.MANIFEST_SHA,"exact manifest")
    log=d09.evidence_file(OUT/"run.log",LOG_LIMIT).decode(errors="replace")
    validate_log(log,m["fixture_sha"])
    d09.CASE=CASE;d09.validate(hevc=True)
    created=re.findall(r"(?m)^A06_CREATED_UUID ([0-9A-Fa-f-]{36})$",log)
    need(len(created)==1 and created[0].lower()==d09.read_json(OUT/"phone.json")["udid"].lower(),"exact created/recorded/cleaned device binding")
    import d09_original_gate as gate
    gate.CASES={CASE}
    result=gate.verify(OUT,case=CASE,manifest_run=manifest_run,manifest_commit=manifest_commit)
    print("D09 ORIGINAL SAMPLE GATE OK",json.dumps(result,sort_keys=True),flush=True)
    print("A06_REAL_FILES_COLD_APPEARANCE_PASS",flush=True)
def cleanup():
    from importlib.util import spec_from_file_location,module_from_spec
    p=CI/"exact-uuid-cleanup-v2-draft/cleanup.py"
    need(src.sha(p.read_bytes())=="1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f","exact cleanup adapter")
    spec=spec_from_file_location("a06_cleanup",p);m=module_from_spec(spec);spec.loader.exec_module(m)
    udid=os.environ["PHONE_UDID"]
    log=d09.evidence_file(OUT/"run.log",LOG_LIMIT).decode(errors="replace")
    need(log.splitlines().count("A06_CREATED_UUID "+udid)==1,"fresh owned create not bound")
    result=m.cleanup(udid)
    print("A06_CLEANUP",json.dumps(result,sort_keys=True),flush=True)
    need(result.get("cleanupConfirmed") is True,"exact cleanup failed")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("record","collect","validate","cleanup","verify-receipt"));p.add_argument("argument",nargs="?");p.add_argument("--proof",type=Path);p.add_argument("--run");p.add_argument("--commit");a=p.parse_args()
    if a.mode=="record":record(a.argument)
    elif a.mode=="collect":collect()
    elif a.mode=="validate":validate(a.argument)
    elif a.mode=="verify-receipt":
        need(a.proof is not None,"authenticated extracted proof path required")
        validate(proof=a.proof,manifest_run=a.run,manifest_commit=a.commit)
    else:cleanup()
