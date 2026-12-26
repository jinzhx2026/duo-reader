"""Generate exactly one second-batch compile-only workflow; never dispatch."""
import argparse, hashlib, json, re, subprocess as sp
from pathlib import Path
DIR="ci/second-batch-run-draft"
SOURCE="ci/second-batch-compile-draft"
NEW=".github/workflows/duo-second-batch-strict-compile.yml"
OLD=".github/workflows/duo-six-module-final-audit.yml"
MESSAGE="Compile second batch with nine host fixtures and strict generated audit [duo-second-batch-strict-compile]"
PARENT="816e5a55be785d58fbbc37e69ed9b46c3b039bc6"
FIRST="8f0a9d2a84136107085c82cf7860dd83a450d1bb"
FROZEN="78d4b4766d8e731a753e33da82a1f0bee5f955ae"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
BASELINES=("de2f9c57f752ec1bc0b961b2becc6a8107b866e5",BASE,"32783c9084f9c797e7d42e445ce0e027c87b1001",FROZEN,FIRST,PARENT)
TEMPLATE="34ab58c1807c42d259166f0034e92f0a0e39c0860f7439217a4de3451b7d63d8"
PINS={OLD:TEMPLATE,SOURCE+"/manifest.json":"0af7b533ebbb94b6f48da392a44164de55ec98ec208b9e15d6b30d59463ed4b8",SOURCE+"/check.py":"a5b6819f1540315176a2cd860a34e9b3180eac260dafc3875d75176f91ee48f8",DIR+"/compile.py":"f6a0ba57a1a1f7d7d2f30f04c298b8335c7ff2a3e8b7fa2877a4b99c5e25edeb","ci/modular-compile-final-audit-draft/compile.py":"0ca5962c08a5179b30d898399dd7e68ac59c4d9144470b3550f0cd8e373a687f","ci/modular-compile-final-audit-draft/audit.py":"17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927"}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def git(*args):return sp.check_output(["git","--no-replace-objects",*args],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(ref,path):
    r=git("ls-tree","-z",ref,"--",path)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(path.encode())+rb"\0",r) is not None,"unsafe input "+path)
    return git("show",ref+":"+path)
def replace(text,old,new,count=1):
    need(text.count(old)==count,"exact template drift "+old)
    return text.replace(old,new)
def block(text,start,end,body):
    need(text.count(start)==text.count(end)==1,"template block marker drift")
    a=text.index(start)+len(start);b=text.index(end,a)
    return text[:a]+body+text[b:]
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete history required")
    need(not git("ls-tree",parent,"--",NEW),"workflow already exists")
    need(not git("diff","--name-only",BASE,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"),"formal product drift")
    values={}
    for ref in BASELINES:
        git("merge-base","--is-ancestor",ref,parent);values[ref]=int(git("rev-list","--count",ref+".."+parent))
    need(max(values.values())+2<=256,"bounded depth 256 insufficient")
    for p,h in PINS.items():need(sha(blob(parent,p))==h,"reviewed input drift "+p)
    for p in (SOURCE+"/manifest.json",SOURCE+"/check.py"):need(sha(blob(PARENT,p))==PINS[p],"second source package drift")
    need(sha(blob(FIRST,OLD))==TEMPLATE,"strict first audit template drift")
    m=json.loads(blob(parent,SOURCE+"/manifest.json"))
    need(m["frozen"]==FROZEN and len(m["steps"])==15 and len(m["final"])==30,"second manifest scope")
    pins={**PINS,**m["fixtures"],**{s["path"]:s["sha256"] for s in m["steps"]}}
    for p,h in pins.items():
        need(sha(blob(parent,p))==h,"manifest input drift "+p)
        if p not in PINS:need(sha(blob(FROZEN,p))==h,"frozen input drift "+p)
    t=blob(parent,OLD).decode()
    t=replace(t,"name: Six independent modules final generated scope audit","name: Second batch nine host fixtures and strict compile audit")
    t=replace(t,OLD,NEW,3)
    t=replace(t,"cfbdd60f06e461beebd8d5cee39ec2f823fdc158",parent,3)
    t=replace(t,"Compile six frozen modules with strict generated plist audit [duo-six-module-final-audit]",MESSAGE)
    # Nine host compile/execution windows plus ZIP module compile and one app
    # compile; preserve phase bounds and give the shared free job enough time.
    t=replace(t,"timeout-minutes: 60","timeout-minutes: 150")
    t=replace(t,"- name: Verified account, one compile, exact generated scope","- name: Verified account, nine host fixtures, one compile, exact 30-path scope")
    ancestry="\n"+''.join(f"          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test \"$(git rev-list --count {r}..HEAD)\" = \"{n+1}\"\n" for r,n in values.items())
    t=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY",ancestry)
    t=block(t,"          cat > ../inputs <<'END'","          END\n          printf", "\n"+''.join(f"          {h}  {p}\n" for p,h in sorted(pins.items())))
    old="          python3 -I -B -m unittest discover -s ci/modular-compile-gate-draft -p test_gate.py -v 3>&-\n          python3 -I -B ci/modular-compile-gate-draft/gate.py check --ref \"$GITHUB_SHA\" 3>&-"
    t=replace(t,old,f'          python3 -I -B {DIR}/compile.py check --ref "$GITHUB_SHA" 3>&-')
    t=replace(t,"MODULE_SOURCE_REGRESSIONS OK","SECOND_BATCH_SOURCE_REGRESSIONS OK")
    t=replace(t,'ci/modular-compile-gate-draft/gate.py prepare --ref',DIR+'/compile.py prepare --ref')
    t=replace(t,"SIX_MODULE_SOURCE_ONLY OK","SECOND_BATCH_SOURCE_ONLY OK")
    t=replace(t,"ci/modular-compile-final-audit-draft/compile.py --ref",DIR+"/compile.py compile --ref")
    t=replace(t,"FOLLOWUP_FINAL_SCOPE_AND_APP_COMPILE_ONLY OK","SECOND_BATCH_FIXTURES_AND_STRICT_COMPILE_ONLY OK",2)
    t=replace(t,"six-module-final-audit-diagnostics-","second-batch-strict-compile-diagnostics-")
    t=replace(t,"|^PRIOR_FROZEN_FIXTURES_RUN 51965052189 E06 D05 D06 B08 C-audio D10-helper D10-plan shared-reader$|^PRIOR_COLLECTION_FIXTURE_RUN 51966622768 shared-collection-compile shared-collection-fixture catalog-local-url-shape$|^PRIOR_APP_COMPILE_RUN 51969047516 APP-COMPILE-OK final-source-scope-failed$","|^PRIOR_STRICT_FIRST_BATCH_RUN 51969990602 VERIFIED$")
    return t,pins
def build(parent,out):
    text,pins=render(parent)
    out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x") as f:f.write(text)
    print("SECOND BATCH",parent,len(pins),sha(text.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",required=True,type=Path);a=p.parse_args();build(a.parent,a.out)
