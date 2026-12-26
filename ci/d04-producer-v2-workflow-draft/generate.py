"""Distinct dormant D04 producer-only ordinary phone native workflow; no activation."""
import argparse,hashlib,json,re,subprocess as sp,types
from pathlib import Path
DIR="ci/d04-producer-v2-draft"
FOLDER="ci/d04-producer-v2-workflow-draft"
UI="ci/d04-native-ui-draft"
COMBINED="ci/combined35-workflow-draft/build_wiring.py"
COMBINED_SHA="834aca476fac8a3b0e88817ff9a20654391882570b7b514f485142fe4a965d41"
UI_FREEZE="b9fdfefbada886a72b9609ea4cbcf94c7f96a150"
UI_TREE="fb0ba20973bff680edd241cd1f3aa383ab8b10e2"
OLD_HOST="6edafba310c68da5f1fc8882a52af853862f2935"
OLD_TREE="256608e29c3cd2b17076769e00e83e7e295f95e3"
ORIGINAL_V2="5b8e7a0e7397c4a408ec111fcd5d5d336347e43f"
ORIGINAL_TREE="52a6f67315d8ff1dae0367e6f083b1cdcdb80701"
FROZEN="078d29d84bf12ff9511c70002a9b97445f40bdc9"
TREE="5b63ef15bb3cc5f2c0db96dd075bf59ef0534551"
NATIVE="3d093c8e209da4e3058379ac5f5c7ed16027f483"
TEMPLATE=".github/workflows/duo-a03-geometry-phone-decoder-preflight.yml"
TEMPLATE_SHA="fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95"
TEMPLATE_PARENT="8c52defc9fe7e5939d9ed5e7c628b8ac9f1e47c4"
NEW=".github/workflows/duo-d04-removal-focus-phone-native-v2.yml"
MESSAGE="Verify actual D04 ordinary phone last-rack archive removal focus V2 [duo-d04-removal-focus-phone-native-v2]"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
TITLE="D04 actual ordinary phone last-rack archive removal focus V2"
PINS={
COMBINED:COMBINED_SHA,TEMPLATE:TEMPLATE_SHA,
"ci/archive-live-generated-v5-draft/cipher_sha.py":"bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c",
"ci/d04-native-runner-draft/capture.py":"3ec5a9e1d6a29f86d9ee73239db593279fca268c75e4c6b6eab2560b3ff4cb44",
DIR+"/README.md":"5e4f88950072262f3def112ac16f035cd98f9fe34f4476c8a15d2205d49680e7",
DIR+"/capture.py":"f8a5ad1c1e5cf6c77bcd2d1921c92254363c63f5f6e3de993bc58dfaf675a6d4",
DIR+"/receipt.py":"7486132ad3624c4d6e66ad71adf315977318704baa303b0ab53fddecb1150078",
DIR+"/run.sh":"2aff6287f6b97fa7c675f495ccdcac9b12d9fc83105e6e6c0e77a6300abb5731",
DIR+"/seal.sh":"d79b4fdaf21beec47aacb356eb5452aa8a63f3060ca9b44171fb3447310448b3",
DIR+"/test_runner.py":"b90487b762701061b4baa5d352d9873350f7eba5cded376ebe1ad69f47c376fd",
UI+"/README.md":"b75cac4d883d5b4275db31f5373ea2dac1c24025889afa1a266a169d4e4a1637",
UI+"/D04RemovalFocusUITests.swift":"8175e421cff4eb3408e5f3cead8d80927c4ebe5f8743c2709c42f4c30e31542e",
UI+"/d04-selected-rack-after-combined35.patch":"aa4c5304084e5bc4644e4475b86ec7953d98a713ddc1ccb2b537e31946d7ad78",
UI+"/prepare_native.py":"c19d5fb2eaa52710ec0ea4c25008b321fe3bf19d030a80d5b14c7a19555d00a3",
UI+"/test_prepared.py":"b3ef85e892bb15dde4554dedcba8305dffefe773d5e8a7cad1da91af7b88d85f",
"ci/a03-geometry-receipt-draft/receipt.py":"9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2",
"ci/receipt/verify.py":"3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1",
"ci/compile_inner_ticks.py":"bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4",
"ci/test_d09_original_gate.py":"b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8",
}
CASE="DuoReaderUITests/D04RemovalFocusUITests/testPhoneRemoveLastBFromSurvivingA"
GENERATED="d363685da0b74f51e27cf213617ea076dbe52948ef5cf355536ec0e83a950b65"
RECORDER="e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02"
DECODER="5b833c4b7b2793b67070b17456d3baff858ff4e69aa69db455ee2e022da4a4bb"
EXPECTED_PIN_COUNT=144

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
    own=git("ls-tree","-r",parent,"--",FOLDER).decode().splitlines();need(len(own)==3 and all(x.startswith("100644 blob ") for x in own) and {x.split("\t",1)[1] for x in own}=={FOLDER+"/"+n for n in ("README.md","generate.py","test_generate.py")},"exact dormant generator inventory")
    need(blob(parent,FOLDER+"/generate.py")==Path(__file__).read_bytes(),"generator source not exact committed bytes")
    for ref,tree_hash in ((FROZEN,TREE),(UI_FREEZE,UI_TREE),(OLD_HOST,OLD_TREE),(ORIGINAL_V2,ORIGINAL_TREE)):
        need(git("show","-s","--format=%T",ref).decode().strip()==tree_hash,"D04 frozen tree drift")
        git("merge-base","--is-ancestor",ref,parent)
    git("merge-base","--is-ancestor",NATIVE,parent)
    for p,h in PINS.items():need(sha(blob(parent,p))==h and sha(blob(FROZEN,p))==h,"D04 frozen input drift "+p)
    need(git("diff","--no-renames","--name-status",ORIGINAL_V2,FROZEN,"--",DIR).decode().strip()=="M\t"+DIR+"/test_runner.py","exact test-only V2 packaging correction")
    for n,h in PINS.items():
        if n.startswith(DIR+"/") and not n.endswith("/test_runner.py"):need(sha(blob(ORIGINAL_V2,n))==h,"unchanged initial V2 runtime/README")
    need(sha(blob(OLD_HOST,"ci/d04-native-runner-draft/capture.py"))==PINS["ci/d04-native-runner-draft/capture.py"],"exact historical producer counterexample source")
    host_tree=git("ls-tree","-r",parent,"--",DIR);ui_tree=git("ls-tree","-r",parent,"--",UI)
    need(host_tree==git("ls-tree","-r",FROZEN,"--",DIR) and ui_tree==git("ls-tree","-r",UI_FREEZE,"--",UI),"D04 exact source/support tree drift")
    for p,h in PINS.items():
        if p.startswith(UI+"/"):need(sha(blob(UI_FREEZE,p))==h,"D04 original UI fixture drift "+p)
    # Validate, but do not execute, the exact previously reviewed combined35
    # generator to collect all 114 transitive source and ancestry pins.
    combined=module(blob(parent,COMBINED),"reviewed_combined35",COMBINED)
    combined.NEW=NEW
    _,pins,values=combined.render(parent)
    need(len(pins)==114,"exact combined35 transitive pins")
    cap=module(blob(parent,DIR+"/capture.py"),"reviewed_d04",DIR+"/capture.py")
    need(cap.CASE==CASE and cap.GENERATED==GENERATED and cap.RECORDER==RECORDER and cap.DECODER==DECODER and cap.CLIPS==("01-archive-B","02-collapse-A") and cap.EXPERIMENT=="D04-producer-ordinary-phone-v2","exact producer-only D04 case and original source")
    for p,h in {**PINS,**cap.PINS}.items():
        need(sha(blob(parent,p))==h and sha(blob(FROZEN,p))==h and (p not in pins or pins[p]==h),"overlap or native pin drift "+p)
        pins[p]=h
    need(len(pins)==EXPECTED_PIN_COUNT,"exact D04 total transitive input scope")
    for ref in (FROZEN,UI_FREEZE,NATIVE,OLD_HOST,ORIGINAL_V2):
        values[ref]=int(git("rev-list","--count",ref+".."+parent))
    need(max(values.values())+2<=256,"bounded depth256 insufficient")
    t=blob(NATIVE,TEMPLATE).decode()
    need(sha(t.encode())==TEMPLATE_SHA,"reviewed native template drift")
    t=replace(t,"name: A03 actual RTL phone geometry with exact precompiled HEVC decoder","name: "+TITLE)
    t=replace(t,TEMPLATE,NEW,3)
    t=replace(t,TEMPLATE_PARENT,parent,3)
    t=replace(t,"Verify actual A03 unscaled RTL phone geometry with precompiled HEVC decoder [duo-a03-phone-decoder-preflight]",MESSAGE)
    t=t.replace("a03-geo-transfer","d04-removal-v2-transfer").replace("a03-geo-failed","d04-removal-v2-failed").replace("$RUNNER_TEMP/a03-geo.","$RUNNER_TEMP/d04-removal-v2.")
    t=replace(t,"name: a03-geo-phone-preflight-"+"$"+"{{ github.run_id }}","name: d04-removal-phone-v2-"+"$"+"{{ github.run_id }}")
    t=replace(t,'          temp=$(mktemp -d "$RUNNER_TEMP/d04-removal-v2.XXXXXXXX")','          RUNNER_TEMP="$(cd "$RUNNER_TEMP" && pwd -P)"\n          export RUNNER_TEMP\n          temp=$(mktemp -d "$RUNNER_TEMP/d04-removal-v2.XXXXXXXX")\n          temp="$(cd "$temp" && pwd -P)"\n          export TMPDIR="$temp" GIT_NO_REPLACE_OBJECTS=1')
    t=replace(t,'          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"','          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"\n          test "$(git show -s --format=%B HEAD)" = '+repr(MESSAGE))
    start='          for ancestor in '
    end='          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n'
    need(t.count(start)==t.count(end)==1,"native preflight template boundary")
    before,tail=t.split(start,1);_,after=tail.split(end,1)
    block=["# BEGIN PINNED BASELINE ANCESTRY"]
    for r,n in values.items():
        block.extend([f"git cat-file -e {r}^{{commit}}",f"git merge-base --is-ancestor {r} HEAD",f'test "$(git rev-list --count {r}..HEAD)" = "{n+1}"'])
    block+=["# END PINNED BASELINE ANCESTRY",f'test "$(git rev-parse {FROZEN}^{{tree}})" = "{TREE}"', f'test "$(git rev-parse {UI_FREEZE}^{{tree}})" = "{UI_TREE}"',f'test "$(git rev-parse {OLD_HOST}^{{tree}})" = "{OLD_TREE}"',f'test "$(git rev-parse {ORIGINAL_V2}^{{tree}})" = "{ORIGINAL_TREE}"',
            "git diff --quiet "+BASE+" HEAD -- DuoReader Config Share DuoReaderUITests project.yml",
            "cat > ../inputs <<'INPUTS'"]
    block += [f"{h}  {p}" for p,h in sorted(pins.items())]
    block += ["INPUTS","shasum -a 256 -c ../inputs",f"cat > ../d04-host-tree <<'D04_HOST_TREE'"]
    block += host_tree.decode().splitlines()
    block += ["D04_HOST_TREE",f"git ls-tree -r HEAD -- {DIR} | cmp - ../d04-host-tree",f"cat > ../d04-ui-tree <<'D04_UI_TREE'"]
    block += ui_tree.decode().splitlines()
    block += ["D04_UI_TREE",f"git ls-tree -r HEAD -- {UI} | cmp - ../d04-ui-tree",f'test -z "$(find {DIR} {UI} -type l -print)"',
              'python3 -I -B ci/combined35-compile-draft/run.py check --ref "$GITHUB_SHA" > ../d04-source-check.log 2>&1 3>&-',
              'test "$(grep -xc \'THIRD_F04_SOURCE_ONLY PASS\' ../d04-source-check.log)" = 1',
              'test "$(grep -xc \'COMBINED35_D04_EXACT_EXTRACT_ONLY PASS\' ../d04-source-check.log)" = 1',
              'test "$(grep -xc \'COMBINED35_SOURCE_REGRESSIONS OK\' ../d04-source-check.log)" = 1',
              "python3 -I -B - 3>&- <<'D04_OFFLINE'",
              "import pathlib,runpy,sys",
              "p=pathlib.Path('ci/d04-producer-v2-draft/test_runner.py').resolve()",
              "sys.path.insert(0,str(p.parent))",
              "sys.argv=[str(p),'.','-q']",
              "runpy.run_path(str(p),run_name='__main__')",
              "D04_OFFLINE",
              "printf 'PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS\\nD04_PRODUCER_V2_SOURCE_REGRESSIONS OK\\n' >&3",
              'phase=CANDIDATE','test -z "$(git status --short --untracked-files=all)"',"printf 'CANDIDATE OK\\n' >&3"]
    t=before+"".join("          "+x+"\n" for x in block)+end+after
    fallback='''          if [[ ! -d "$DEVELOPER_DIR" ]]; then
            export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer
          fi
'''
    t=replace(t,fallback,'          test -d "$DEVELOPER_DIR"\n')
    t=replace(t,'GIT_TERMINAL_PROMPT=0 python3 -I -B ci/a03-decoder-preflight-draft/preflight.py run-disposable 3>&- || result=fail','RUNNER_TEMP="$temp" GIT_TERMINAL_PROMPT=0 bash '+DIR+'/run.sh 3>&- || result=fail')
    t=replace(t,"A03_NATIVE_OUTCOME","D04_PRODUCER_V2_NATIVE_OUTCOME")
    t=replace(t,'bash ci/a03-geometry-receipt-draft/seal.sh phone',f'bash {DIR}/seal.sh')
    t=replace(t,'          printf \'SEALED %s\\n\' "$(shasum -a 256 "$RUNNER_TEMP/d04-removal-v2-transfer/object.age" | cut -d\' \' -f1)" >&3','          cipher="$(python3 -I -B ci/archive-live-generated-v5-draft/cipher_sha.py "$RUNNER_TEMP/d04-removal-v2-transfer/object.age")"\n          printf \'D04 PRODUCER V2 CIPHERTEXT SHA256 %s\\n\' "$cipher" >&3')
    need(t.count(f"bash {DIR}/run.sh 3>&- || result=fail")==1 and t.count(f"bash {DIR}/seal.sh ")==1 and "ci/combined35-compile-draft/run.py compile" not in t and "ci/combined35-compile-draft/run.py prepare" not in t and "workflow_dispatch" not in t and "secrets." not in t and "duo-d04-removal-focus-phone-native-v2" in t,"native-only producer scope")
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
    print("D04 PRODUCER NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"choose verify or output");verify(a.parent,a.verify_head);print("D04_PRODUCER_V2_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
