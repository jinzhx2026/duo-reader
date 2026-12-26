"""Dormant single fresh full EPUB run to obtain missing original receipt."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
ACT="edd3593481157208907f8531751e1526a4a4e43d"
ACT_TREE="ef0c3c24b8a255f6290a03430bcad155f76ca6c4"
OLD=".github/workflows/duo-epub-return-preflight-d09.yml"
OLD_SHA="082c9ce05a96f4dcf56e897e667489bea07eaf7191193f796ed546a7dfc571a4"
OLD_PARENT="7b987458830cab226d9e69af5c2477dd8e175288"
OLD_MESSAGE="Verify actual EPUB return stage with exact precompiled HEVC decoder [duo-epub-return-preflight]"
NEW=".github/workflows/duo-epub-original-receipt-fresh-d09.yml"
MESSAGE="Obtain one fresh complete EPUB original receipt with unchanged native case [duo-epub-original-receipt-fresh]"
PRODUCT="1cede001a6f0767e31b81f4980e47b206ff31c60"
BASELINES=("de2f9c57f752ec1bc0b961b2becc6a8107b866e5",PRODUCT,"52526299bf815b44eb5fd007b5a7dd2469a52738","138e749cc43a80818e361800340445b9682680fb","466f14c8b6797588f83234f1830b2b4a3c2efa52",ACT)
PRODUCT_PATHS=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
SUPPORT=("ci/d09","ci/epub-d09","ci/epub-resume","ci/epub-return-controls","ci/format-candidates","ci/start-ab","ci/epub-ax-workflow-draft","ci/epub-return-preflight-draft","ci/cancel-decoder-preflight-draft")
CASE="DuoReaderUITests/EPUBRootTests/testExportEPUBSpineAndReopen"
ROUTE="ci/epub-return-preflight-draft/preflight.py run-disposable"
def need(ok,why):
    if not ok:raise RuntimeError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=90)
def blob(ref,p):
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",git("ls-tree","-z",ref,"--",p)) is not None,"unsafe exact input "+p)
    return git("show",ref+":"+p)
def replace(t,a,b,n=1):
    need(t.count(a)==n,"actual workflow template drift "+a[:60]);return t.replace(a,b)
def block(t,start,end,body):
    need(t.count(start)==t.count(end)==1,"actual template block")
    a=t.index(start)+len(start);b=t.index(end,a);return t[:a]+body+t[b:]
def ledger(text):
    match=re.search(r"(?m)^          cat > ../inputs <<'END'\n(.*?)^          END$",text,re.M|re.S)
    need(match is not None,"actual 61-pin ledger absent")
    pins={}
    for line in match.group(1).splitlines():
        row=re.fullmatch(r"          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)",line)
        need(row is not None and row[2] not in pins,"malformed/duplicate pin")
        pins[row[2]]=row[1]
    return pins
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) is not None and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator ancestry")
    need(git("show","-s","--format=%T",ACT).decode().strip()==ACT_TREE,"exact prior actual activation tree")
    git("merge-base","--is-ancestor",ACT,parent)
    need(not git("ls-tree",parent,"--",NEW),"single fresh receipt route already exists")
    # Refuse a later EPUB workflow change even if undone; also detect the
    # same original case/wrapper added in otherwise unrelated workflow paths.
    need(not git("log","--format=%H",ACT+".."+parent,"--",".github/workflows/*epub*"),"later EPUB workflow history requires manual scope review")
    need(not git("log","--format=%H","-G",ROUTE+"|"+CASE,ACT+".."+parent,"--",".github/workflows"),"later same-case workflow history")
    need(not git("diff","--name-only",PRODUCT,parent,"--",*PRODUCT_PATHS),"formal product drift")
    need(not git("diff","--name-only",ACT,parent,"--",*SUPPORT),"actual support tree drift")
    raw=blob(parent,OLD);need(sha(raw)==OLD_SHA and raw==blob(ACT,OLD),"exact native predecessor workflow drift")
    t=raw.decode();pins=ledger(t)
    need(len(pins)==61 and OLD not in pins,"exact actual prior ledger scope")
    for p,h in pins.items():need(sha(blob(parent,p))==h==sha(blob(ACT,p)),"actual prior input drift "+p)
    pins[OLD]=OLD_SHA
    values={}
    for a in BASELINES:
        git("merge-base","--is-ancestor",a,parent);values[a]=int(git("rev-list","--count",a+".."+parent))
    depth=next((n for n in (128,256) if max(values.values())+2<=n),None)
    need(depth is not None,"bounded depth256 insufficient")
    t=replace(t,"name: D09 actual EPUB return stage and precompiled decoder on iPhone 17","name: D09 one fresh original EPUB receipt on iPhone 17")
    t=replace(t,OLD,NEW,3);t=replace(t,OLD_PARENT,parent,3);t=replace(t,OLD_MESSAGE,MESSAGE)
    t=replace(t,"--depth=128 ",f"--depth={depth} ")
    ancestry="\n"+''.join(f"          git cat-file -e {a}^{{commit}}\n          git merge-base --is-ancestor {a} HEAD\n          test \"$(git rev-list --count {a}..HEAD)\" = \"{d+1}\"\n" for a,d in values.items())
    t=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY",ancestry)
    t=block(t,"          cat > ../inputs <<'END'","          END\n          printf","\n"+''.join(f"          {h}  {p}\n" for p,h in sorted(pins.items())))
    need(t.split("phase=TOOLCHAIN",1)[1]==raw.decode().split("phase=TOOLCHAIN",1)[1],"native/decoder/capture/strict original/seal drift")
    need(t.count("github.run_attempt == '1'")==1 and t.count(ROUTE)==1 and "ci/d09_original_gate.py --case" not in t and "workflow_dispatch" not in t,"one exact native route/fresh event fence")
    return t,pins,values,depth
def verify(parent,head):
    t,_,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) is not None and git("show","-s","--format=%P",head).decode().strip()==parent,"exact child parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact fresh trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact one workflow addition")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==t.encode(),"exact child mode/bytes")
def build(parent,out):
    t,pins,values,depth=render(parent)
    out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x") as f:f.write(t)
    print("EPUB_RECEIPT_FRESH",parent,len(pins),depth,max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("EPUB_RECEIPT_FRESH_SCOPE_ONLY_OK")
    else:need(a.out is not None,"outside output required");build(a.parent,a.out)
