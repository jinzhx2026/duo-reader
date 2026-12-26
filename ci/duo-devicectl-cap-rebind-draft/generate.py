"""Rebind the exact unallocated CoreDevice stage0 diagnostic, no native dispatch."""
import argparse, hashlib, re, subprocess as sp, sys
from pathlib import Path
ACTUAL="e0afca390e629f4f83d8b783378697587c75b7c7"
TREE="2a90ab7ff7268d2a1563e9ce431525afb302b848"
PARENT="8d19f2e076d3417d7b17ca5a7f322c1932a92eef"
OLD=".github/workflows/duo-devicectl-capability-d09.yml"
OLD_SHA="b4765c9cb5897ff893f8f49a7ac767f5efe17ce968fe1596bb1000dde4b8bef4"
NEW=".github/workflows/duo-devicectl-capability-fresh-d09.yml"
MESSAGE="Discover exact Duo CoreDevice capability in fresh allocation read-only [duo-devicectl-capability-fresh]"
OLD_MESSAGE="Discover exact Duo CoreDevice recording capability read-only [duo-devicectl-capability]"
DIRS=("ci/duo-devicectl-cap-workflow-draft","ci/duo-devicectl-cap-probe-draft")
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
PINS={OLD:OLD_SHA}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=60)
def blob(repo,ref,p):
    row=git(repo,"ls-tree","-z",ref,"--",p)
    need(re.fullmatch(rb"100644 blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",row) is not None,"unsafe source "+p)
    return git(repo,"show",ref+":"+p)
def once(s,a,b):
    need(s.count(a)==1,"exact template anchor "+a[:60]);return s.replace(a,b)
def render(repo,parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git(repo,"rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git(repo,"rev-parse","--is-shallow-repository").strip()==b"false","full reviewed history")
    need(git(repo,"rev-parse",ACTUAL+"^{tree}").decode().strip()==TREE,"actual historical tree")
    need(git(repo,"show","-s","--format=%P",ACTUAL).decode().strip()==PARENT,"actual parent drift")
    need(git(repo,"show","-s","--format=%B",ACTUAL).decode().rstrip("\n")==OLD_MESSAGE,"actual trigger")
    need(git(repo,"diff","--no-renames","--name-status",PARENT,ACTUAL,"--").decode().strip()=="A\t"+OLD,"actual single scope")
    git(repo,"merge-base","--is-ancestor",ACTUAL,parent)
    need(not git(repo,"ls-tree",parent,"--",NEW),"new workflow exists")
    need(not git(repo,"diff","--name-only",BASE,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"),"formal product drift")
    raw=blob(repo,ACTUAL,OLD)
    need(sha(raw)==sha(blob(repo,parent,OLD))==OLD_SHA,"actual workflow drift")
    text=raw.decode()
    pins=dict(PINS)
    pin_rx=re.search(r"<<'END'\n(.*?)\n          END",text,re.S)
    need(pin_rx is not None,"actual input section")
    for row in pin_rx[1].splitlines():
        h,p=row.strip().split("  ",1)
        need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,ACTUAL,p))==h,"actual pinned source "+p);pins[p]=h
    need(len(pins)==12,"exact pin count")
    for d in DIRS:
        need(git(repo,"ls-tree","-r",parent,"--",d)==git(repo,"ls-tree","-r",ACTUAL,"--",d),"exact package drift "+d)
    refs=[r for _,r in re.findall(r'HEAD~(\d+)\)" = "([0-9a-f]{40})"',text)]+[ACTUAL]
    need(len(refs)==4 and len(set(refs))==4,"exact ancestor template")
    distances={}
    chain=git(repo,"rev-list","--first-parent","--max-count=255",parent).decode().splitlines()
    for r in refs:
        need(r in chain,"baseline absent or too deep")
        git(repo,"merge-base","--is-ancestor",r,parent);d=chain.index(r)+1
        need(d<256,"bounded depth256 insufficient");distances[r]=d
    text=text.replace(PARENT,parent).replace(OLD,NEW).replace(OLD_MESSAGE,MESSAGE)
    text=once(text,"--depth=128","--depth=256")
    text=once(text,"name: D09 Duo CoreDevice capability read-only discovery (not a product pass)","name: D09 Duo CoreDevice fresh read-only capability (not a product pass)")
    text=once(text,"name: d09-duo-devicectl-capability-","name: d09-duo-devicectl-capability-fresh-")
    text=text.replace("d09-transfer","cap-fresh-transfer").replace("$RUNNER_TEMP/d09.","$RUNNER_TEMP/cap-fresh.")
    start='          test "$(git rev-parse --verify HEAD~'
    end="          cat > ../inputs <<'END'\n"
    need(text.count(start)==3 and text.count(end)==1,"ancestor template")
    pre,tail=text.split(start,1);_,rest=tail.split(end,1)
    block=[]
    for r,d in distances.items():
        block.extend([f'test "$(git rev-parse --verify HEAD~{d})" = "{r}"',f"git merge-base --is-ancestor {r} HEAD"])
    block += [f'test "$(git rev-parse {ACTUAL}^{{tree}})" = {TREE}',f'test "$(git ls-tree HEAD -- {NEW} | cut -d\' \' -f1)" = 100644']
    for d in DIRS:block.append(f"git ls-tree -r HEAD -- {d} | cmp - <(git ls-tree -r {ACTUAL} -- {d})")
    text=pre+"".join("          "+s+"\n" for s in block)+end+rest
    text=once(text,"          END\n          printf",f"          {OLD_SHA}  {OLD}\n          END\n          printf")
    need("ci/d09/seal.py fail " in text and "run: exit 1" in text and "recordVideo" not in text and "xcodebuild" not in text and "workflow_dispatch" not in text and "secrets." not in text,"diagnostic only")
    return text
def verify(repo,parent,head):
    need(re.fullmatch(r"[0-9a-f]{40}",head) and git(repo,"show","-s","--format=%P",head).decode().strip()==parent,"exact direct parent")
    need(git(repo,"show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git(repo,"diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact child scope")
    need(blob(repo,head,NEW)==render(repo,parent).encode(),"exact child bytes")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,required=True);p.add_argument("--parent",required=True);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print("DUO_CAPABILITY_FRESH_WORKFLOW_SCOPE_ONLY_OK")
    else:sys.stdout.write(render(a.repo,a.parent))
