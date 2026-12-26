"""Dormant exact one-path native A06 workflow generator."""
import argparse, hashlib, json, re, subprocess as sp
from pathlib import Path
DIR="ci/a06-owned-cold-native-draft"
FROZEN="2a589f1a545c23b28ccfd0b0b450c0effdce3587"
TREE="a2286305e979875d1392053c1e662eea7aafa1f2"
TEMPLATE=".github/workflows/duo-cancel-decoder-preflight-d09.yml"
TEMPLATE_REF="49bc6211b649a41dc9ed384cc3e3fc84e9b712ca"
TEMPLATE_SHA="003683a9531c224fe50e1d6c4b6b9a985081ef499e8dc785b2f59c05fb7ad6e1"
TEMPLATE_PARENT="5879c5e2b86a906a3effada268d71f5e260630ec"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
OLDEST="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
ACTUAL="f3452710e0748055f2738935a79a9ad3752800af"
SOURCE="f4d6c11be6be567ace445b85dcec30615169b897"
NEW=".github/workflows/duo-a06-owned-real-files-cold.yml"
MESSAGE="Verify actual A06 owned TXT appearance and cold persistence [duo-a06-owned-real-files-cold]"
TITLE="A06 actual owned TXT appearance and cold persistence"
CASE="DuoReaderUITests/OwnedReadingAppearanceTests/testRealFilesTXTSharedAppearanceCold"
MARKER="A06_REAL_FILES_COLD_APPEARANCE_PASS"
PINS={
TEMPLATE:TEMPLATE_SHA,
DIR+"/OwnedReadingAppearanceColdTests.swift":"966f35890c70c2c0e5177de361b86840515fdb3c03f4b5d63d9857b54f95cff2",
DIR+"/README.md":"d52a9e43fc8a568cdd9fd3d9a7f570abd12fa5d9f467ad2f1ecae5468caebdd1",
DIR+"/bound.py":"a70e2a320f55e7fce85b7f15d58e25b17b0544208e39b0e3bd8c29c1758072a3",
DIR+"/manifest.json":"38ec05ec4bd1f45340d3b8631633eb93b22a77fe8c0b315ffce0b06d5dbcb58b",
DIR+"/native.py":"b1cc1ef734aad85faf5d85c2f56667a73719079dcbc96fc2cda8b7be216eb8f4",
DIR+"/run.sh":"eb8b5f714c26e90c192e71f51102042b20213cb8a6034344d60360a6051f6bb7",
DIR+"/source.py":"094ceb811d5030a6ec314759fb395e96054c5aec451126511013919676374da5",
DIR+"/test_candidate.py":"50c5e14f275386a6fadb52db8585409e53c0299f5acc5a529333204e214d6657",
"ci/receipt/verify.py":"3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1"}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def blob(ref,p):
    r=git("ls-tree","-z",ref,"--",p)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",r) is not None,"unsafe input "+p)
    return git("show",ref+":"+p)
def replace(t,a,b,count=1):
    need(t.count(a)==count,"exact native template drift "+a[:60]);return t.replace(a,b)
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) is not None and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(not git("ls-tree",parent,"--",NEW),"new workflow already exists")
    need(git("show","-s","--format=%T",FROZEN).decode().strip()==TREE,"A06 frozen tree")
    refs=(BASE,OLDEST,ACTUAL,SOURCE,FROZEN,TEMPLATE_REF)
    values={}
    for r in refs:
        git("merge-base","--is-ancestor",r,parent)
        values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=256,"bounded depth256 insufficient")
    need(not git("diff","--name-only",BASE,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"),"formal product drift")
    for p,h in PINS.items():need(sha(blob(parent,p))==h and sha(blob(FROZEN,p))==h,"A06 frozen input "+p)
    tree=git("ls-tree","-r",parent,"--",DIR)
    need(tree==git("ls-tree","-r",FROZEN,"--",DIR),"exact A06 tree")
    m=json.loads(blob(parent,DIR+"/manifest.json"))
    need(len(m["historical84"])==84 and len(m["previous_final"])==30 and len(m["final"])==33 and len(m["initial"])==33 and len(m["capture_post"])==2 and m["source_anchor"]==SOURCE,"exact A06 scope")
    pins=dict(PINS)
    for p,h in m["historical84"].items():need(sha(blob(ACTUAL,p))==h,"actual historical pin "+p)
    for group in (m["historical84"],m["pins"]):
        for p,h in group.items():
            need((p not in pins or pins[p]==h) and sha(blob(parent,p))==h and sha(blob(FROZEN,p))==h,"A06 transitive pin "+p);pins[p]=h
    p=m["actual_second_workflow"];h=m["actual_second_workflow_sha"]
    need(sha(blob(ACTUAL,p))==sha(blob(parent,p))==sha(blob(FROZEN,p))==h,"actual second workflow")
    pins[p]=h
    t=blob(TEMPLATE_REF,TEMPLATE).decode()
    need(sha(t.encode())==TEMPLATE_SHA,"exact native template")
    t=replace(t,"name: D09 fresh double cancellation with exact precompiled HEVC decoder on iPhone 17","name: "+TITLE)
    t=replace(t,TEMPLATE,NEW,t.count(TEMPLATE))
    t=replace(t,TEMPLATE_PARENT,parent,t.count(TEMPLATE_PARENT))
    t=replace(t,"Verify fresh double cancellation with precompiled exact HEVC decoder [duo-cancel-decoder-preflight]",MESSAGE)
    t=t.replace("d09-transfer","a06-cold-transfer").replace("d09-failed","a06-cold-failed").replace("$RUNNER_TEMP/d09.","$RUNNER_TEMP/a06-cold.")
    t=replace(t,"name: d09-cancel-decoder-preflight-","name: a06-owned-cold-")
    start="          cat > ../inputs <<'END'\n"
    end="          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n"
    need(t.count(start)==t.count(end)==1,"exact template preflight boundaries")
    before,tail=t.split(start,1);_,after=tail.split(end,1)
    block=["# BEGIN PINNED BASELINE ANCESTRY"]
    for r,n in values.items():
        block.extend([f"git cat-file -e {r}^{{commit}}",f"git merge-base --is-ancestor {r} HEAD",f'test "$(git rev-list --count {r}..HEAD)" = "{n+1}"'])
    block += ["# END PINNED BASELINE ANCESTRY",f'test "$(git rev-parse {FROZEN}^{{tree}})" = "{TREE}"',
              f'printf "%s\\n" "{NEW}" > ../allow',
              'git diff --name-only "$base" HEAD | LC_ALL=C sort | cmp - ../allow',
              f'test "$(git diff --name-only --diff-filter=A "$base" HEAD)" = "{NEW}"',
              f'test "$(git ls-tree HEAD -- {NEW} | cut -d\' \' -f1)" = 100644',
              'test -z "$(git diff --name-only --diff-filter=DRT "$base" HEAD)"',
              f"git diff --quiet {BASE} HEAD -- DuoReader Config Share DuoReaderUITests project.yml",
              "cat > ../inputs <<'INPUTS'"]
    block += [f"{h}  {p}" for p,h in sorted(pins.items())]
    block += ["INPUTS","shasum -a 256 -c ../inputs",f"cat > ../a06-tree <<'A06_TREE'"]
    block += tree.decode().splitlines()
    block += ["A06_TREE",f"git ls-tree -r HEAD -- {DIR} | cmp - ../a06-tree",f'test -z "$(find {DIR} -type l -print)"',
              f"python3 -I -B {DIR}/test_candidate.py . -q 3>&-",
              'printf "A06_SOURCE_REGRESSIONS OK\\n" >&3',
              'phase=CANDIDATE',
              'git worktree add --detach ../a06-prepare "$GITHUB_SHA" 3>&-',
              f'(cd ../a06-prepare && python3 -I -B {DIR}/source.py prepare --ref "$GITHUB_SHA") > ../prepare.log 2>&1 3>&-',
              f'test "$(grep -xc \'A06_SOURCE_PREPARED a06-owned-real-files-cold-v1 {m["fixture_sha"]}\' ../prepare.log)" = 1',
              'git worktree remove --force ../a06-prepare 3>&-',
              'test -z "$(git status --short --untracked-files=all)"',
              'printf "A06_EXACT_SOURCE_SCOPE 31_PRODUCT_2_TEST_OBSERVER_2_CAPTURE OK\\nCANDIDATE OK\\n" >&3']
    t=before+"".join("          "+x+"\n" for x in block)+end+after
    t=replace(t,'GIT_TERMINAL_PROMPT=0 bash ci/cancel-decoder-preflight-draft/run.sh --combined-hevc-disposable 3>&- || result=fail',f'GIT_TERMINAL_PROMPT=0 bash {DIR}/run.sh "$GITHUB_SHA" 3>&- || result=fail')
    t=replace(t,"          phase=SEAL\n",f'''          phase=A06_NATIVE_GATE
          if [[ "$result" == pass ]]; then
            if [[ -f citation-proof/run.log && ! -L citation-proof/run.log && -s citation-proof/run.log ]]; then
              test "$(grep -xc '{MARKER}' citation-proof/run.log)" = 1 || result=fail
              test "$(grep -c '^D09 ORIGINAL SAMPLE GATE OK ' citation-proof/run.log)" = 1 || result=fail
            else result=fail; fi
          fi
          printf 'A06_NATIVE_OUTCOME %s\\n' "$result" >&3
          phase=SEAL
''')
    need(t.count(f"bash {DIR}/run.sh")==1 and t.count("ci/d09/seal.py")>=1 and "workflow_dispatch" not in t and "secrets." not in t and "run.py compile" not in t,"native only")
    return t,pins,values
def verify(parent,head):
    text,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) is not None and git("show","-s","--format=%P",head).decode().strip()==parent,"exact child parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact child path scope")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==text.encode(),"exact child workflow mode/bytes")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(t)
    print("A06 NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"choose verify or output");verify(a.parent,a.verify_head);print("A06_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
