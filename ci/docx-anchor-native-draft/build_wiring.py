"""Dormant exact one-workflow DOCX long anchor activation; no dispatch."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
OLD=".github/workflows/duo-epub-return-preflight-d09.yml"
NEW=".github/workflows/duo-docx-anchor-long-d09.yml"
OLD_SHA="082c9ce05a96f4dcf56e897e667489bea07eaf7191193f796ed546a7dfc571a4"
OLD_ACT="edd3593481157208907f8531751e1526a4a4e43d"
OLD_PARENT="7b987458830cab226d9e69af5c2477dd8e175288"
OLD_MESSAGE="Verify actual EPUB return stage with exact precompiled HEVC decoder [duo-epub-return-preflight]"
MESSAGE="Verify actual long DOCX nonzero semantic restoration [duo-docx-anchor-long]"
CANDIDATE="b251de1893def0a28973a327da982ef950ef7853"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
BASELINES=("de2f9c57f752ec1bc0b961b2becc6a8107b866e5",BASE,OLD_ACT,CANDIDATE,
 "52526299bf815b44eb5fd007b5a7dd2469a52738","138e749cc43a80818e361800340445b9682680fb","466f14c8b6797588f83234f1830b2b4a3c2efa52")
DIR="ci/docx-anchor-native-draft"
TREES={"ci/docx-nonzero-anchor-draft":"4977397305853a76352676850584da58f46bc26c","ci/docx-d09":"4d97638cec84f26758c46ec323299c7f101417e2"}
RUN_PINS={DIR+"/run.sh":"0433bc6adc6843c9944d0feeda478d8a6a80e839190ac0be3b53909d3770eeb4",
 DIR+"/support.py":"f12cd29cb690c2e15bad3255393b125de9dd6508b9dedf9e30c1b62cc6e74405",
 DIR+"/test_support.py":"27d502c0d740cd0745f4a284c6f5375ac54c21afe6e3b14ce6afe0cb64900df3"}
def git(*a):return sp.check_output(["git",*a])
def sha(x):return hashlib.sha256(x).hexdigest()
def blob(ref,p):
    row=git("ls-tree",ref,"--",p).decode().strip()
    if not re.fullmatch(r"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p),row):raise RuntimeError("unsafe input: "+p)
    return git("show",ref+":"+p)
def replace(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError("template drift: "+a[:70])
    return s.replace(a,b)
def build(parent,out):
    if not re.fullmatch(r"[a-f0-9]{40}",parent) or git("rev-parse",parent).decode().strip()!=parent:raise RuntimeError("exact parent required")
    if git("rev-parse","--is-shallow-repository").strip()!=b"false":raise RuntimeError("full history required")
    if git("ls-tree",parent,"--",NEW):raise RuntimeError("workflow already present")
    if git("diff","--name-only",BASE,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"):raise RuntimeError("product drift")
    vals={}
    for ref in BASELINES:
        git("merge-base","--is-ancestor",ref,parent)
        vals[ref]=int(git("rev-list","--count",ref+".."+parent))
    depth=next((n for n in (128,256) if max(vals.values())+2<=n),None)
    if depth is None:raise RuntimeError("bounded history unavailable")
    old=blob(parent,OLD)
    if sha(old)!=OLD_SHA or old!=blob(OLD_ACT,OLD):raise RuntimeError("historical template drift")
    text=old.decode()
    pins={p:h for h,p in re.findall(r"^          ([0-9a-f]{64})  ([A-Za-z0-9_/.-]+)$",text,re.M)}
    if len(pins)!=61:raise RuntimeError("historical ledger drift")
    for p,h in pins.items():
        if sha(blob(parent,p))!=h:raise RuntimeError("historical input drift: "+p)
    additions={OLD:OLD_SHA,**RUN_PINS}
    for root,want in TREES.items():
        if git("rev-parse",parent+":"+root).decode().strip()!=want:raise RuntimeError("candidate support tree drift")
        for p in git("ls-tree","-r","--name-only",parent,"--",root).decode().splitlines():additions[p]=sha(blob(parent,p))
    fixture="ci/docx-sdk273/Harbor.b64";additions[fixture]=sha(blob(parent,fixture))
    for p,h in additions.items():
        if sha(blob(parent,p))!=h:raise RuntimeError("new input drift "+p)
    if set(additions)&set(pins):raise RuntimeError("duplicate historical pin")
    text=replace(text,"name: D09 actual EPUB return stage and precompiled decoder on iPhone 17","name: D09 actual long DOCX nonzero semantic restoration on iPhone 17")
    text=replace(text,OLD,NEW,3);text=replace(text,OLD_PARENT,parent,3);text=replace(text,OLD_MESSAGE,MESSAGE)
    text=replace(text,"--depth=128 ",f"--depth={depth} ")
    a=text.index("          # BEGIN PINNED BASELINE ANCESTRY");b=text.index("          # END PINNED BASELINE ANCESTRY",a)
    lines=["          # BEGIN PINNED BASELINE ANCESTRY"]
    for r,n in vals.items():lines.extend([f"          git cat-file -e {r}^{{commit}}",f"          git merge-base --is-ancestor {r} HEAD",f'          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"'])
    text=text[:a]+"\n".join(lines)+"\n"+text[b:]
    text=replace(text,"          END\n          printf","".join(f"          {h}  {p}\n" for p,h in sorted(additions.items()))+"          END\n          printf")
    text=replace(text,"          shasum -a 256 -c ../inputs\n","".join(f'          test "$(git rev-parse HEAD:{p})" = "{h}"\n' for p,h in TREES.items())+"          shasum -a 256 -c ../inputs\n")
    text=replace(text,"          printf 'EPUB_RETURN_PREFLIGHT_REGRESSIONS OK\\n' >&3",
       "          python3 -I -B -m unittest discover -s ci/docx-nonzero-anchor-draft -v 3>&-\n"
       "          python3 -I -B -m unittest discover -s ci/docx-anchor-native-draft -p test_support.py -v 3>&-\n"
       "          printf 'DOCX_ANCHOR_LONG_REGRESSIONS OK\\n' >&3")
    a=text.index("            GIT_TERMINAL_PROMPT=0 python3 -I -B ci/epub-return-preflight-draft/preflight.py");b=text.index("          phase=SEAL",a)
    text=text[:a]+'''            GIT_TERMINAL_PROMPT=0 bash ci/docx-anchor-native-draft/run.sh 3>&- || result=fail
          if [[ "$result" == pass ]]; then
            python3 -I -B - 3>&- <<'PY_DOCX_PROOF' || result=fail
          import re,sys
          from pathlib import Path
          sys.path.insert(0,"ci/d09")
          import d09
          log=d09.evidence_file(Path("citation-proof/run.log"),8<<20).decode(errors="strict")
          d09.require(log.splitlines().count("D09 DOCX ANCHOR PARSER_DECODER_BINDING_OK")==1,"binding marker")
          d09.require(len(re.findall(r"^D09 ORIGINAL SAMPLE GATE OK ",log,re.M))==1,"strict gate marker")
          PY_DOCX_PROOF
          fi
'''+text[b:]
    text=replace(text,"name: d09-epub-","name: d09-docx-anchor-")
    if text.split("phase=SEAL",1)[1].split("      - name: Transfer one ciphertext",1)[0]!=old.decode().split("phase=SEAL",1)[1].split("      - name: Transfer one ciphertext",1)[0]:raise RuntimeError("seal drift")
    out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    if out==repo or repo in out.parents:raise RuntimeError("output outside checkout required")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(text)
    print(parent,depth,len(pins)+len(additions),sha(text.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args();build(a.parent,a.out)
