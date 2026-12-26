"""Distinct dormant combined35 strict compile; never activates."""
import argparse,hashlib,json,re,subprocess as sp
from pathlib import Path
DIR="ci/combined35-compile-draft"
THIRD="ci/third-batch-compile-draft"
OLD=".github/workflows/duo-second-batch-final-d07-e06-rebind.yml"
NEW=".github/workflows/duo-combined35-e02-a06-a07-d04-a03-compile.yml"
MESSAGE="Compile combined 35 paths with corrected A03 RTL and five new host fixtures [duo-combined35-e02-a06-a07-d04-a03-compile]"
ACTUAL="f3452710e0748055f2738935a79a9ad3752800af"
THIRD_FREEZE="2282afc772a103686954acb87d4cbf9ed4d37fc6"
THIRD_FROZEN="74b118b7c987d0a556d9ece244ca516c454a480b"
FROZEN="6de13c6a7ae7135fe54632882576ddf5e7022f81"
LATEST="309772d881636411de67cb51c08b1f59875b6793"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
TEMPLATE="0ae675c10b90ad1242666ecc7055005759371a049a9ee62d3a006aed15bcb2e9"
OLD_PARENT="0a21652dddb8946a859c07ae56058e17a595e86d"
PINS={OLD:TEMPLATE,THIRD+"/manifest.json":"7059eae7e50dea7c28e97b8bd66964944c107fbfe5081a66b857db7e0eb2597e",THIRD+"/check.py":"279d59ae4d8b67073260c14f3d565fd5728864d2afb7c4c79162955cb098931a",THIRD+"/run.py":"37d5a358766e57da278c4d5c7c034aba7bcc94c11598c49aab6ead1f13f4e3bf",DIR+"/manifest.json":"5cb0ba4cec2546ba3c44471f2588cb10f8329af4e5c445fe1ef2e8c49f9af261",DIR+"/check.py":"86581f0944f1df87f21260de91ebacf4caf3f8567a80ab040765daa52592c73a",DIR+"/run.py":"19d5b0f81ff80fc7697ad143f4b2cc325fa1cf7e9c4a3b6580e9ab0db8f18fe8"}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(ref,path):
    r=git("ls-tree","-z",ref,"--",path)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(path.encode())+rb"\0",r) is not None,"unsafe input "+path)
    return git("show",ref+":"+path)
def replace(t,old,new,count=1):
    need(t.count(old)==count,"exact template drift "+old)
    return t.replace(old,new)
def block(t,start,end,body):
    need(t.count(start)==t.count(end)==1,"exact template block")
    a=t.index(start)+len(start);b=t.index(end,a)
    return t[:a]+body+t[b:]
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history required")
    need(not git("ls-tree",parent,"--",NEW),"combined workflow already exists")
    need(not git("diff","--name-only",BASE,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"),"formal product drift")
    t=blob(ACTUAL,OLD).decode();need(sha(t.encode())==TEMPLATE and sha(blob(parent,OLD))==TEMPLATE,"actual successful template drift")
    for p,h in PINS.items():need(sha(blob(parent,p))==h and sha(blob(LATEST,p))==h,"combined input drift "+p)
    m=json.loads(blob(parent,DIR+"/manifest.json"));third=json.loads(blob(parent,THIRD+"/manifest.json"))
    need(m["frozen"]==FROZEN and m["previous_third"]["source"]==THIRD_FREEZE and m["previous_third"]["historical_second_activation"]==ACTUAL and len(m["final"])==35 and [x["id"] for x in m["steps"]]==["A07","D04","A03-phone","A03-imported"],"combined source manifest scope")
    need(third["frozen"]==THIRD_FROZEN and third["actual_second"]["activation"]==ACTUAL and len(third["final"])==34 and m["previous_third"]["final"]==third["final"],"reviewed third source scope")
    oldpins={}
    pinblock=t.split("          cat > ../inputs <<'END'\n",1)[1].split("          END\n          printf",1)[0]
    for line in pinblock.splitlines():
        match=re.fullmatch(r"          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)",line);need(match is not None,"old pin syntax")
        h,p=match.groups();need(p not in oldpins,"duplicate old pin");oldpins[p]=h
    need(len(oldpins)==84 and oldpins==third["actual_second"]["pins"],"historical 84 pin equality")
    for p,h in oldpins.items():need(sha(blob(ACTUAL,p))==h and sha(blob(parent,p))==h,"historical input drift "+p)
    third_add={**third["new_fixtures"],**{s["path"]:s["sha256"] for s in third["steps"]}}
    combined_add={**m["new_fixtures"],**{s["path"]:s["sha256"] for s in m["steps"]}}
    for anchor,additions in ((THIRD_FROZEN,third_add),(FROZEN,combined_add)):
        for p,h in additions.items():need(sha(blob(anchor,p))==h and sha(blob(parent,p))==h,"frozen ordered input drift "+p)
    pins={**oldpins,**PINS,**third_add,**combined_add}
    need(len(pins)==114,"exact combined input scope")
    ancestry=t.split("          # BEGIN PINNED BASELINE ANCESTRY\n",1)[1].split("          # END PINNED BASELINE ANCESTRY",1)[0]
    refs=re.findall(r"^          git cat-file -e ([0-9a-f]{40})\^\{commit\}$",ancestry,re.M)
    need(len(refs)==12 and len(set(refs))==12 and BASE in refs,"exact old ancestry")
    values={}
    for ref in [*refs,ACTUAL,THIRD_FROZEN,THIRD_FREEZE,FROZEN,LATEST]:
        git("merge-base","--is-ancestor",ref,parent);values[ref]=int(git("rev-list","--count",ref+".."+parent))
    need(max(values.values())+2<=256,"bounded depth256 insufficient")
    t=replace(t,"name: Final second batch exact allocation rebind","name: Combined 35 paths corrected A03 RTL and strict compile")
    t=replace(t,OLD,NEW,3)
    t=replace(t,OLD_PARENT,parent,3)
    t=replace(t,"Rebind final second batch in new allocation window [duo-second-batch-final-d07-e06-rebind]",MESSAGE)
    t=replace(t,"Verified account, ten independent outcomes and exact 30-path strict compile","Verified account, five new host outcomes and exact 35-path strict compile")
    ancestry="\n"+''.join(f"          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test \"$(git rev-list --count {r}..HEAD)\" = \"{n+1}\"\n" for r,n in values.items())
    t=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY",ancestry)
    t=block(t,"          cat > ../inputs <<'END'","          END\n          printf","\n"+''.join(f"          {h}  {p}\n" for p,h in sorted(pins.items())))
    before='''          python3 -I -B ci/d07-directory-entry-followup/run.py check --ref "$GITHUB_SHA" 3>&-
          printf 'D07_E06_FINAL_SOURCE_REGRESSIONS OK\\n' >&3'''
    after='''          python3 -I -B ci/combined35-compile-draft/run.py check --ref "$GITHUB_SHA" > ../combined-source-check.log 2>&1 3>&-
          test "$(grep -xc 'THIRD_F04_SOURCE_ONLY PASS' ../combined-source-check.log)" = 1
          test "$(grep -xc 'COMBINED35_D04_EXACT_EXTRACT_ONLY PASS' ../combined-source-check.log)" = 1
          test "$(grep -xc 'COMBINED35_SOURCE_REGRESSIONS OK' ../combined-source-check.log)" = 1
          printf 'THIRD_F04_SOURCE_ONLY PASS\\nCOMBINED35_D04_EXACT_EXTRACT_ONLY PASS\\nCOMBINED35_SOURCE_REGRESSIONS OK\\n' >&3'''
    t=replace(t,before,after)
    t=replace(t,"ci/d07-directory-entry-followup/run.py prepare --ref",DIR+"/run.py prepare --ref")
    t=replace(t,"D07_E06_FINAL_SOURCE_ONLY OK","COMBINED35_SOURCE_ONLY_OK")
    t=replace(t,"ci/d07-directory-entry-followup/run.py compile --ref",DIR+"/run.py compile --ref")
    t=replace(t,"SECOND_BATCH_FINAL_D07_E06_ALL_FIXTURES_AND_STRICT_COMPILE_OK","COMBINED35_NEW_FIXTURES_AND_STRICT_COMPILE_ONLY OK",2)
    t=replace(t,"second-batch-final-d07-e06-rebind-diagnostics-","combined35-compile-diagnostics-")
    oldpattern="^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_STRICT_FIRST_BATCH_RUN 51969990602 VERIFIED$|^PRIOR_AGGREGATE_RUN 51975693900 SEVEN_FIXTURES_AND_STRICT_APP_PASS_D07_E06_FAIL$|^D07_STAGE_IDENTITY_(RAW_EQUAL|REPRESENTATION_MISMATCH)$|^D07_FS_CANONICAL_(DISTINCT_REPRESENTABLE|DISTINCT_URL_UNREPRESENTABLE|ALIAS_COALESCED)$|^HOST_FIXTURE (D07-permit|A03-region|A03-RTL|F03-lifecycle|F03-terms|E07-consent|EPUB-provenance|EPUB-address|E06-presentation|E06-boundary) (PASS|FAIL|BLOCKED)$|^STRICT_APP (PASS|FAIL)$"
    newpattern="^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^COMBINED_HOST_FIXTURE (E02-annotation|A06-appearance|A07-progress|D04-removal-focus|A03-rtl-offset) (PASS|FAIL)$|^COMBINED_STRICT_APP (PASS|FAIL)$"
    t=replace(t,oldpattern,newpattern)
    return t,pins,values
def build(parent,out):
    t,pins,values=render(parent)
    out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside repository")
    p=out/NEW;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("x") as f:f.write(t)
    print("COMBINED35 COMPILE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",required=True,type=Path);a=p.parse_args();build(a.parent,a.out)
