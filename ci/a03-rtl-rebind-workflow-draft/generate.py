"""Exact fresh allocation rebind of unallocated corrected A03 phone run 51993909465."""
import argparse, hashlib, re, subprocess as sp, sys, types
from pathlib import Path
ACTUAL="5aabccb712540de1d46fc791460358efaa5fd25e"
TREE="49635731fd5550c71f5712a8dae34b1d746192ca"
ACTUAL_PARENT="309772d881636411de67cb51c08b1f59875b6793"
OLD=".github/workflows/duo-a03-geometry-phone-rtl-logical-offset.yml"
OLD_SHA="f3041a35c5c2c86fd6415a54178449a731a7e9bf9a75d3c13bf1e39f8a71c6be"
GEN="ci/a03-rtl-fix-workflow-draft/generate.py"
GEN_SHA="ca29798f135d736852e6d7affa5eaf452274018451a471fbe1b2ccde41e6a5b6"
NEW=".github/workflows/duo-a03-geometry-phone-rtl-logical-offset-rebind.yml"
MESSAGE="Verify actual A03 corrected RTL phone geometry in fresh allocation [duo-a03-phone-rtl-logical-offset-rebind]"
PINS={OLD:OLD_SHA,GEN:GEN_SHA}
DIR="ci/a03-rtl-logical-offset-draft"
BASE=ACTUAL
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(repo,ref,path):
    row=git(repo,"ls-tree","-z",ref,"--",path)
    need(re.fullmatch(rb"100644 blob [a-f0-9]{40}\t"+re.escape(path.encode())+rb"\0",row) is not None,"unsafe input "+path)
    return git(repo,"show",ref+":"+path)
def once(s,a,b):
    need(s.count(a)==1,"exact template anchor drift "+a[:80]);return s.replace(a,b)
def render(repo,parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git(repo,"rev-parse",parent).decode().strip()==parent,"exact full parent")
    need(git(repo,"rev-parse","--is-shallow-repository").strip()==b"false","complete generator history required")
    need(git(repo,"rev-parse",ACTUAL+"^{tree}").decode().strip()==TREE,"actual attempt tree")
    git(repo,"merge-base","--is-ancestor",ACTUAL,parent)
    need(not git(repo,"ls-tree",parent,"--",NEW),"new workflow already exists")
    for p,h in PINS.items():
        need(sha(blob(repo,ACTUAL,p))==sha(blob(repo,parent,p))==h,"exact prior workflow or generator drift "+p)
    old=types.ModuleType("reviewed_a03_corrected")
    exec(compile(blob(repo,ACTUAL,GEN),GEN,"exec"),old.__dict__)
    # Authenticate old exact generated workflow on old historical parent.
    old.verify(repo,ACTUAL_PARENT,ACTUAL)
    need(git(repo,"ls-tree","-r",ACTUAL,"--",old.LOCAL)==git(repo,"ls-tree","-r",parent,"--",old.LOCAL),"corrected runner package drift")
    # Rerender reviewed source validator for later parent. Only alias
    # constants change, never source, runner, original gate or receipt.
    old.NEW=NEW;old.MESSAGE=MESSAGE
    text=old.render(repo,parent)
    need(int(git(repo,"rev-list","--count",ACTUAL+".."+parent))<=246,"actual attempt outside depth256")
    text=once(text,"name: A03 actual RTL phone geometry logical offset correction","name: A03 corrected RTL phone geometry fresh allocation")
    text=once(text,"name: a03-geo-phone-rtl-logical-offset-","name: a03-geo-phone-rtl-logical-offset-rebind-")
    text=text.replace("a03-geo-transfer","a03-rtl-rebind-transfer").replace("a03-geo-failed","a03-rtl-rebind-failed").replace("$RUNNER_TEMP/a03-geo.","$RUNNER_TEMP/a03-rtl-rebind.")
    text=once(text,"; do\n            git cat-file -e \"$ancestor^{commit}\"",f" {ACTUAL}; do\n            git cat-file -e \"$ancestor^{{commit}}\"")
    anchor="          shasum -a 256 -c ../rtl-fix-inputs\n"
    pins=["          cat > ../rebind-inputs <<'REBIND_INPUTS'"]+[f"          {h}  {p}" for p,h in sorted(PINS.items())]+[
        "          REBIND_INPUTS","          shasum -a 256 -c ../rebind-inputs",
        f'          test "$(git rev-parse {ACTUAL}^{{tree}})" = {TREE}',
        f"          git ls-tree -r HEAD -- {old.LOCAL} | cmp - <(git ls-tree -r {ACTUAL} -- {old.LOCAL})"]
    text=once(text,anchor,anchor+"\n".join(pins)+"\n")
    need(text.count(old.LOCAL+"/runner.py run-disposable")==1 and text.count("ci/a03-geometry-receipt-draft/seal.sh phone")==1 and "workflow_dispatch" not in text and "secrets." not in text,"exact native route")
    return text
def verify(repo,parent,head):
    expected=render(repo,parent).encode()
    need(re.fullmatch(r"[0-9a-f]{40}",head) and git(repo,"show","-s","--format=%P",head).decode().strip()==parent,"exact child parent")
    need(git(repo,"show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"wrong exact trigger")
    need(git(repo,"diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"wrong exact activation scope")
    need(blob(repo,head,NEW)==expected,"wrong activation bytes")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,required=True);p.add_argument("--parent",required=True);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print("A03_RTL_REBIND_WORKFLOW_SCOPE_ONLY_OK")
    else:sys.stdout.write(render(a.repo,a.parent))
