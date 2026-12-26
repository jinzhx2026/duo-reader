"""Dormant PDF cooperative coordinator. No process-group or hard-bound claim."""
import argparse
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))

SETUP="D09_PDF_SETUP_MONOTONIC"
CASE="DuoReaderUITests/PDFDualRootTests/testTwoBooksRemainIndependent"
RUNTIME="com.apple.CoreSimulator.SimRuntime.iOS-27-3"
ADMISSION=Path("ci/pdf-deadline-admission-draft/admission.py")
CANDIDATE=Path("ci/pdf-dual-picker-draft/root_ready.py")
PINS={ADMISSION:"e74b09d05775681fbcb75972dd82d9a8101209d309312a16ae522c77213e8484",
      CANDIDATE:"21d64d628ce2ad4b530926bf834949c0c717cd4fee8ec820b1d649f4bdead877"}
DERIVED="925e8565daf77433cc6b227f70569690e2ccee2fff43f230c34e62913eb3a260"
LOG=Path("citation-proof/run.log")

def require(ok,msg):
    if not ok:raise RuntimeError(msg)

def sha(data):return hashlib.sha256(data).hexdigest()

def load_module(root,path,name):
    p=root/path
    require(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==PINS[path],"reviewed coordinator input drift")
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
    return m

def modules(root):
    return load_module(root,ADMISSION,"pdf_admission"),load_module(root,CANDIDATE,"pdf_picker")

def append_log(root,line):
    # Never create or synthesize evidence if actual runner did not create it.
    p=root/LOG
    if not p.exists():return
    fd=os.open(p,os.O_WRONLY|os.O_APPEND|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"ab") as out:
        import stat
        st=os.fstat(out.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=8<<20,"unsafe private run log")
        out.write((line+"\n").encode())

def ledger_rows(a,d,path):
    raw=d.regular(path,a.MAX_LEDGER)
    require(raw.endswith(b"\n"),"truncated phase ledger")
    rows=[json.loads(line,object_pairs_hook=a.unique_pairs) for line in raw.decode().splitlines()]
    return rows,raw

def fresh_inventory():
    # Read-only exact query, no broad cleanup or claimed process-tree kill.
    # A timeout is UNKNOWN, never proof of absence.
    raw=sp.check_output(["xcrun","simctl","list","devices","-j"],timeout=60)
    require(0<len(raw)<=8<<20,"invalid fresh inventory size")
    return json.loads(raw)

def native_cleanup_ok(log):
    rows=re.findall(r"(?m)^D09_CLEANUP (\{[^\n]+\})$",log)
    if len(rows)!=1:return False
    try:
        row=json.loads(rows[0])
        return isinstance(row,dict) and row.get("cleanupConfirmed") is True
    except (TypeError,ValueError):return False

def gate(root):
    # Existing strict gate is called once; wrapper does not run
    # root_ready.run_disposable (which would duplicate it).
    p=root/LOG
    fd=os.open(p,os.O_WRONLY|os.O_APPEND|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"ab") as log:
        import stat
        st=os.fstat(log.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=8<<20,"unsafe private original gate log")
        sp.run(["python3","-I","-B","ci/d09_original_gate.py","--case",CASE],cwd=root,
               stdout=log,stderr=sp.STDOUT,check=True)

def finish(root,a,d,ledger,native_ok,*,now=time.monotonic,query=fresh_inventory,strict=gate):
    import stage
    rows,raw=ledger_rows(a,d,ledger)
    timeline,index,device,denied,cleanup_attempt,last=a.replay(root,rows)
    require(device is not None and cleanup_attempt,"exact registered cleanup attempt absent")
    # Don't call any success path after invalid/stale time. Reserve cleanup
    # independently for the genuine fresh inventory query. Original EXIT
    # trap remains sole cleanup actor; no fallback sweeping or retries.
    t=a.clock(now());require(t>=last,"monotonic clock regression")
    timeline.admit("cleanup",t,60)
    inventory=query()
    cleanup=a.helper(root).cleanup_state("created_registered",device,inventory,RUNTIME)
    require(cleanup is a.helper(root).Cleanup.ABSENCE_CONFIRMED,"independent exact UUID absence unconfirmed")
    append_log(root,"D09 PDF_DEADLINE_INDEPENDENT_ABSENCE_CONFIRMED")
    require(native_ok and not denied and index==len(a.PHASES)-1,"native or phase admission incomplete")
    log=d.regular(root/LOG,8<<20).decode(errors="replace")
    require(native_cleanup_ok(log),"original cleanup outcome missing/failed")
    phone=json.loads(d.regular(root/"citation-proof/phone.json",4096))
    require(a.exact_uuid(phone.get("udid"))==device and phone.get("case")==CASE and phone.get("runtime")==RUNTIME,
            "actual native receipt UUID/case/runtime mismatch")
    row=stage.access(root,a,ledger,"admit","strict",clock=now)
    require(row["kind"]=="admitted","strict original full phase allowance denied")
    strict(root)
    final,raw=ledger_rows(a,d,ledger)
    _,index,uid,denied,clean,_=a.replay(root,final)
    require(index==len(a.PHASES) and uid==device and clean and not denied,"final admission ledger incomplete")
    # This label is proof of cooperative admissions + actual normal
    # successful native runner + independent exact absence + strict gate,
    # not a hard bound or proof all descendant sessions were killed.
    append_log(root,"D09 PDF_DEADLINE_LEDGER "+base64.b64encode(raw).decode("ascii"))
    append_log(root,"D09 PDF_DEADLINE_COOPERATIVE_OK "+sha(raw))
    return True

def run(root,setup_start):
    a,c=modules(root);c.pin_inputs(root);d=c.helper(root)
    require(not (root/"citation-proof").exists() and not (root/"citation-proof").is_symlink(),"fresh proof directory required")
    require(not sp.check_output(["git","status","--short","--untracked-files=all"],cwd=root),"clean disposable checkout required")
    source=c.transform_runner(c.regular(root/c.RUNNER),root,True)
    require(sha(source)==c.RUNNER_POST[True],"precompiled exact runner drift")
    import stage
    raw=stage.transform(source,a);require(sha(raw)==DERIVED,"admission runner postimage drift")
    with tempfile.TemporaryDirectory(prefix="pdf-admission-coordinator-") as tmp:
        folder=Path(tmp).resolve();ledger=folder/"admission.jsonl"
        stage.access(root,a,ledger,"init",setup_start)
        runner=folder/"run.sh";runner.write_bytes(raw)
        require(sha(d.regular(runner))==DERIVED,"derived runner write drift")
        bound=folder/"bound";bound.mkdir(mode=0o700)
        env=dict(os.environ,**{d.ENV:str(bound),a.ENV:str(ledger)})
        # No run_group, detached-contract assertion, or shorter wait. Bash
        # EXIT trap and all native recorder handshakes stay intact.
        native=sp.run(["bash",str(runner),"--hevc-return-ax"],cwd=root,env=env,check=False)
        try:
            return finish(root,a,d,ledger,native.returncode==0)
        except (RuntimeError,ValueError,TypeError,KeyError,OSError,sp.SubprocessError) as e:
            # Actual partially emitted evidence remains untouched except a
            # bounded private failure classification; never fabricate receipt.
            append_log(root,"D09 PDF_DEADLINE_COOPERATIVE_FAILED "+type(e).__name__)
            return False

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("run-disposable",))
    p.parse_args()
    setup=os.environ.get(SETUP)
    require(isinstance(setup,str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",setup),"authoritative setup clock missing")
    return 0 if run(Path.cwd(),setup) else 1
if __name__=="__main__":raise SystemExit(main())
