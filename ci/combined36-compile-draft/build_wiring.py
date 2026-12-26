"""Dormant combined36 strict compile successor; never activates."""
import argparse,hashlib,json,re,subprocess as sp,types
from pathlib import Path
DIR="ci/combined36-compile-draft"
SOURCE="ci/combined36-d04-consumer-draft"
FROZEN="06647d9c3fa3db9af53fc47f727f9ba8caab8c6d"
TREE="356d27bebc6a385c9ecfed8f78b083f749b4d0e1"
OLD="ci/combined35-workflow-draft/build_wiring.py"
OLD_SHA="834aca476fac8a3b0e88817ff9a20654391882570b7b514f485142fe4a965d41"
NEW=".github/workflows/duo-combined36-d04-consumer-strict-compile.yml"
MESSAGE="Compile combined 36 paths including D04 selected-rack consumer [duo-combined36-d04-consumer-strict-compile]"
PINS={
OLD:OLD_SHA,
"ci/combined35-compile-draft/manifest.json":"5cb0ba4cec2546ba3c44471f2588cb10f8329af4e5c445fe1ef2e8c49f9af261",
SOURCE+"/check.py":"6ebbcf6fd26bd6535faaf3bcc545b92560fb62c8bac1f4727a8ff289ef8f9a38",
SOURCE+"/manifest.json":"0c0812a39a485ea7e118cf9a19c05710c9e89532547535857789db70eab0b27e",
SOURCE+"/test_check.py":"c6b9b8b9845c043d5d281322004d63e8712a513ca356c9abdca2edda92292201",
"ci/d04-native-ui-draft/d04-selected-rack-after-combined35.patch":"aa4c5304084e5bc4644e4475b86ec7953d98a713ddc1ccb2b537e31946d7ad78",
DIR+"/run.py":"85da8b53e0d83368b54b1f07bb646415b4e592e984d49ee43b99235a048321cf",
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(ref,p):
    row=git("ls-tree","-z",ref,"--",p)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",row) is not None,"unsafe input "+p)
    return git("show",ref+":"+p)
def replace(t,a,b,count=1):
    need(t.count(a)==count,"exact combined35 template drift "+a[:60]);return t.replace(a,b)
def block(t,start,end,body):
    need(t.count(start)==t.count(end)==1,"exact template block")
    a=t.index(start)+len(start);b=t.index(end,a)
    return t[:a]+body+t[b:]
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) is not None and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(git("show","-s","--format=%T",FROZEN).decode().strip()==TREE,"combined36 frozen source tree")
    git("merge-base","--is-ancestor",FROZEN,parent)
    need(not git("ls-tree",parent,"--",NEW),"combined36 workflow already exists")
    for p,h in PINS.items():
        need(sha(blob(parent,p))==h and (p.startswith(DIR+"/") or sha(blob(FROZEN,p))==h),"combined36 reviewed input drift "+p)
    m=json.loads(blob(parent,SOURCE+"/manifest.json"));prior=json.loads(blob(parent,"ci/combined35-compile-draft/manifest.json"))
    need(len(m["final"])==36 and m["previous_combined35"]["final"]==prior["final"] and m["previous_combined35"]["initial"]==prior["initial"] and m["new_host_checks"]==[] and m["diagnostic_fixture_included"] is False,"exact 36/35 source scope")
    need(m["final"]=={**prior["final"],**m["step"]["post"]} and set(m["step"]["post"])=={"DuoReader/LibraryView.swift"},"one independent consumer path")
    # Use exact old generator, but neither activate nor require absence of
    # the old independent combined35 workflow.
    old=types.ModuleType("reviewed_combined35_generator");exec(compile(blob(parent,OLD),OLD,"exec"),old.__dict__)
    old.NEW=NEW
    text,pins,values=old.render(parent)
    need(len(pins)==114,"exact combined35 transitive inputs")
    for p,h in PINS.items():need(p not in pins or pins[p]==h,"conflicting successor pin "+p);pins[p]=h
    values[FROZEN]=int(git("rev-list","--count",FROZEN+".."+parent))
    need(max(values.values())+2<=256,"bounded depth256 insufficient")
    text=replace(text,"name: Combined 35 paths corrected A03 RTL and strict compile","name: Combined 36 paths D04 consumer and strict compile")
    text=replace(text,"Compile combined 35 paths with corrected A03 RTL and five new host fixtures [duo-combined35-e02-a06-a07-d04-a03-compile]",MESSAGE)
    text=replace(text,"Verified account, five new host outcomes and exact 35-path strict compile","Verified account, five host outcomes and exact 36-path strict compile")
    ancestry="\n"+''.join(f"          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test \"$(git rev-list --count {r}..HEAD)\" = \"{n+1}\"\n" for r,n in values.items())
    text=block(text,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY",ancestry)
    text=block(text,"          cat > ../inputs <<'END'","          END\n          printf","\n"+''.join(f"          {h}  {p}\n" for p,h in sorted(pins.items())))
    text=replace(text,"ci/combined35-compile-draft/run.py check --ref",DIR+"/run.py check --ref")
    text=replace(text,"COMBINED35_SOURCE_REGRESSIONS OK","COMBINED36_SOURCE_REGRESSIONS OK",2)
    text=replace(text,"ci/combined35-compile-draft/run.py prepare --ref",DIR+"/run.py prepare --ref")
    text=replace(text,"COMBINED35_SOURCE_ONLY_OK","COMBINED36_SOURCE_ONLY_OK")
    text=replace(text,"ci/combined35-compile-draft/run.py compile --ref",DIR+"/run.py compile --ref")
    text=replace(text,"COMBINED35_NEW_FIXTURES_AND_STRICT_COMPILE_ONLY OK","COMBINED36_NEW_FIXTURES_AND_STRICT_COMPILE_ONLY OK",2)
    text=replace(text,"combined35-compile-diagnostics-","combined36-compile-diagnostics-")
    need("ci/combined35-compile-draft/run.py compile" not in text and "workflow_dispatch" not in text and "test-without-building" not in text and "simctl" not in text,"compile-only successor scope")
    return text,pins,values
def verify(parent,head):
    text,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) is not None and git("show","-s","--format=%P",head).decode().strip()==parent,"exact child parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact child scope")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==text.encode(),"exact child mode/bytes")
def build(parent,out):
    text,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x") as f:f.write(text)
    print("COMBINED36",parent,len(pins),max(values.values())+1,sha(text.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("COMBINED36_WORKFLOW_SCOPE_ONLY_OK")
    else:need(a.out is not None,"outside output required");build(a.parent,a.out)
