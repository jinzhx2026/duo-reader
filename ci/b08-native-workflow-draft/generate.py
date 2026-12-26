"""Distinct dormant B08 ordinary phone passive feedback native workflow; no activation."""
import argparse,hashlib,json,re,subprocess as sp,types
from pathlib import Path
DIR="ci/b08-native-runner-draft"
UI="ci/b08-native-ui-draft"
GROUP="ci/paper-haptic-draft"
OWN="ci/b08-native-workflow-draft"
UI_FREEZE="2b414e87acb97a9c6ead1bd21382a58d61ad01d2"
UI_TREE="893e2bb9e4ece3b071ab43a07b7d434b020b3781"
GROUP_FREEZE="c63cbc9770fdc88a9368a775a24d232af0b70304"
GROUP_TREE="2fb0270ab7d14b7706d8a419a0922486b0b107e7"
FROZEN="92a5cc2257dfb3f961ef26aa3b45509b243d1e57"
TREE="679d4f1fc31b8c6e65b81a1942c2cec4ad814385"
NATIVE="3d093c8e209da4e3058379ac5f5c7ed16027f483"
NATIVE_TREE="4e11bdb64820af0f1f7658fb20864fb2f3c6f614"
TEMPLATE=".github/workflows/duo-a03-geometry-phone-decoder-preflight.yml"
TEMPLATE_SHA="fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95"
TEMPLATE_PARENT="8c52defc9fe7e5939d9ed5e7c628b8ac9f1e47c4"
NEW=".github/workflows/duo-b08-paper-landing-feedback-phone-native.yml"
MESSAGE="Verify actual B08 ordinary phone paper landing feedback intent and quiet [duo-b08-paper-landing-feedback-phone-native]"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
TITLE="B08 actual ordinary phone paper landing feedback intent and quiet"
PINS={
'.github/workflows/duo-a03-geometry-phone-decoder-preflight.yml':'fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95',
'ci/a03-geometry-receipt-draft/receipt.py':'9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2',
'ci/b08-native-runner-draft/README.md':'38429283a6ebf7880acaca1dda2488fadc73f6e701783898235260495c81e367',
'ci/b08-native-runner-draft/capture.py':'c873c7096945f7c372603e44d80fc9227ad130ad6db4fbcf8f04cd3a641a1645',
'ci/b08-native-runner-draft/observation.py':'bd771d49014bfe19475aa4f5b6d087fc027da3d91efa3929e7a90b3c8c60b070',
'ci/b08-native-runner-draft/receipt.py':'fc2706dd6a8681c5f26f54fbdee9f3bf38c19ab163a0c3098a83eff342af6949',
'ci/b08-native-runner-draft/run.sh':'ac5ba14dab333e36638fb680cebd9386e6159e2f4ec65202deab1e82049c6e8c',
'ci/b08-native-runner-draft/seal.sh':'b4cc75d37e32b596d93fb8c3a328c45486f40d26503389b2a6bd928f5209b777',
'ci/b08-native-runner-draft/test_runner.py':'478b744968949978243dfec204143e7ffa5123abd1ebfffaebc5b8e0b5abed6e',
'ci/b08-native-ui-draft/B08LandingImpactUITests.swift':'73d92352094a5702183411cacd55942df2a83cd5deebac60716e4e803b0a223f',
'ci/b08-native-ui-draft/README.md':'ed9d5254a3cd6fed88c2e602038c626b6689b1b46815cf9e3dcd77ac39fc9ecc',
'ci/b08-native-ui-draft/impact-observer.patch':'54c15b494d555b04f62300959de75e9ffd6671ccd70b0c1301efd9aa3a0ba337',
'ci/b08-native-ui-draft/prepare.py':'cc4e633698e13049b36b64a4c30e3a75b0ed9f0b2dadc0078b306b291f82a011',
'ci/b08-native-ui-draft/replay.py':'aa35e33d650a37f4dd5715e881ce0105e9bbc588c92456611af7667de7943fa7',
'ci/b08-native-ui-draft/test_native.py':'4048e4a4802cbcc352da145b91cb7c7eea745029bae0e3deae157c77ec766cfb',
'ci/compile_inner_ticks.py':'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4',
'ci/paper-haptic-draft/PaperHapticChecks.swift':'5fbf15e5259566e721c6c493f208f20f56ac577a9f0e6ab62346b9417e4adb02',
'ci/paper-haptic-draft/README.md':'1b425f5db82e2f0d7545431fead07b8a16cfcb2ff7f057a120050cdd88f97669',
'ci/paper-haptic-draft/b08-paper-impact.patch':'012f1dc73f39c714562c3764c2cec691a9f9e1eb32195b92109c0ad446fa4c5a',
'ci/paper-haptic-draft/test_haptic.py':'c1a15dc853a516e76ce5dfd3b7822bb544b36591f8d8fe008459580f61dddc8f',
'ci/receipt/verify.py':'3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1',
'ci/test_d09_original_gate.py':'b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8',
}
CASE='DuoReaderUITests/B08LandingImpactUITests/testPhonePaperLandingRequestIntentAndQuiet'
GENERATED='f99916d408d05f9a2fcfaf0bb882b2b0791457b90ec8114abbb446c2a41588c1'
RECORDER='e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02'
DECODER='eea8cc260e3feb443455ef22b554542b247a5393dfbd73d68644241c6d6ba2ce'
EXPECTED_PIN_COUNT=39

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
        need(git("show","-s","--format=%T",ref).decode().strip()==tree_hash,"B08 frozen tree drift")
        git("merge-base","--is-ancestor",ref,parent)
    git("merge-base","--is-ancestor",BASE,parent)
    need(git("ls-tree",BASE,"--",*SCOPE)==git("ls-tree",parent,"--",*SCOPE),"formal source tree drift")
    for p,h in PINS.items():need(sha(blob(parent,p))==h and sha(blob(FROZEN,p))==h,"B08 frozen input drift "+p)
    trees={}
    for folder,ref in ((DIR,FROZEN),(UI,UI_FREEZE),(GROUP,GROUP_FREEZE)):
        rows=git("ls-tree","-r",parent,"--",folder)
        need(rows==git("ls-tree","-r",ref,"--",folder),"B08 exact source/support folder drift "+folder)
        names={line.split("\t",1)[1] for line in rows.decode().splitlines()}
        need(names=={p for p in PINS if p.startswith(folder+"/")} and all(line.startswith(b"100644 blob ") for line in rows.splitlines()),"exact B08 folder inventory/modes")
        for p in names:need(sha(blob(ref,p))==PINS[p],"original frozen B08 file drift "+p)
        trees[folder]=rows
    cap=module(blob(parent,DIR+"/capture.py"),"reviewed_b08",DIR+"/capture.py")
    need(cap.CASE==CASE and cap.GENERATED==GENERATED and cap.RECORDER==RECORDER and cap.DECODER==DECODER and cap.CLIPS==("01-normal-turns","02-quiet-turn") and cap.EXPERIMENT=="B08-paper-feedback-ordinary-phone-v1","exact B08 case and original source")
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
    need(len(pins)==EXPECTED_PIN_COUNT,"exact B08 total transitive input scope")
    values={ref:int(git("rev-list","--count",ref+".."+parent)) for ref in (BASE,FROZEN,UI_FREEZE,GROUP_FREEZE,NATIVE)}
    depth=next((n for n in (128,256) if max(values.values())+2+8<=n),None);need(depth is not None,"bounded ancestry depth insufficient")
    t=blob(NATIVE,TEMPLATE).decode()
    need(sha(t.encode())==TEMPLATE_SHA,"reviewed native template drift")
    t=replace(t,"name: A03 actual RTL phone geometry with exact precompiled HEVC decoder","name: "+TITLE)
    t=replace(t,TEMPLATE,NEW,3)
    t=replace(t,TEMPLATE_PARENT,parent,3)
    t=replace(t,"--depth=256","--depth="+str(depth))
    t=replace(t,"Verify actual A03 unscaled RTL phone geometry with precompiled HEVC decoder [duo-a03-phone-decoder-preflight]",MESSAGE)
    t=t.replace("a03-geo-transfer","b08-feedback-transfer").replace("a03-geo-failed","b08-feedback-failed").replace("$RUNNER_TEMP/a03-geo.","$RUNNER_TEMP/b08-feedback.")
    t=replace(t,"name: a03-geo-phone-preflight-"+"$"+"{{ github.run_id }}","name: b08-feedback-phone-"+"$"+"{{ github.run_id }}")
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
    block += ["INPUTS","shasum -a 256 -c ../inputs","cat > ../b08-trees <<'B08_TREES'"]
    block += git("ls-tree",parent,"--",*SCOPE,*trees).decode().splitlines()
    block += ["B08_TREES","git ls-tree HEAD -- "+" ".join((*SCOPE,*trees))+" | cmp - ../b08-trees",
              'test -z "$(find '+" ".join(sorted(pins))+' -type l -print)"',
              "python3 -I -B - 3>&- <<'B08_OFFLINE'",
              "import pathlib,runpy,sys",
              "p=pathlib.Path('"+DIR+"/test_runner.py').resolve()",
              "sys.path.insert(0,str(p.parent))",
              "sys.argv=[str(p),'.','-q']",
              "runpy.run_path(str(p),run_name='__main__')",
              "B08_OFFLINE",
              'git clone -q --shared --no-checkout "$PWD" ../b08-current-prep',
              'git -C ../b08-current-prep checkout -q --detach "$GITHUB_SHA"',
              "(cd ../b08-current-prep && python3 -I -B "+DIR+"/capture.py prepare) > ../b08-source-check.log 2>&1 3>&-",
              'test "$(grep -xc \'B08_CAPTURE_EXPERIMENT B08-paper-feedback-ordinary-phone-v1 '+GENERATED+'\' ../b08-source-check.log)" = 1',
              'rm -rf -- ../b08-current-prep',
              "printf 'B08_FEEDBACK_SOURCE_REGRESSIONS OK\\n' >&3",
              'phase=CANDIDATE','test -z "$(git status --short --untracked-files=all)"',"printf 'CANDIDATE OK\\n' >&3"]
    t=before+"".join("          "+x+"\n" for x in block)+end+after
    fallback='''          if [[ ! -d "$DEVELOPER_DIR" ]]; then
            export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer
          fi
'''
    t=replace(t,fallback,'          test -d "$DEVELOPER_DIR"\n')
    t=replace(t,'GIT_TERMINAL_PROMPT=0 python3 -I -B ci/a03-decoder-preflight-draft/preflight.py run-disposable 3>&- || result=fail','RUNNER_TEMP="$temp" GIT_TERMINAL_PROMPT=0 bash '+DIR+'/run.sh 3>&- || result=fail')
    t=replace(t,"A03_NATIVE_OUTCOME","B08_FEEDBACK_NATIVE_OUTCOME")
    t=replace(t,'bash ci/a03-geometry-receipt-draft/seal.sh phone',f'bash {DIR}/seal.sh')
    need(t.count(f"bash {DIR}/run.sh 3>&- || result=fail")==1 and t.count(f"bash {DIR}/seal.sh ")==1 and "swiftc" not in t and "combined35-compile-draft" not in t and "workflow_dispatch" not in t and "secrets." not in t and "duo-b08-paper-landing-feedback-phone-native" in t,"native-only B08 case scope")
    need(t.count("actions/upload-artifact@")==1 and t.count("path: ${{ runner.temp }}/b08-feedback-transfer/object.age")==1 and "duo-d09-root-273" in t and "cancel-in-progress: false" in t,"ciphertext-only serial native scope")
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
    print("B08 FEEDBACK NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"choose verify or output");verify(a.parent,a.verify_head);print("B08_FEEDBACK_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
