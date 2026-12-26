"""One distinct D07 identity follow-up workflow from exact failed template."""
import argparse, hashlib, re, subprocess as sp
from pathlib import Path
DIR="ci/d07-url-followup"
OLD=".github/workflows/duo-second-batch-strict-compile.yml"
NEW=".github/workflows/duo-second-batch-d07-identity-followup.yml"
MESSAGE="Compile second batch with canonical D07 intake identity checks [duo-second-batch-d07-identity-followup]"
FAIL="60e7d711eecbdf24f0679ab403d7603a3994dfe0"
SOURCE="e3f0872bf09d988410641219b8a4d01973b7eb23"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
TEMPLATE="1a73942cf6d5e22998d1a65e045240ed5586892de0954d354668ec30d8001ff2"
PINS={OLD:TEMPLATE,DIR+"/followup.py":"c8e05b23135f2826cfab16f16ffbe48bded1705a911d4a246993b1a4d06dbff5",DIR+"/admission-key.patch":"677b267d9a279bf3b6cc7f8bc09e8fbdbab922566fc179e8bdaab6c4a47340ee",DIR+"/DownloadIdentityChecks.swift":"a95d65a7c430380fb0354930c3da84c649a884501747bddf498899bebce79642"}
BASELINES=("de2f9c57f752ec1bc0b961b2becc6a8107b866e5",BASE,"32783c9084f9c797e7d42e445ce0e027c87b1001","78d4b4766d8e731a753e33da82a1f0bee5f955ae","8f0a9d2a84136107085c82cf7860dd83a450d1bb","816e5a55be785d58fbbc37e69ed9b46c3b039bc6",FAIL,SOURCE)
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def git(*args):return sp.check_output(["git","--no-replace-objects",*args],timeout=60)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(ref,path):
    r=git("ls-tree","-z",ref,"--",path)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(path.encode())+rb"\0",r) is not None,"unsafe input "+path)
    return git("show",ref+":"+path)
def replace(t,old,new,count=1):
    need(t.count(old)==count,"template drift "+old)
    return t.replace(old,new)
def block(t,start,end,body):
    need(t.count(start)==t.count(end)==1,"template block drift")
    a=t.index(start)+len(start);b=t.index(end,a)
    return t[:a]+body+t[b:]
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete history")
    need(not git("ls-tree",parent,"--",NEW),"followup workflow already exists")
    need(not git("diff","--name-only",BASE,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"),"formal product drift")
    values={}
    for r in BASELINES:git("merge-base","--is-ancestor",r,parent);values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=256,"bounded depth insufficient")
    t=blob(FAIL,OLD).decode()
    need(sha(t.encode())==TEMPLATE and sha(blob(parent,OLD))==TEMPLATE,"failed template changed")
    pinblock=t.split("          cat > ../inputs <<'END'\n",1)[1].split("          END\n          printf",1)[0]
    pins={}
    for line in pinblock.splitlines():
        match=re.fullmatch(r"          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)",line)
        need(match is not None,"old input line")
        h,p=match.groups();need(p not in pins,"duplicate old input");pins[p]=h
    need(len(pins)==70,"original pinned input count")
    for p,h in pins.items():need(sha(blob(FAIL,p))==h and sha(blob(parent,p))==h,"old frozen input drift "+p)
    for p,h in PINS.items():need(sha(blob(parent,p))==h,"followup input drift "+p)
    pins.update(PINS)
    t=replace(t,"name: Second batch nine host fixtures and strict compile audit","name: Second batch D07 identity follow-up and strict compile")
    t=replace(t,OLD,NEW,3)
    t=replace(t,"abd012124106a617e1e33e0ff1db3f299198e7b1",parent,3)
    t=replace(t,"Compile second batch with nine host fixtures and strict generated audit [duo-second-batch-strict-compile]",MESSAGE)
    t=replace(t,"Verified account, nine host fixtures, one compile, exact 30-path scope","Verified account, corrected D07 identity, eight unchanged fixtures, exact 30-path compile")
    ancestry="\n"+''.join(f"          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test \"$(git rev-list --count {r}..HEAD)\" = \"{n+1}\"\n" for r,n in values.items())
    t=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY",ancestry)
    t=block(t,"          cat > ../inputs <<'END'","          END\n          printf","\n"+''.join(f"          {h}  {p}\n" for p,h in sorted(pins.items())))
    t=replace(t,"ci/second-batch-run-draft/compile.py check --ref",DIR+"/followup.py check --ref")
    t=replace(t,"ci/second-batch-run-draft/compile.py prepare --ref",DIR+"/followup.py prepare --ref")
    t=replace(t,"ci/second-batch-run-draft/compile.py compile --ref",DIR+"/followup.py compile --ref")
    t=replace(t,"SECOND_BATCH_SOURCE_REGRESSIONS OK","D07_IDENTITY_SOURCE_REGRESSIONS OK")
    t=replace(t,"SECOND_BATCH_SOURCE_ONLY OK","D07_IDENTITY_SOURCE_ONLY OK")
    t=replace(t,"SECOND_BATCH_FIXTURES_AND_STRICT_COMPILE_ONLY OK","SECOND_BATCH_D07_IDENTITY_AND_STRICT_COMPILE_ONLY OK",2)
    t=replace(t,"second-batch-strict-compile-diagnostics-","second-batch-d07-identity-diagnostics-")
    t=replace(t,"|^PRIOR_STRICT_FIRST_BATCH_RUN 51969990602 VERIFIED$","|^PRIOR_STRICT_FIRST_BATCH_RUN 51969990602 VERIFIED$|^PRIOR_D07_PERMIT_RUN 51972860854 FIXTURE_EQUALITY_FAILED$|^D07_STAGE_IDENTITY_(RAW_EQUAL|REPRESENTATION_MISMATCH)$")
    return t,pins
def build(parent,out):
    t,pins=render(parent)
    out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(t)
    print("D07 IDENTITY FOLLOWUP",parent,len(pins),sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();build(a.parent,a.out)
