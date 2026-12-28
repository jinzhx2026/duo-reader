"""Dormant signed generic compile-only private sender. No device commands."""
import argparse
import json
import os
import platform
from pathlib import Path
import re
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import contract as c

def prepare(repo,out):
    s,_=c.inputs(repo);m=s.prepare(repo,out)
    print(c.canon(dict(sourceMapSHA256=s.sha(s.canon(m)),sourceFiles=len(m))).decode())
def run(repo,scratch,run,commit,origin):
    repo=Path(repo).resolve();scratch=Path(scratch)
    c.need(re.fullmatch("[1-9][0-9]{0,19}",run) and re.fullmatch("[a-f0-9]{40}",commit) and c.git(repo,"rev-parse","HEAD").decode().strip()==commit,"exact activation identity")
    c.tracked(repo,commit)
    c.need(platform.system()=="Darwin" and platform.machine()=="arm64","exact standard native host")
    c.need(os.environ.get("GITHUB_RUN_ID")==run and os.environ.get("GITHUB_SHA")==commit,"actual GitHub run identity")
    s,b=c.inputs(repo,derived=True);owned=s.load(repo,list(s.PINS)[4])
    scratch=owned._work(scratch);c.need(not any(scratch.iterdir()) and not scratch.is_relative_to(repo) and not repo.is_relative_to(scratch),"fresh private scratch")
    root,work,archive,derived=c.paths(scratch)
    origin=c.clock(origin);deadline=origin+c.TOTAL
    plan=c.full_plan(s,b,repo,scratch)
    trace=[];report=dict(schema=c.SCHEMA,run=run,commit=commit,status="blocked",origin=origin,deadline=deadline,repo=str(repo),scratch=str(scratch),python=sys.executable,trace=trace)
    try:
        clock=b.Clock(origin,deadline,plan,audit_reserve=c.AUDIT,transfer_reserve=c.OUTER_RESERVE)
        clock.reserve(time.monotonic())
        env=owned._env(scratch)
        for label in ("prepare-source","fetch-generator"):
            at=time.monotonic();(name,cap,argv,cwd),cutoff=clock.next(label,at)
            row=dict(label=name,start=at,cap=cap,cutoff=cutoff,argv=list(argv),cwd=str(cwd));trace.append(row)
            try:
                a,z=owned._run(argv,cwd,env,timeout=cap,stage_deadline=cutoff,stdout_cap=c.STREAM,stderr_cap=c.STREAM)
                row.update(end=time.monotonic(),status="ok",stdout=c.stream(a),stderr=c.stream(z))
            except Exception as exc:
                row.update(end=time.monotonic(),status="error",error=type(exc).__name__);raise
            if label=="prepare-source":c.need(a==c.canon(dict(sourceMapSHA256=s.POSTMAP,sourceFiles=122))+b"\n","exact source prepare")
        archive_sha=b.sha_archive(owned,archive);c.need(archive_sha==b.XCODEGEN_SHA,"exact fetched generator")
        work.mkdir(mode=0o700)
        result=b.run(repo,root,work,archive,derived,origin=origin,deadline=deadline,
                     signature_seconds=c.SIGNATURE,audit_reserve=c.AUDIT,transfer_reserve=c.OUTER_RESERVE,trace=trace,stream=c.stream)
        result["archiveSHA256"]=archive_sha
        report.update(status="complete",result=result,finished=time.monotonic())
    except Exception as exc:
        report.update(status="blocked",blocker=type(exc).__name__,finished=time.monotonic())
    # Independent replay before any sender result is eligible for encryption.
    from receipt import parse
    try:parse(c.canon(report),run,commit,repo,report["status"])
    except Exception:
        report=dict(schema=c.SCHEMA,run=run,commit=commit,status="blocked",origin=origin,deadline=deadline,repo=str(repo),scratch=str(scratch),python=sys.executable,trace=[],blocker="EvidenceReplayRejected",finished=time.monotonic())
        parse(c.canon(report),run,commit,repo,"blocked")
    path=scratch/"report.json"
    with path.open("xb") as f:f.write(c.canon(report))
    return 0 if report["status"]=="complete" else 1
def seal(repo,scratch,transfer,age,run,commit,status,origin):
    """Future pinned age executable from exact verified release, private input/output."""
    repo=Path(repo).resolve();c.tracked(repo,commit);s,_=c.inputs(repo);owned=s.load(repo,list(s.PINS)[4])
    scratch=owned._work(scratch);transfer=owned._work(transfer)
    c.need(not any(transfer.iterdir()) and not transfer.is_relative_to(scratch) and not scratch.is_relative_to(transfer),"fresh isolated ciphertext transfer")
    report=scratch/"report.json";raw=owned.regular(report,c.REPORT_LIMIT)
    from receipt import parse
    parse(raw,run,commit,repo,status)
    now=time.monotonic();deadline=c.clock(origin)+c.TOTAL
    envelope=json.loads(raw);c.need(envelope["origin"]==origin and now<=deadline-c.TRANSFER-c.SEAL,"seal/transfer reserved time")
    age=Path(age);c.need(age.is_absolute() and age.resolve()==age,"exact externally pinned age binary path")
    binary=owned.regular(age,64<<20,execute=True)
    # Outer prerequisite verifies actual age v1.3.1 release/archive SHA and version.
    # Proposed 180s includes its one encrypt command; direct reap reservation 2s.
    out=transfer/c.AGE_MEMBER
    owned._run([str(age),"--encrypt","--recipient",c.RECIPIENT,"-o",str(out),str(report)],
               scratch,owned._env(scratch),timeout=c.SEAL-c.REAP,stage_deadline=deadline-c.TRANSFER,
               stdout_cap=c.STREAM,stderr_cap=c.STREAM)
    c.need(owned.regular(age,64<<20,execute=True)==binary and owned.regular(report,c.REPORT_LIMIT)==raw,"age/report changed")
    cipher=owned.regular(out,13<<20)
    c.need(cipher.startswith(b"age-encryption.org/v1\n-> X25519") and list(transfer.iterdir())==[out],"exact encrypted artifact only")
    return c.sha(cipher)
if __name__=="__main__":
    p=argparse.ArgumentParser();sp=p.add_subparsers(dest="mode",required=True)
    prep=sp.add_parser("prepare");prep.add_argument("--repo",type=Path,required=True);prep.add_argument("--out",type=Path,required=True)
    go=sp.add_parser("run");go.add_argument("--repo",type=Path,required=True);go.add_argument("--scratch",type=Path,required=True);go.add_argument("--run",required=True);go.add_argument("--commit",required=True);go.add_argument("--origin",type=float,required=True)
    enc=sp.add_parser("seal");enc.add_argument("--repo",type=Path,required=True);enc.add_argument("--scratch",type=Path,required=True);enc.add_argument("--transfer",type=Path,required=True);enc.add_argument("--age",type=Path,required=True);enc.add_argument("--run",required=True);enc.add_argument("--commit",required=True);enc.add_argument("--status",choices=("complete","blocked"),required=True);enc.add_argument("--origin",type=float,required=True)
    a=p.parse_args()
    if a.mode=="prepare":prepare(a.repo,a.out)
    elif a.mode=="run":raise SystemExit(run(a.repo,a.scratch,a.run,a.commit,a.origin))
    else:print(seal(a.repo,a.scratch,a.transfer,a.age,a.run,a.commit,a.status,a.origin))
