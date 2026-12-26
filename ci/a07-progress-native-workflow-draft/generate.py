"""Distinct dormant A07 normal-phone native workflow; no activation."""
import argparse,hashlib,json,re,subprocess as sp,types
from pathlib import Path
DIR="ci/a07-progress-native-draft"
COMBINED="ci/combined35-workflow-draft/build_wiring.py"
COMBINED_SHA="834aca476fac8a3b0e88817ff9a20654391882570b7b514f485142fe4a965d41"
FROZEN="b9fdfefbada886a72b9609ea4cbcf94c7f96a150"
TREE="fb0ba20973bff680edd241cd1f3aa383ab8b10e2"
TEST_BASE="f4d6c11be6be567ace445b85dcec30615169b897"
NATIVE="3d093c8e209da4e3058379ac5f5c7ed16027f483"
TEMPLATE=".github/workflows/duo-a03-geometry-phone-decoder-preflight.yml"
TEMPLATE_SHA="fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95"
TEMPLATE_PARENT="8c52defc9fe7e5939d9ed5e7c628b8ac9f1e47c4"
NEW=".github/workflows/duo-a07-progress-orientation-native.yml"
MESSAGE="Verify actual A07 phone progress orientation cancellation and reopen [duo-a07-progress-orientation-native]"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
TITLE="A07 actual phone progress orientation cancellation and reopen"
PINS={
COMBINED:COMBINED_SHA,TEMPLATE:TEMPLATE_SHA,
DIR+"/README.md":"4a28e80c3513d21651615944d00690b81bc12f1135e36293b7d6af5ecf87e2b3",
DIR+"/a07.py":"411af64015c58f12fecc213044f37d8791cdfcbe7c1ef441858e7b89b0f917fd",
DIR+"/receipt.py":"4ec56ef98377a20091012a149c04cbc6260a99f670ef46581bc14e9dc4cc7b61",
DIR+"/run.sh":"95f7db9751ef2cddc6661b312f2b36a93cd088550a7ab22c7ce7f25daa683471",
DIR+"/seal.sh":"f085e61adac23a9df5140c1388f4a9547004eb044c0250a9bbb058a79421bed1",
DIR+"/test_a07.py":"65d036dee432bff1c4f901a4a45173111b22e99516873b7dbf57932bd132b3e9",
"ci/a03-geometry-receipt-draft/receipt.py":"9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2",
"ci/receipt/verify.py":"3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1",
}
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
def module(raw,name,path):
    m=types.ModuleType(name);exec(compile(raw,path,"exec"),m.__dict__);return m
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) is not None and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(not git("ls-tree",parent,"--",NEW),"new workflow already exists")
    need(git("show","-s","--format=%T",FROZEN).decode().strip()==TREE,"A07 frozen tree drift")
    for ref in (FROZEN,TEST_BASE,NATIVE):git("merge-base","--is-ancestor",ref,parent)
    for p,h in PINS.items():need(sha(blob(parent,p))==h and sha(blob(FROZEN,p))==h,"A07 frozen input drift "+p)
    tree=git("ls-tree","-r",parent,"--",DIR)
    need(tree==git("ls-tree","-r",FROZEN,"--",DIR),"A07 exact source tree drift")
    # Reuse exact reviewed combined35 validator and the entire transitive
    # input/history map. Discard its compile workflow; no Swift fixture
    # command from that workflow is used here.
    combined=module(blob(parent,COMBINED),"reviewed_combined35",COMBINED)
    combined.NEW=NEW
    _,pins,values=combined.render(parent)
    need(len(pins)==114,"exact combined35 transitive pins")
    a07=module(blob(parent,DIR+"/a07.py"),"reviewed_a07",DIR+"/a07.py")
    need(a07.FINAL_MAP=="8297fbe093866984bd12f96c6794d5726e82e2f1ad7e0cf604cc7254e9765e06" and a07.GENERATED=="842c128b42a6967b5401158b058ca49112e529f9de0b22439e2101ed636c1aa9" and a07.CASE=="DuoReaderUITests/ProgressRotationTests/testRealPhoneScrubRotationCancelConfirmAndReopen","exact A07 source/test identity")
    for p,h in {**PINS,**a07.PINS}.items():
        need(sha(blob(parent,p))==h and sha(blob(FROZEN,p))==h and (p not in pins or pins[p]==h),"overlap or native pin drift "+p)
        pins[p]=h
    for ref in (FROZEN,TEST_BASE,NATIVE):
        values[ref]=int(git("rev-list","--count",ref+".."+parent))
    need(max(values.values())+2<=256,"bounded depth256 insufficient")
    t=blob(NATIVE,TEMPLATE).decode()
    need(sha(t.encode())==TEMPLATE_SHA,"reviewed native template drift")
    t=replace(t,"name: A03 actual RTL phone geometry with exact precompiled HEVC decoder","name: "+TITLE)
    t=replace(t,TEMPLATE,NEW,3)
    t=replace(t,TEMPLATE_PARENT,parent,3)
    t=replace(t,"Verify actual A03 unscaled RTL phone geometry with precompiled HEVC decoder [duo-a03-phone-decoder-preflight]",MESSAGE)
    t=t.replace("a03-geo-transfer","a07-progress-transfer").replace("a03-geo-failed","a07-progress-failed").replace("$RUNNER_TEMP/a03-geo.","$RUNNER_TEMP/a07-progress.")
    t=replace(t,"name: a03-geo-phone-preflight-"+"$"+"{{ github.run_id }}","name: a07-progress-phone-"+"$"+"{{ github.run_id }}")
    start='          for ancestor in '
    end='          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n'
    need(t.count(start)==t.count(end)==1,"native preflight template boundary")
    before,tail=t.split(start,1);_,after=tail.split(end,1)
    block=["# BEGIN PINNED BASELINE ANCESTRY"]
    for r,n in values.items():
        block.extend([f"git cat-file -e {r}^{{commit}}",f"git merge-base --is-ancestor {r} HEAD",f'test "$(git rev-list --count {r}..HEAD)" = "{n+1}"'])
    block+=["# END PINNED BASELINE ANCESTRY",f'test "$(git rev-parse {FROZEN}^{{tree}})" = "{TREE}"',
            "git diff --quiet "+BASE+" HEAD -- DuoReader Config Share DuoReaderUITests project.yml",
            "cat > ../inputs <<'INPUTS'"]
    block += [f"{h}  {p}" for p,h in sorted(pins.items())]
    block += ["INPUTS","shasum -a 256 -c ../inputs",f"cat > ../a07-tree <<'A07_TREE'"]
    block += tree.decode().splitlines()
    block += ["A07_TREE",f"git ls-tree -r HEAD -- {DIR} | cmp - ../a07-tree",
              f'test -z "$(find {DIR} -type l -print)"',
              'python3 -I -B ci/combined35-compile-draft/run.py check --ref "$GITHUB_SHA" > ../a07-source-check.log 2>&1 3>&-',
              'test "$(grep -xc \'THIRD_F04_SOURCE_ONLY PASS\' ../a07-source-check.log)" = 1',
              'test "$(grep -xc \'COMBINED35_D04_EXACT_EXTRACT_ONLY PASS\' ../a07-source-check.log)" = 1',
              'test "$(grep -xc \'COMBINED35_SOURCE_REGRESSIONS OK\' ../a07-source-check.log)" = 1',
              f'python3 -I -B {DIR}/test_a07.py . -q 3>&-',
              "printf 'PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS\\nA07_SOURCE_REGRESSIONS OK\\n' >&3",
              'phase=CANDIDATE','test -z "$(git status --short --untracked-files=all)"',"printf 'CANDIDATE OK\\n' >&3"]
    t=before+"".join("          "+x+"\n" for x in block)+end+after
    t=replace(t,'ci/a03-decoder-preflight-draft/preflight.py run-disposable 3>&- || result=fail',DIR+'/a07.py run-disposable "$GITHUB_SHA" 3>&- || result=fail')
    t=replace(t,"A03_NATIVE_OUTCOME","A07_NATIVE_OUTCOME")
    t=replace(t,'bash ci/a03-geometry-receipt-draft/seal.sh phone',f'bash {DIR}/seal.sh phone')
    need(t.count("run-disposable")==1 and t.count(f"{DIR}/seal.sh phone")==1 and "ci/combined35-compile-draft/run.py compile" not in t and "ci/combined35-compile-draft/run.py prepare" not in t and "workflow_dispatch" not in t and "secrets." not in t,"native-only scope")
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
    print("A07 NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"choose verify or output");verify(a.parent,a.verify_head);print("A07_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
