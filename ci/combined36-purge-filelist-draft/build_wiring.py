"""Distinct dormant combined36 cue-cleared and exact-filelist compile successor."""
import argparse,hashlib,json,re,subprocess as sp,types
from pathlib import Path
DIR="ci/combined36-purge-filelist-draft"
OLD="ci/combined36-compile-draft/build_wiring.py"
OLD_SHA="6e6f8eae92634b8ca583fdd890cba1aa16a3412aef8bdc2cd1daf756e455d463"
FROZEN="9eff3c142143005d5f48949daa469c7bd8abf290"
TREE="b2db927f73ef53f2c0e3e675936f8928363c1f7a"
FILELIST_FREEZE="d6aa7b5cb473d88443f70ef9de71a6496a41ca15"
FILELIST_TREE="c69a0942af10818ed0d48abb4159812d6ccd774d"
NEW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
MESSAGE="Compile combined 36 cue-cleared paths and exact SwiftFileList records [duo-combined36-d04-purge-exact-filelist]"
PINS={
OLD:OLD_SHA,
"ci/d04-consumer-purge-followup-draft/consumer-purge.patch":"832670915a381d88e2a4cbdc37c766addf4237c2e11d82023b611a76747e3a0d",
"ci/d04-consumer-purge-followup-draft/test_candidate.py":"84b8be59251f69bc9c74693292ef743ae472b034d456f61094cc35bfa955a0f0",
"ci/strict-swift-filelist-draft/filelist.py":"920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d",
"ci/strict-swift-filelist-draft/test_filelist.py":"6b271f896146f4b5cb52739586e621544a9eb12636714cb981e876acfb7f4e13",
DIR+"/run.py":"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75",
}
def need(ok,why):
    if not ok:raise RuntimeError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def blob(ref,p):
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",git("ls-tree","-z",ref,"--",p)) is not None,"unsafe input "+p)
    return git("show",ref+":"+p)
def replace(t,a,b,count=1):
    need(t.count(a)==count,"exact old36 template drift "+a[:60]);return t.replace(a,b)
def block(t,start,end,body):
    need(t.count(start)==t.count(end)==1,"exact template block")
    a=t.index(start)+len(start);b=t.index(end,a);return t[:a]+body+t[b:]
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) is not None and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    for ref,tree in ((FROZEN,TREE),(FILELIST_FREEZE,FILELIST_TREE)):
        need(git("show","-s","--format=%T",ref).decode().strip()==tree,"exact frozen tree")
        git("merge-base","--is-ancestor",ref,parent)
    need(not git("ls-tree",parent,"--",NEW),"strict cue-cleared workflow already exists")
    for p,h in PINS.items():
        freeze=FILELIST_FREEZE if p.startswith("ci/strict-swift-filelist-draft/") else FROZEN
        need(sha(blob(parent,p))==h and (p.startswith(DIR+"/") or sha(blob(freeze,p))==h),"exact successor input drift "+p)
    old=types.ModuleType("reviewed_combined36_generator");exec(compile(blob(parent,OLD),OLD,"exec"),old.__dict__)
    old.NEW=NEW
    t,pins,values=old.render(parent)
    need(len(pins)==120,"exact old36 transitive inputs")
    for p,h in PINS.items():
        need(p not in pins or pins[p]==h,"conflicting source pin");pins[p]=h
    need(len(pins)==126,"exact new input scope")
    for ref in (FROZEN,FILELIST_FREEZE):values[ref]=int(git("rev-list","--count",ref+".."+parent))
    need(max(values.values())+2<=256,"bounded depth256 insufficient")
    t=replace(t,"name: Combined 36 paths D04 consumer and strict compile","name: Combined 36 cue-cleared paths and exact records compile")
    t=replace(t,"Compile combined 36 paths including D04 selected-rack consumer [duo-combined36-d04-consumer-strict-compile]",MESSAGE)
    t=replace(t,"Verified account, five host outcomes and exact 36-path strict compile","Verified account, five host outcomes and cue-cleared 36-path exact-record compile")
    ancestry="\n"+''.join(f"          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test \"$(git rev-list --count {r}..HEAD)\" = \"{n+1}\"\n" for r,n in values.items())
    t=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY",ancestry)
    t=block(t,"          cat > ../inputs <<'END'","          END\n          printf","\n"+''.join(f"          {h}  {p}\n" for p,h in sorted(pins.items())))
    for mode in ("check","prepare","compile"):t=replace(t,"ci/combined36-compile-draft/run.py "+mode+" --ref",DIR+"/run.py "+mode+" --ref")
    t=replace(t,"COMBINED36_SOURCE_REGRESSIONS OK","COMBINED36_PURGE_SOURCE_REGRESSIONS OK",2)
    t=replace(t,"COMBINED36_SOURCE_ONLY_OK","COMBINED36_PURGE_SOURCE_ONLY_OK")
    t=replace(t,"COMBINED36_NEW_FIXTURES_AND_STRICT_COMPILE_ONLY OK","COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK",2)
    t=replace(t,"combined36-compile-diagnostics-","combined36-purge-filelist-diagnostics-")
    # Independent explicit check in private compile log: old compiler
    # markers alone never satisfy this new exact record gate.
    anchor="          if ! grep -qx 'COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK' ../compile.log; then result=fail; fi"
    t=replace(t,anchor,anchor+"\n"+'          if [[ "$(grep -c \'^STRICT_SWIFT_FILELIST_EXACT_RECORDS OK {\' ../compile.log)" != 1 ]]; then result=fail; fi')
    need("workflow_dispatch" not in t and "simctl" not in t and "test-without-building" not in t,"compile-only scope")
    return t,pins,values
def verify(parent,head):
    t,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) is not None and git("show","-s","--format=%P",head).decode().strip()==parent,"exact child parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact child scope")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==t.encode(),"exact child mode/bytes")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"outside checkout")
    dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x") as f:f.write(t)
    print("COMBINED36_PURGE_FILELIST",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("COMBINED36_PURGE_FILELIST_WORKFLOW_SCOPE_ONLY_OK")
    else:need(a.out is not None,"outside output required");build(a.parent,a.out)
