"""One distinct final D07/E06 repaired aggregate from exact prior failed workflow."""
import argparse, hashlib, re, subprocess as sp
from pathlib import Path
DIR="ci/d07-directory-entry-followup"
E06="ci/chapter-suggestions-utf16-boundaries-draft"
OLD=".github/workflows/duo-second-batch-d07-capability-aggregate.yml"
NEW=".github/workflows/duo-second-batch-final-d07-e06-aggregate.yml"
MESSAGE="Compile final second batch with D07 directory-entry and E06 boundary repairs [duo-second-batch-final-d07-e06-aggregate]"
FAIL="b3ad938dc1978f110277209fa1833790e3e6681b"
SOURCE="20b13bfc9fd467d5b5da94e0254f3fe4d9459ed0"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
TEMPLATE="0df03fdfd01ecf7c1e58036d52a1ec79f5da16c58bb7da4520419ab666f571ba"
PINS={OLD:TEMPLATE,DIR+"/run.py":"a469bc7507ab4dc1b822cc4221fb40d6bee85beeb170b888495e7ea47c1a734e",DIR+"/directory-entry.patch":"40b7fe26506d06f77197411880974faae5857fe909dc8a308bc8d92820fb748d",DIR+"/DownloadDirectoryEntryChecks.swift":"42a5f96631013c12ec61b1748e29bfeb306b8e68ae469a2c111bd1d3ae102d01",E06+"/ChapterSuggestionPresentation.swift":"555f32e4ee340c90933e6146c8f86c7acd7f596667a041bdd1a33f4b8e860db8",E06+"/BoundaryTests.swift":"b2c705d079510152d0f66edc6f30d94c07b66dc1db6af0644b65109adc8d50b7"}
BASELINES=("de2f9c57f752ec1bc0b961b2becc6a8107b866e5",BASE,"32783c9084f9c797e7d42e445ce0e027c87b1001","78d4b4766d8e731a753e33da82a1f0bee5f955ae","8f0a9d2a84136107085c82cf7860dd83a450d1bb","816e5a55be785d58fbbc37e69ed9b46c3b039bc6","60e7d711eecbdf24f0679ab403d7603a3994dfe0","3c618a33adcf21be2199cba5859e5215dbb98fe1",FAIL,SOURCE)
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
    need(len(pins)==78,"original pinned input count")
    for p,h in pins.items():need(sha(blob(FAIL,p))==h and sha(blob(parent,p))==h,"old frozen input drift "+p)
    for p,h in PINS.items():need(sha(blob(parent,p))==h,"followup input drift "+p)
    pins.update(PINS)
    t=replace(t,"name: Second batch D07 capability and independent aggregate","name: Final second batch D07 directory-entry and E06 boundary aggregate")
    t=replace(t,OLD,NEW,3)
    t=replace(t,"570d0cc8f54716a32db6ddba23ae6da6187bde7f",parent,3)
    t=replace(t,"Compile second batch with D07 real filesystem capability and aggregate independent outcomes [duo-second-batch-d07-capability-aggregate]",MESSAGE)
    t=replace(t,"Verified account, nine independent outcomes and exact 30-path strict compile","Verified account, ten independent outcomes and exact 30-path strict compile")
    ancestry="\n"+''.join(f"          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test \"$(git rev-list --count {r}..HEAD)\" = \"{n+1}\"\n" for r,n in values.items())
    t=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY",ancestry)
    t=block(t,"          cat > ../inputs <<'END'","          END\n          printf","\n"+''.join(f"          {h}  {p}\n" for p,h in sorted(pins.items())))
    t=replace(t,"ci/d07-capability-followup/run.py check --ref",DIR+"/run.py check --ref")
    t=replace(t,"ci/d07-capability-followup/run.py prepare --ref",DIR+"/run.py prepare --ref")
    t=replace(t,"ci/d07-capability-followup/run.py compile --ref",DIR+"/run.py compile --ref")
    t=replace(t,"D07_CAPABILITY_SOURCE_REGRESSIONS OK","D07_E06_FINAL_SOURCE_REGRESSIONS OK")
    t=replace(t,"D07_CAPABILITY_SOURCE_ONLY OK","D07_E06_FINAL_SOURCE_ONLY OK")
    t=replace(t,"SECOND_BATCH_CAPABILITY_ALL_FIXTURES_AND_STRICT_COMPILE_OK","SECOND_BATCH_FINAL_D07_E06_ALL_FIXTURES_AND_STRICT_COMPILE_OK",2)
    t=replace(t,"second-batch-d07-capability-diagnostics-","second-batch-final-d07-e06-diagnostics-")
    t=replace(t,"|^PRIOR_D07_CAPABILITY_RUN 51974256275 CANONICAL_STRING_FIXTURE_FAILED$","|^PRIOR_AGGREGATE_RUN 51975693900 SEVEN_FIXTURES_AND_STRICT_APP_PASS_D07_E06_FAIL$")
    t=replace(t,"E06-presentation) (PASS|FAIL|BLOCKED)","E06-presentation|E06-boundary) (PASS|FAIL|BLOCKED)")
    return t,pins
def build(parent,out):
    t,pins=render(parent)
    out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(t)
    print("FINAL D07 E06 AGGREGATE",parent,len(pins),sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();build(a.parent,a.out)
