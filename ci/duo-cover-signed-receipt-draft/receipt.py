"""Independent exact signed generic build receipt replay. No raw public output."""
import argparse
import base64
import json
from pathlib import Path
import plistlib
import re
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import contract as c
OLD="ci/combined39-b-early-receiver-draft/verify.py"
OLD_SHA="d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b"
def path(raw):
    c.need(type(raw) is str and 0<len(raw)<=4096 and "\n" not in raw and "\r" not in raw and "\0" not in raw,"bounded actual path")
    p=Path(raw);c.need(p.is_absolute() and str(p)==raw and ".." not in p.parts and p!=Path("/"),"exact actual absolute path");return p
def text(row,k="stdout"):
    raw=c.replay_stream(row[k]);c.need(raw is not None,"exact short command output unavailable");return raw
def ledger(v,s,b,repo):
    actual_repo=path(v["repo"]);scratch=path(v["scratch"]);python=path(v["python"])
    c.need(not scratch.is_relative_to(actual_repo) and not actual_repo.is_relative_to(scratch),"disjoint source and scratch")
    c.need(re.fullmatch(r"python(?:3(?:\.\d+)?)?",python.name) is not None,"actual interpreter identity")
    origin,deadline,finish=map(c.clock,(v["origin"],v["deadline"],v["finished"]))
    c.need(deadline==origin+c.TOTAL and origin<=finish<=deadline-c.OUTER_RESERVE,"exact proposed absolute stage envelope")
    trace=v["trace"];plan=c.full_plan(s,b,repo,scratch,str(python),actual_repo)
    c.need(type(trace) is list and len(trace)<=len(plan),"bounded exact command prefix")
    last=origin;by={}
    for i,row in enumerate(trace):
        label,cap,args,cwd=plan[i]
        core={"label","start","end","cap","cutoff","argv","cwd","status"}
        c.need(type(row) is dict and core<=set(row) and (row["label"],row["cap"],row["argv"],row["cwd"])==(label,cap,args,str(cwd)),"exact command identity")
        a,z,cut=map(c.clock,(row["start"],row["end"],row["cutoff"]))
        expected=deadline-sum(r[1]+c.REAP for r in plan[i+1:])-c.AUDIT-c.OUTER_RESERVE
        c.need(cut==expected and last<=a<=z<=finish and a+cap+c.REAP<=cut and z<=cut and z-a<=cap+c.REAP,"exact command/reap/remaining reserve chronology")
        last=z;by[label]=row
        if row["status"]=="ok":
            c.need(set(row)==core|{"stdout","stderr"},"exact successful command evidence")
            c.replay_stream(row["stdout"]);c.replay_stream(row["stderr"])
        else:
            c.need(row["status"]=="error" and i==len(trace)-1 and set(row)==core|{"error"} and re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,119}",row["error"]),"terminal command failure only")
    if v["status"]=="complete":c.need(len(trace)==len(plan) and all(r["status"]=="ok" for r in trace),"actual complete command inventory")
    return actual_repo,scratch,by
def result(v,s,b,repo,scratch,by):
    r=v["result"];keys={"scope","sourceMapSHA256","generatedBefore","generatedAfter","filelists","artifacts","signatures","metalSHA256","generatorSHA256","archiveSHA256","commands","deviceCreated","appInstalled","nativeTest","visual"}
    c.need(type(r) is dict and set(r)==keys and r["scope"]=="precreate-signed-generic-build-only" and r["sourceMapSHA256"]==s.POSTMAP and r["commands"]==v["trace"] and all(r[k] is False for k in ("deviceCreated","appInstalled","nativeTest")) and r["visual"]=="not-evaluated" and c.digest(r["metalSHA256"]) and c.digest(r["generatorSHA256"]) and r["archiveSHA256"]==b.XCODEGEN_SHA,"exact signed build-only evidence scope")
    c.need(text(by["prepare-source"])==c.canon(dict(sourceMapSHA256=s.POSTMAP,sourceFiles=122))+b"\n","actual exact source preparation")
    c.need(text(by["xcode"]).strip()==b"Xcode 27.3\nBuild version 27C47" and text(by["sdk-version"]).strip()==b"27.3","actual exact Xcode/SDK")
    sdk=text(by["sdk-path"]).decode().strip()
    c.need(sdk in tuple("/Applications/"+app+"/Contents/Developer/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk" for app in ("Xcode_27.3.app","Xcode_27.3_Release_Candidate.app")),"actual exact SDK path")
    swift=text(by["swift-version"]).decode().strip()
    c.need(swift.startswith("Apple Swift version ") and any(re.fullmatch(r"Target: arm64-apple-macosx[0-9.]+",x) for x in swift.splitlines()),"actual Apple Swift")
    metal=(text(by["metal-probe"])+b"\n"+text(by["metal-probe"],"stderr")).decode().splitlines()
    c.need(any(re.fullmatch(r"Apple (?:metal|LLVM) version [0-9][^\r\n]*",l.strip(),re.I) for l in metal) and not any("missing Metal Toolchain" in l for l in metal),"actual ready Metal")
    c.need(re.fullmatch(rb"(?:Version: )?2\.46\.0",text(by["version"]).strip()),"actual exact generator version")
    seam,prior,g,fl,_=s.modules(repo);_,m=s.source(repo);root,work,archive,derived=c.paths(scratch)
    generated=r["generatedBefore"];c.need(generated==r["generatedAfter"] and set(generated)=={"sourceMapSHA256","plists","pbx"} and generated["sourceMapSHA256"]==s.POSTMAP and set(generated["plists"])==set(g.EXPECTED),"actual precreate generated scope")
    audit=g.load_audit(repo);g.refs(g.decode_blob(generated["pbx"],g.MAX_PBX))
    for n,raw in generated["plists"].items():g.plist_bytes(n,g.decode_blob(raw,32768),audit)
    files=r["filelists"];targets=prior.targets(m);c.need(set(files)==set(targets),"exact three compiler target lists")
    for target,wanted in targets.items():
        q=files[target];c.need(type(q) is dict and set(q)=={"path","raw","count","matchingSHA256"},"exact raw compiler record")
        p=Path(q["path"]);c.need(not p.is_absolute() and ".." not in p.parts and p.suffix==".SwiftFileList" and p.parts[-4:-1]==(target+".build","Objects-normal","arm64"),"exact actual compiler list path")
        raw=g.decode_blob(q["raw"],fl.LIMIT);c.need(type(q["count"]) is int and q["count"]==s.list_records(prior,fl,raw,root,derived,target,wanted),"actual full compiler list")
        hs=q["matchingSHA256"];c.need(type(hs) is list and 1<=len(hs)<=64 and hs==sorted(set(hs)) and all(c.digest(x) for x in hs) and c.sha(raw) in hs,"matching compiler hashes")
    art=r["artifacts"];prior.validate_artifacts(art,derived);plan=plistlib.loads(prior.unpayload(art["plan"]),dict_type=s.UniqueDict)
    if "TestConfigurations" in plan:c.need(len(plan["TestConfigurations"])==1 and plan["TestConfigurations"][0].get("IsEnabled",True) is True,"sole enabled test plan")
    c.need(type(r["signatures"]) is dict and set(r["signatures"])==set(prior.BUNDLES),"exact four actual signatures")
    for kind,(_,bid,_) in prior.BUNDLES.items():
        q=art["binaries"][kind];plistlib.loads(prior.unpayload(q["info"]),dict_type=s.UniqueDict)
        c.need(text(by["arch-"+kind]).strip()==b"arm64","actual arm64")
        display=text(by["display-"+kind],"stderr");ent=text(by["entitlements-"+kind])
        c.need(text(by["display-"+kind])==b"" and r["signatures"][kind]==s.signature(kind,bid,display,ent),"actual direct signature/entitlement evidence")
    return dict(classification="complete-p0-signed-generic-build-only",complete=True,actualSignedCompile=True,deviceCreated=False,appInstalled=False,nativeTest=False,visual="not-evaluated",sourceMapSHA256=s.POSTMAP,binarySHA256={k:q["binarySHA256"] for k,q in art["binaries"].items()})
def parse(raw,run,commit,repo,status):
    c.need(type(raw) is bytes and 0<len(raw)<=c.REPORT_LIMIT and re.fullmatch("[1-9][0-9]{0,19}",run) and re.fullmatch("[a-f0-9]{40}",commit) and status in ("complete","blocked"),"exact receipt identity/bound")
    repo=Path(repo).resolve();c.need(c.git(repo,"rev-parse","HEAD").decode().strip()==commit,"exact activation checkout")
    v=json.loads(raw,object_pairs_hook=c.pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
    core={"schema","run","commit","status","origin","deadline","repo","scratch","python","trace","finished"}
    c.need(type(v) is dict and c.canon(v)==raw and (v["schema"],v["run"],v["commit"],v["status"])==(c.SCHEMA,run,commit,status),"exact canonical signed-build envelope")
    s,b=c.inputs(repo)
    if status=="blocked":
        c.need(set(v)==core|{"blocker"} and re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,119}",v["blocker"]),"blocked no result")
        _,_,by=ledger(v,s,b,repo)
        if by and list(by.values())[-1]["status"]=="error":c.need(v["blocker"]==list(by.values())[-1]["error"],"terminal blocker identity")
        return dict(classification="blocked-no-complete-signed-build",complete=False,actualSignedCompile=False,deviceCreated=False,appInstalled=False,nativeTest=False,lastCommand=list(by)[-1] if by else None,blocker=v["blocker"])
    c.need(set(v)==core|{"result"},"exact complete envelope")
    _,scratch,by=ledger(v,s,b,repo)
    return result(v,s,b,repo,scratch,by)
def verify(zip_path,zip_sha,cipher_sha,run,commit,repo,identity,age,status):
    repo=Path(repo).resolve();c.tracked(repo,commit)
    raw=(repo/OLD).read_bytes();c.need(c.sha(raw)==OLD_SHA and raw==c.git(repo,"show",commit+":"+OLD),"exact authorized cipher validator")
    m=c.module(raw,repo/OLD,"cover_signed_cipher_receiver")
    with tempfile.TemporaryFile(buffering=0) as cipher,tempfile.TemporaryFile(buffering=0) as plain:
        m.zip_cipher(zip_path,zip_sha,cipher_sha,cipher)
        cipher.seek(0,2);c.need(0<cipher.tell()<=13<<20,"cipher bound");cipher.seek(0)
        p=sp.run([str(age),"--decrypt","-i",str(identity)],stdin=cipher,stdout=plain,stderr=sp.DEVNULL,timeout=180)
        c.need(p.returncode==0 and 0<plain.tell()<=c.REPORT_LIMIT,"age authentication or bound")
        plain.seek(0);return parse(plain.read(c.REPORT_LIMIT+1),run,commit,repo,status)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("zip",type=Path)
    for n in ("zip-sha","cipher-sha","run","commit"):p.add_argument("--"+n,required=True)
    for n in ("repo","identity","age"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--status",choices=("complete","blocked"),required=True);a=p.parse_args()
    try:r=verify(a.zip,a.zip_sha,a.cipher_sha,a.run,a.commit,a.repo,a.identity,a.age,a.status)
    except Exception:print("P0 SIGNED BUILD RECEIPT REJECTED");raise SystemExit(1)
    print(c.canon(r).decode())
