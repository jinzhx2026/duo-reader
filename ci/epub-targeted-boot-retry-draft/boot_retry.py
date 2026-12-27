"""Dormant exact EPUB16 same-UUID bootstatus timeout remedy; no invocation on import."""
import argparse,ast,hashlib,json,math,os,re,signal,subprocess as sp,sys,tempfile,time,types,uuid
from pathlib import Path
DIR="ci/epub-targeted-boot-retry-draft"
POLICY="EPUB16-SAME-UUID-BOOTSTATUS-1"
ACTUAL="29b12e4a4b89eb6c96745f0168eb4bee690eabbc";ACTUAL_TREE="223c52927fc37f201c82ffbac7e3cda79c675061"
AB="ci/start-ab/ab.py";PHONE="ci/record_phone_layout.py";TARGET="ci/epub-targeted-resume-draft/target.py"
PINS={AB:"9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2",PHONE:"66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9",TARGET:"e0072493beebae261138c00d08f7a3810ec58502f526386fe8683c3d4562782d"}
OLD_RUNNER="17c97ec90c17325583b517c92ecbd4e7570c34fca6707a0422ce7af4b47c44af"
NEW_RUNNER="41383b5bee414d22756de0e6e478e3b4567ee8e5f3e81dbb543b7d615baa7ea4"
FIRST=240;RETRY=180;REAP=10;ABSENCE=5
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def exact(repo,name):
    p=repo/name;need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1,"unsafe reviewed source")
    raw=p.read_bytes();need(sha(raw)==PINS[name] and raw==git(repo,"show","HEAD:"+name)==git(repo,"show",ACTUAL+":"+name),"exact actual reviewed source drift "+name);return raw
def module(repo,name):
    raw=exact(repo,name);m=types.ModuleType("epub16_boot_"+Path(name).stem);m.__file__=str(repo/name);exec(compile(raw,m.__file__,"exec"),m.__dict__);return m
def identity(value):
    need(type(value) is str and re.fullmatch(r"[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}",value) and str(uuid.UUID(value)).upper()==value,"exact fresh device UUID");return value
def context(repo):
    git(repo,"merge-base","--is-ancestor",ACTUAL,"HEAD")
    need(git(repo,"show","-s","--format=%T",ACTUAL).decode().strip()==ACTUAL_TREE,"exact actual activation tree")
    for p in PINS:exact(repo,p)
def group_absent(pgid):
    end=time.monotonic()+ABSENCE
    while True:
        try:os.killpg(pgid,0)
        except ProcessLookupError:return True
        if time.monotonic()>=end:return False
        time.sleep(0.05)
def reap(proc):
    # This PGID belongs exclusively to our newly created session. Never
    # enumerate or kill other device processes or reuse an existing group.
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    proc.communicate(timeout=REAP)
    need(proc.poll() is not None and group_absent(proc.pid),"owned bootstatus group still present")
def owned_status(args,r,label,timeout):
    need(label in ("status","status-retry") and timeout==(FIRST if label=="status" else RETRY),"exact bounded status step")
    r["stage"]="boot-"+label;row={"step":label};r.setdefault("bootSteps",[]).append(row);t=time.monotonic();proc=None
    try:
        proc=sp.Popen(args,stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
        try:proc.communicate(timeout=timeout)
        except sp.TimeoutExpired:
            row["status"]="timeout"
            try:reap(proc)
            except Exception:
                row["status"]="unreaped";raise
            row["ownedGroupReaped"]=True
            raise
        except BaseException:
            # Interruption must never become a retry. Stop only this owned group.
            reap(proc);row["ownedGroupReaped"]=True;raise
        need(proc.returncode is not None and group_absent(proc.pid),"owned bootstatus group still present")
        row["ownedGroupReaped"]=True;row["code"]=proc.returncode
        row["status"]="ok" if proc.returncode==0 else "nonzero"
        if proc.returncode:raise sp.CalledProcessError(proc.returncode,args)
    except BaseException:
        row.setdefault("status","error");raise
    finally:row["seconds"]=round(time.monotonic()-t,3)
def status_with_retry(udid,r,sim):
    identity(udid);args=[*sim,"bootstatus",udid,"-b"]
    try:owned_status(args,r,"status",FIRST)
    except sp.TimeoutExpired:
        steps=r["bootSteps"]
        need(len(steps)==2 and steps[0].get("step")=="command" and steps[0].get("status")=="ok" and steps[0].get("code")==0 and steps[1].get("step")=="status" and steps[1].get("status")=="timeout" and steps[1].get("ownedGroupReaped") is True,"same UUID retry admission failed")
        # No re-create, erase, reboot or fallback to a state string.
        owned_status(args,r,"status-retry",RETRY)
def derived_boot(repo):
    ab=module(repo,AB);raw=exact(repo,AB).decode();nodes=[x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name=="boot_device"]
    need(len(nodes)==1,"exact old boot function")
    text=ast.get_source_segment(raw,nodes[0]);anchor="    boot_step(r,'status',[*SIM,'bootstatus',udid,'-b'],240)"
    need(text.count(anchor)==1,"exact old status anchor")
    body=text.replace(anchor,"    status_with_retry(udid,r,SIM)")
    ab.status_with_retry=status_with_retry;exec(compile(body,ab.__file__,"exec"),ab.__dict__)
    return ab
def native_boot(repo,uid):
    context(repo);uid=identity(uid);need(os.environ.get("PHONE_UDID")==uid,"exact currently owned fresh device")
    r={"uid":uid,"policy":POLICY}
    recorder=repo/"ci/record_shelf76.py"
    need(recorder.resolve()==recorder and sha(recorder.read_bytes())==module(repo,TARGET).RECORDER_POST,"exact prepared recorder before native boot")
    # Exact historical phone helper is used after successful owned status.
    sys.path.insert(0,str(repo/"ci"))
    try:
        ph=module(repo,PHONE);ab=derived_boot(repo);confirm=ph.confirm
        def dedicated(*args):
            row=confirm(*args);need(row.get("name")=="PhoneLayout","fresh dedicated phone name");return row
        ph.confirm=dedicated
        try:
            ab.boot_device(uid,r,ph,retry_list=True)
            r["ready"]=True;r["readyEpoch"]=time.time()
        finally:
            print("D09_BOOT",json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
    finally:sys.path.pop(0)
def run_source(repo):
    context(repo);t=module(repo,TARGET);raw=t.run_source(repo);need(sha(raw)==OLD_RUNNER,"exact old targeted runner")
    text=raw.decode();start="python3 -I -B - <<'BOOT_D09'\n";end="\nBOOT_D09\n"
    need(text.count(start)==text.count(end)==1,"exact boot block boundary")
    before,rest=text.split(start,1);body,after=rest.split(end,1)
    expected='''import json, os, sys
sys.path[:0]=["ci/start-ab","ci"]
import ab, record_phone_layout as ph
r={}
try:
    ab.boot_device(os.environ["PHONE_UDID"],r,ph,retry_list=True)
finally:
    print("D09_BOOT",json.dumps(r,sort_keys=True),flush=True)'''
    need(body==expected,"exact old targeted boot block")
    out=(before+'python3 -I -B '+DIR+'/boot_retry.py boot --udid "$PHONE_UDID"\n'+after).encode()
    return out
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,"duplicate boot report key");d[k]=v
    return d
def verify_boot(log,uid):
    uid=identity(uid);text=log.decode("utf-8","strict")
    rows=re.findall(r"^D09_BOOT (\{[^\n]+\})$",text,re.M);need(len(rows)==1,"exact boot retry report required")
    r=json.loads(rows[0],object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite boot report")))
    need(set(r)=={"uid","policy","stage","bootSteps","ready","readyEpoch"} and r["uid"]==uid and r["policy"]==POLICY and r["stage"]=="boot-freshness" and r["ready"] is True,"actual successful same-UUID boot required")
    s=r["bootSteps"];names=[x["step"] for x in s]
    retry="status-retry" in names;list_retry="list-retry" in names
    expected=["command","status"]+(["status-retry"] if retry else [])+["list"]+(["list-retry"] if list_retry else [])+["model","runtime","freshness"]
    need(names==expected,"exact boot step sequence")
    for x in s:
        n=x["step"];status="timeout" if (n=="status" and retry) or (n=="list" and list_retry) else "ok"
        if n=="command" and not retry:need(x["status"] in ("ok","nonzero"),"actual initial boot command")
        else:need(x["status"]==status,"actual successful boot status/identity")
        fields={"step","status","seconds"}|({"code"} if x["status"] in ("ok","nonzero") else set())|({"ownedGroupReaped"} if n.startswith("status") else set())
        need(set(x)==fields and type(x["seconds"]) in (int,float) and math.isfinite(x["seconds"]) and x["seconds"]>=0,"exact boot step report schema")
        if "code" in x:need(type(x["code"]) is int and ((x["code"]==0)==(x["status"]=="ok")),"actual boot exit code")
        if n.startswith("status"):need(x["ownedGroupReaped"] is True,"owned bootstatus group not reaped")
        if status=="timeout":need(x["seconds"]>=(FIRST if n=="status" else 60)-0.1,"reported timeout did not reach its bounded wait")
    entered=re.findall(r"^D09 enter ([0-9]+(?:\.[0-9]+)?)$",text,re.M)
    epoch=r["readyEpoch"];need(len(entered)==1 and type(epoch) in (int,float) and math.isfinite(epoch) and 0<epoch<=float(entered[0]),"boot readiness before actual UI")
    need(text.index("D09 DECODER_PREFLIGHT_OK ")<text.index("D09_BOOT ")<text.index("D09 enter "),"boot preflight/UI chronology")
    return dict(scope=POLICY,uid=uid,retryUsed=retry,readyEpoch=epoch)
def disposable(repo):
    need(not git(repo,"status","--short","--untracked-files=all") and not os.path.lexists(repo/"citation-proof"),"clean fresh disposable checkout")
    t=module(repo,TARGET);t.pin_clean(repo);raw=run_source(repo);need(sha(raw)==NEW_RUNNER,"exact derived target runner")
    old=os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(prefix="epub16-boot-retry-") as folder:
            top=Path(folder).resolve();bound=top/"bound";bound.mkdir(mode=0o700);runner=top/"run.sh";runner.write_bytes(raw)
            h=t.helper(repo);sp.run(["bash",str(runner),"--resume-hevc"],cwd=repo,env=dict(os.environ,**{h.ENV:str(bound)}),check=True)
        out=repo/"citation-proof";row=t.cleanup(repo)
        phone=json.loads((out/"phone.json").read_bytes(),object_pairs_hook=unique)
        need(phone["udid"]==row["udid"],"same cleaned phone")
        verify_boot((out/"run.log").read_bytes(),phone["udid"])
    finally:os.umask(old)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("boot","run-disposable"));p.add_argument("--udid");a=p.parse_args();root=Path.cwd().resolve()
    if a.mode=="boot":native_boot(root,a.udid)
    else:need(a.udid is None,"no external UUID allowed");disposable(root)
