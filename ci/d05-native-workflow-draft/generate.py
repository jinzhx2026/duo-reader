"""Distinct dormant D05 ordinary phone V2 native workflow; no activation."""
import argparse,hashlib,json,re,subprocess as sp,types
from pathlib import Path
DIR="ci/d05-native-runner-v2-draft"
UI="ci/d05-native-ui-draft"
GROUP="ci/group-draft-d05"
OWN="ci/d05-native-workflow-draft"
UI_FREEZE="98fb79e8885c46b23f26d348fa0e2581162eb054"
UI_TREE="85e7ccc25a668211f502ea100b207f4bc96e052e"
GROUP_FREEZE="c63cbc9770fdc88a9368a775a24d232af0b70304"
GROUP_TREE="2fb0270ab7d14b7706d8a419a0922486b0b107e7"
FROZEN="478acb8a139cf764860d815ef5d9a48cef2accb8"
TREE="94693af108a6ffb11b5d5e9e3fcc4e44f7fd04b0"
NATIVE="3d093c8e209da4e3058379ac5f5c7ed16027f483"
NATIVE_TREE="4e11bdb64820af0f1f7658fb20864fb2f3c6f614"
TEMPLATE=".github/workflows/duo-a03-geometry-phone-decoder-preflight.yml"
TEMPLATE_SHA="fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95"
TEMPLATE_PARENT="8c52defc9fe7e5939d9ed5e7c628b8ac9f1e47c4"
NEW=".github/workflows/duo-d05-category-draft-phone-native-v2.yml"
MESSAGE="Verify actual D05 ordinary phone classification validation and confirmation [duo-d05-category-draft-phone-native-v2]"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
TITLE="D05 actual ordinary phone category draft validation and confirmation V2"
PINS={
'.github/workflows/duo-a03-geometry-phone-decoder-preflight.yml':'fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95',
'ci/a03-geometry-receipt-draft/receipt.py':'9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2',
'ci/compile_inner_ticks.py':'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4',
'ci/d05-native-runner-v2-draft/README.md':'af4915fe6ac0272af9f7f1f5fbd10c6d16d9e72073a51011e48e8e55c9921fcf',
'ci/d05-native-runner-v2-draft/capture.py':'fe275b84b6cc99af82a0f4e9c732fcc197db6911233164cce6532259dd2a7aa2',
'ci/d05-native-runner-v2-draft/category_state.py':'6b95a6a49368614aa8984a4013e320e210dec8439d1868b5f21ae54d9238c0e6',
'ci/d05-native-runner-v2-draft/receipt.py':'fdeea8558bca829b8613e66c3c67245b024bdf9dc77e9456435b494a21b33e1f',
'ci/d05-native-runner-v2-draft/run.sh':'4cde64fd3d9b240bff563d1ff738848bb7bb4363250533545ec0be90f056bb3c',
'ci/d05-native-runner-v2-draft/seal.sh':'80c1d6ea781659fd3861309f9c952d2689e6f41c76b91ddd65b78bc4d2b648f3',
'ci/d05-native-runner-v2-draft/test_runner.py':'0809932ef17df6d8fb7abe7eb8c6c58453ea0c71b3a8525649791240c6549a6b',
'ci/d05-native-ui-draft/D05CategoryDraftUITests.swift':'bb92a9d8df00eee8fae21e81d707d1724aaddafed2ada6361c8be94bbdadebb2',
'ci/d05-native-ui-draft/README.md':'ba2247b2c3a16d08d06ff30061225a3b3e92a65b04be2a59bb0cffff020b8939',
'ci/d05-native-ui-draft/prepare_native.py':'fb7283121f47a4d6b1f6762573a1121e7122ff9c09919d238b12c58c91959245',
'ci/d05-native-ui-draft/test_prepare.py':'f0ff0ef1f8965911a17a7df84b1d270a98dae44c37038f1a6f84d32b5ddebc78',
'ci/group-draft-d05/GroupDraftPolicyTests.swift':'66c1c2edc5f64681d7a24ecaedc5d794230ecedf80092b521076643497025ccf',
'ci/group-draft-d05/README.md':'015deed747f5c19d300f4ad2ab997c105a38ab842709fb1643415d60a25d55ff',
'ci/group-draft-d05/group-draft.patch':'77e14d44af9df7aa92f0ba8bec5a621d1687769e6f6ce6fdb1712eca95b3e1a5',
'ci/group-draft-d05/test_policy.py':'0b367d827f93ad0da2ad909b3151026a338efd57f0e23baf4044e8e83be9e2df',
'ci/receipt/verify.py':'3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1',
'ci/test_d09_original_gate.py':'b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8',
}
CASE="DuoReaderUITests/D05CategoryDraftUITests/testPhoneCategoryDraftValidationAndConfirmation"
GENERATED="00eb1522243cd09c6a4514cc29e2c87a9967e45d23dac7c7e0bc382356253905"
RECORDER="e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02"
DECODER="0057f0baa7a1cb94aea91c96097bd8154ce2370f0888b211b91f0bcbbd326c46"
EXPECTED_PIN_COUNT=37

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
    frozen=((FROZEN,TREE),(UI_FREEZE,UI_TREE),(GROUP_FREEZE,GROUP_TREE),(NATIVE,NATIVE_TREE))
    for ref,tree_hash in frozen:
        need(git("show","-s","--format=%T",ref).decode().strip()==tree_hash,"D05 frozen tree drift")
        git("merge-base","--is-ancestor",ref,parent)
    git("merge-base","--is-ancestor",BASE,parent)
    need(git("ls-tree",BASE,"--",*SCOPE)==git("ls-tree",parent,"--",*SCOPE),"formal source tree drift")
    for p,h in PINS.items():need(sha(blob(parent,p))==h and sha(blob(FROZEN,p))==h,"D05 frozen input drift "+p)
    trees={}
    for folder,ref in ((DIR,FROZEN),(UI,UI_FREEZE),(GROUP,GROUP_FREEZE)):
        rows=git("ls-tree","-r",parent,"--",folder)
        need(rows==git("ls-tree","-r",ref,"--",folder),"D05 exact source/support folder drift "+folder)
        names={line.split("\t",1)[1] for line in rows.decode().splitlines()}
        need(names=={p for p in PINS if p.startswith(folder+"/")} and all(line.startswith(b"100644 blob ") for line in rows.splitlines()),"exact D05 folder inventory/modes")
        for p in names:need(sha(blob(ref,p))==PINS[p],"original frozen D05 file drift "+p)
        trees[folder]=rows
    cap=module(blob(parent,DIR+"/capture.py"),"reviewed_d05",DIR+"/capture.py")
    need(cap.CASE==CASE and cap.GENERATED==GENERATED and cap.RECORDER==RECORDER and cap.DECODER==DECODER and cap.CLIPS==("01-invalid-cancel","02-confirm-duplicate") and cap.EXPERIMENT=="D05-category-draft-ordinary-phone-v1","exact D05 case and original source")
    pins=dict(PINS)
    for p,h in cap.PINS.items():
        need(sha(blob(parent,p))==h and sha(blob(FROZEN,p))==h and (p not in pins or pins[p]==h),"overlap or native pin drift "+p)
        pins[p]=h
    own=git("ls-tree",parent+":"+OWN).decode().splitlines()
    names=("README.md","generate.py","test_generate.py")
    need(len(own)==len(names) and all(row.startswith("100644 blob ") for row in own) and sorted(row.split("\t",1)[1] for row in own)==list(names),"exact outer generator support tree")
    need(blob(parent,OWN+"/generate.py")==Path(__file__).read_bytes(),"exact committed outer generator")
    for n in names:pins[OWN+"/"+n]=sha(blob(parent,OWN+"/"+n))
    trees[OWN]=git("ls-tree","-r",parent,"--",OWN)
    need(len(pins)==EXPECTED_PIN_COUNT,"exact D05 total transitive input scope")
    values={ref:int(git("rev-list","--count",ref+".."+parent)) for ref in (BASE,FROZEN,UI_FREEZE,GROUP_FREEZE,NATIVE)}
    depth=next((n for n in (128,256) if max(values.values())+2+8<=n),None);need(depth is not None,"bounded ancestry depth insufficient")
    t=blob(NATIVE,TEMPLATE).decode()
    need(sha(t.encode())==TEMPLATE_SHA,"reviewed native template drift")
    t=replace(t,"name: A03 actual RTL phone geometry with exact precompiled HEVC decoder","name: "+TITLE)
    t=replace(t,TEMPLATE,NEW,3)
    t=replace(t,TEMPLATE_PARENT,parent,3)
    t=replace(t,"--depth=256","--depth="+str(depth))
    t=replace(t,"Verify actual A03 unscaled RTL phone geometry with precompiled HEVC decoder [duo-a03-phone-decoder-preflight]",MESSAGE)
    t=t.replace("a03-geo-transfer","d05-category-transfer").replace("a03-geo-failed","d05-category-failed").replace("$RUNNER_TEMP/a03-geo.","$RUNNER_TEMP/d05-category.")
    t=replace(t,"name: a03-geo-phone-preflight-"+"$"+"{{ github.run_id }}","name: d05-category-phone-v2-"+"$"+"{{ github.run_id }}")
    start='          for ancestor in '
    end='          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n'
    need(t.count(start)==t.count(end)==1,"native preflight template boundary")
    before,tail=t.split(start,1);_,after=tail.split(end,1)
    block=["# BEGIN PINNED BASELINE ANCESTRY"]
    for r,n in values.items():
        block.extend([f"git cat-file -e {r}^{{commit}}",f"git merge-base --is-ancestor {r} HEAD",f'test "$(git rev-list --count {r}..HEAD)" = "{n+1}"'])
    block+=["# END PINNED BASELINE ANCESTRY",*[f'test "$(git rev-parse {ref}^{{tree}})" = "{tree}"' for ref,tree in frozen],
            "git diff --quiet "+BASE+" HEAD -- "+" ".join(SCOPE),
            "cat > ../inputs <<'INPUTS'"]
    block += [f"{h}  {p}" for p,h in sorted(pins.items())]
    block += ["INPUTS","shasum -a 256 -c ../inputs","cat > ../d05-trees <<'D05_TREES'"]
    block += git("ls-tree",parent,"--",*SCOPE,*trees).decode().splitlines()
    block += ["D05_TREES","git ls-tree HEAD -- "+" ".join((*SCOPE,*trees))+" | cmp - ../d05-trees",
              'test -z "$(find '+" ".join(sorted(pins))+' -type l -print)"',
              "python3 -I -B - 3>&- <<'D05_OFFLINE'",
              "import pathlib,runpy,sys",
              "p=pathlib.Path('"+DIR+"/test_runner.py').resolve()",
              "sys.path.insert(0,str(p.parent))",
              "sys.argv=[str(p),'.','-q']",
              "runpy.run_path(str(p),run_name='__main__')",
              "D05_OFFLINE",
              'git clone -q --shared --no-checkout "$PWD" ../d05-current-prep',
              'git -C ../d05-current-prep checkout -q --detach "$GITHUB_SHA"',
              "(cd ../d05-current-prep && python3 -I -B "+DIR+"/capture.py prepare) > ../d05-source-check.log 2>&1 3>&-",
              'test "$(grep -xc \'D05_CAPTURE_EXPERIMENT D05-category-draft-ordinary-phone-v1 '+GENERATED+'\' ../d05-source-check.log)" = 1',
              'rm -rf -- ../d05-current-prep',
              "printf 'D05_V2_SOURCE_REGRESSIONS OK\\n' >&3",
              'phase=CANDIDATE','test -z "$(git status --short --untracked-files=all)"',"printf 'CANDIDATE OK\\n' >&3"]
    t=before+"".join("          "+x+"\n" for x in block)+end+after
    fallback='''          if [[ ! -d "$DEVELOPER_DIR" ]]; then
            export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer
          fi
'''
    t=replace(t,fallback,'          test -d "$DEVELOPER_DIR"\n')
    t=replace(t,'GIT_TERMINAL_PROMPT=0 python3 -I -B ci/a03-decoder-preflight-draft/preflight.py run-disposable 3>&- || result=fail','RUNNER_TEMP="$temp" GIT_TERMINAL_PROMPT=0 bash '+DIR+'/run.sh 3>&- || result=fail')
    t=replace(t,"A03_NATIVE_OUTCOME","D05_CATEGORY_NATIVE_OUTCOME")
    t=replace(t,'bash ci/a03-geometry-receipt-draft/seal.sh phone',f'bash {DIR}/seal.sh')
    need(t.count(f"bash {DIR}/run.sh 3>&- || result=fail")==1 and t.count(f"bash {DIR}/seal.sh ")==1 and "swiftc" not in t and "combined35-compile-draft" not in t and "workflow_dispatch" not in t and "secrets." not in t and "duo-d05-category-draft-phone-native-v2" in t,"native-only D05 case scope")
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
    print("D05 CATEGORY NATIVE V2",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"choose verify or output");verify(a.parent,a.verify_head);print("D05_CATEGORY_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
