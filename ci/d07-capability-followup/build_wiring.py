"""One distinct D07 filesystem capability aggregate workflow from exact failed template."""
import argparse, hashlib, re, subprocess as sp
from pathlib import Path
DIR="ci/d07-capability-followup"
OLD=".github/workflows/duo-second-batch-d07-identity-followup.yml"
NEW=".github/workflows/duo-second-batch-d07-capability-aggregate.yml"
MESSAGE="Compile second batch with D07 real filesystem capability and aggregate independent outcomes [duo-second-batch-d07-capability-aggregate]"
FAIL="3c618a33adcf21be2199cba5859e5215dbb98fe1"
SOURCE="c74c2854dcfa178ec747aff22891efd97efe8e44"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
TEMPLATE="1c5a4736a200c3251341f2431019aaa46980048b18d1b6ad98814976ffe561ca"
PINS={OLD:TEMPLATE,DIR+"/run.py":"5fd2e43034dc6136f4beb0f9a4367798b644189c51d877ba69ac0d49852fbdea",DIR+"/filesystem-key.patch":"1a298e27cd3a7905c8841a2665ad26775e71a5cbc40b950fee3b06372c1b4599",DIR+"/DownloadCapabilityChecks.swift":"2c8494f0c65303c92630f74fab1156bbd9cc0cb1512033464b2a4f01b9581fa4"}
BASELINES=("de2f9c57f752ec1bc0b961b2becc6a8107b866e5",BASE,"32783c9084f9c797e7d42e445ce0e027c87b1001","78d4b4766d8e731a753e33da82a1f0bee5f955ae","8f0a9d2a84136107085c82cf7860dd83a450d1bb","816e5a55be785d58fbbc37e69ed9b46c3b039bc6","60e7d711eecbdf24f0679ab403d7603a3994dfe0",FAIL,SOURCE)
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
    need(len(pins)==74,"original pinned input count")
    for p,h in pins.items():need(sha(blob(FAIL,p))==h and sha(blob(parent,p))==h,"old frozen input drift "+p)
    for p,h in PINS.items():need(sha(blob(parent,p))==h,"followup input drift "+p)
    pins.update(PINS)
    t=replace(t,"name: Second batch D07 identity follow-up and strict compile","name: Second batch D07 capability and independent aggregate")
    t=replace(t,OLD,NEW,3)
    t=replace(t,"553359181e2b52d5a3002170e7457158d246a7a9",parent,3)
    t=replace(t,"Compile second batch with canonical D07 intake identity checks [duo-second-batch-d07-identity-followup]",MESSAGE)
    t=replace(t,"Verified account, corrected D07 identity, eight unchanged fixtures, exact 30-path compile","Verified account, nine independent outcomes and exact 30-path strict compile")
    ancestry="\n"+''.join(f"          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test \"$(git rev-list --count {r}..HEAD)\" = \"{n+1}\"\n" for r,n in values.items())
    t=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY",ancestry)
    t=block(t,"          cat > ../inputs <<'END'","          END\n          printf","\n"+''.join(f"          {h}  {p}\n" for p,h in sorted(pins.items())))
    t=replace(t,"ci/d07-url-followup/followup.py check --ref",DIR+"/run.py check --ref")
    t=replace(t,"ci/d07-url-followup/followup.py prepare --ref",DIR+"/run.py prepare --ref")
    t=replace(t,"ci/d07-url-followup/followup.py compile --ref",DIR+"/run.py compile --ref")
    t=replace(t,"D07_IDENTITY_SOURCE_REGRESSIONS OK","D07_CAPABILITY_SOURCE_REGRESSIONS OK")
    t=replace(t,"D07_IDENTITY_SOURCE_ONLY OK","D07_CAPABILITY_SOURCE_ONLY OK")
    t=replace(t,"SECOND_BATCH_D07_IDENTITY_AND_STRICT_COMPILE_ONLY OK","SECOND_BATCH_CAPABILITY_ALL_FIXTURES_AND_STRICT_COMPILE_OK",2)
    t=replace(t,"second-batch-d07-identity-diagnostics-","second-batch-d07-capability-diagnostics-")
    t=replace(t,"|^PRIOR_D07_PERMIT_RUN 51972860854 FIXTURE_EQUALITY_FAILED$|^D07_STAGE_IDENTITY_(RAW_EQUAL|REPRESENTATION_MISMATCH)$","|^PRIOR_D07_CAPABILITY_RUN 51974256275 CANONICAL_STRING_FIXTURE_FAILED$|^D07_STAGE_IDENTITY_(RAW_EQUAL|REPRESENTATION_MISMATCH)$|^D07_FS_CANONICAL_(DISTINCT_REPRESENTABLE|DISTINCT_URL_UNREPRESENTABLE|ALIAS_COALESCED)$|^HOST_FIXTURE (D07-permit|A03-region|A03-RTL|F03-lifecycle|F03-terms|E07-consent|EPUB-provenance|EPUB-address|E06-presentation) (PASS|FAIL|BLOCKED)$|^STRICT_APP (PASS|FAIL)$")
    return t,pins
def build(parent,out):
    t,pins=render(parent)
    out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(t)
    print("D07 CAPABILITY AGGREGATE",parent,len(pins),sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();build(a.parent,a.out)
