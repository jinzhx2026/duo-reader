"""Distinct dormant A01 ordinary phone standard paper portrait and landscape native workflow; no activation."""
import argparse,hashlib,json,re,subprocess as sp,types
from pathlib import Path
DIR="ci/a01-native-runner-draft"
UI="ci/a01-standard-paper-draft"
OWN="ci/a01-native-workflow-draft"
UI_FREEZE="078d29d84bf12ff9511c70002a9b97445f40bdc9"
UI_TREE="5b63ef15bb3cc5f2c0db96dd075bf59ef0534551"
FROZEN="e8dfde6bf21f73a98031a93ffd0305e3948d333e"
TREE="2c81bd0dd16f766dd4d657b9d32929017b3bf1a9"
NATIVE="3d093c8e209da4e3058379ac5f5c7ed16027f483"
NATIVE_TREE="4e11bdb64820af0f1f7658fb20864fb2f3c6f614"
TEMPLATE=".github/workflows/duo-a03-geometry-phone-decoder-preflight.yml"
TEMPLATE_SHA="fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95"
TEMPLATE_PARENT="8c52defc9fe7e5939d9ed5e7c628b8ac9f1e47c4"
NEW=".github/workflows/duo-a01-standard-paper-phone-native.yml"
MESSAGE="Verify actual A01 ordinary phone standard paper portrait and landscape [duo-a01-standard-paper-phone-native]"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
TITLE="A01 actual ordinary phone standard paper portrait and landscape"
PINS={
'.github/workflows/duo-a03-geometry-phone-decoder-preflight.yml':'fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95',
'ci/a01-native-runner-draft/README.md':'bc2e29a4e4ac4647e7bc0e396398169be2126fe07cfa1d1c1f3c59444e424ce1',
'ci/a01-native-runner-draft/capture.py':'5a31ee2e9061fa4b804217efa457d64f80cf2317a8f0c37abedd6fd80167c282',
'ci/a01-native-runner-draft/fixture.py':'dfb18c425d252970b85728dffad7b02ca58f37b060417ecbe9d5b663ee9e584c',
'ci/a01-native-runner-draft/observation.py':'07c195ba859c586b0a1bb05596f9ac577b8fe8e1c35f9bfc5536854807d19efe',
'ci/a01-native-runner-draft/orientation.py':'051f7e49bd8408e1f5516f422c563e384d0bb1a4a0f9e0e3d7ebe679ac42ab7c',
'ci/a01-native-runner-draft/receipt.py':'5289535af09fe8fcca5e3d1fef55ab85ee78e97003662069ab2f1243e995ba9a',
'ci/a01-native-runner-draft/run.sh':'23abf0d3ca38a135192bec6a76671936651e434a7f05346eefda2f86f7d85e14',
'ci/a01-native-runner-draft/seal.sh':'4f5f1073cf20bd1d6c0aa22ac903202004319353f5d07d051c8c048dc71f201c',
'ci/a01-native-runner-draft/test_runner.py':'a332df4dd2daf4d02a91781f4863e8b991887d31dab0e17f4fe2b5cd078b6384',
'ci/a01-standard-paper-draft/A01GeometryAudit.swift':'8b0d2c1223e0d0ec81f756d7b37e26ed94d57187491fc1f7c0decb1faf719c15',
'ci/a01-standard-paper-draft/A01StandardPaperUITests.swift':'80882326530960d72a88fae3025cfd5b0c69bfeb9dc5c545e01737c82b3520d0',
'ci/a01-standard-paper-draft/README.md':'9ae9f90f2d6cfb075b236f4c8d8ec7dfc09a16f40adbd5a3b6a8b84bd276b95b',
'ci/a01-standard-paper-draft/geometry-observer.patch':'3999b25fce5652d5e0b72085c66df4f5641a3a39001dfaf0cc9f1e61a74d992a',
'ci/a01-standard-paper-draft/prepare.py':'ce99d9130f9e0bd235a74e734e315dd50a261ed940fcbc7658164ab903ad9fc5',
'ci/a01-standard-paper-draft/replay.py':'97aea048d21a8c7569c1969a1709d6747e79d4520bd1fd9e9360dce8736e23b5',
'ci/a01-standard-paper-draft/test_native.py':'85baed1ceeff549140d2faafbe1f76808738ee445d157d9546d06885192943ce',
'ci/a03-geometry-receipt-draft/receipt.py':'9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2',
'ci/compile_inner_ticks.py':'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4',
'ci/receipt/verify.py':'3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1',
'ci/test_d09_original_gate.py':'b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8',

}
CASE='DuoReaderUITests/A01StandardPaperUITests/testPhoneStandardViewportThreePaperModes'
GENERATED='759a115430eda4aadfa05a517886c7714bfd82ee701bff0735366287b6c67f26'
RECORDER='e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02'
DECODER='72cb3be663074f9067a006905ff3cf31e6d1a6220f1796d729166122c7028511'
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
    frozen=((FROZEN,TREE),(UI_FREEZE,UI_TREE),(NATIVE,NATIVE_TREE))
    for ref,tree_hash in frozen:
        need(git("show","-s","--format=%T",ref).decode().strip()==tree_hash,"A01 frozen tree drift")
        git("merge-base","--is-ancestor",ref,parent)
    git("merge-base","--is-ancestor",BASE,parent)
    need(git("ls-tree",BASE,"--",*SCOPE)==git("ls-tree",parent,"--",*SCOPE),"formal source tree drift")
    for p,h in PINS.items():need(sha(blob(parent,p))==h and sha(blob(FROZEN,p))==h,"A01 frozen input drift "+p)
    trees={}
    for folder,ref in ((DIR,FROZEN),(UI,UI_FREEZE)):
        rows=git("ls-tree","-r",parent,"--",folder)
        need(rows==git("ls-tree","-r",ref,"--",folder),"A01 exact source/support folder drift "+folder)
        names={line.split("\t",1)[1] for line in rows.decode().splitlines()}
        need(names=={p for p in PINS if p.startswith(folder+"/")} and all(line.startswith(b"100644 blob ") for line in rows.splitlines()),"exact A01 folder inventory/modes")
        for p in names:need(sha(blob(ref,p))==PINS[p],"original frozen A01 file drift "+p)
        trees[folder]=rows
    cap=module(blob(parent,DIR+"/capture.py"),"reviewed_a01",DIR+"/capture.py")
    need(cap.CASE==CASE and cap.GENERATED==GENERATED and cap.RECORDER==RECORDER and cap.DECODER==DECODER and cap.CLIPS==("01-fixed-portrait","02-fixed-landscape","03-flow-landscape","04-flow-portrait","05-owned-portrait","06-owned-landscape") and cap.EXPERIMENT=="A01-standard-paper-ordinary-phone-v1","exact A01 case and original source")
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
    need(len(pins)==EXPECTED_PIN_COUNT,"exact A01 total transitive input scope")
    values={ref:int(git("rev-list","--count",ref+".."+parent)) for ref in (BASE,FROZEN,UI_FREEZE,NATIVE)}
    depth=next((n for n in (128,256) if max(values.values())+2+8<=n),None);need(depth is not None,"bounded ancestry depth insufficient")
    t=blob(NATIVE,TEMPLATE).decode()
    need(sha(t.encode())==TEMPLATE_SHA,"reviewed native template drift")
    t=replace(t,"name: A03 actual RTL phone geometry with exact precompiled HEVC decoder","name: "+TITLE)
    t=replace(t,TEMPLATE,NEW,3)
    t=replace(t,TEMPLATE_PARENT,parent,3)
    t=replace(t,"--depth=256","--depth="+str(depth))
    t=replace(t,"Verify actual A03 unscaled RTL phone geometry with precompiled HEVC decoder [duo-a03-phone-decoder-preflight]",MESSAGE)
    t=t.replace("a03-geo-transfer","a01-standard-paper-transfer").replace("a03-geo-failed","a01-standard-paper-failed").replace("$RUNNER_TEMP/a03-geo.","$RUNNER_TEMP/a01-standard-paper.")
    t=replace(t,"name: a03-geo-phone-preflight-"+"$"+"{{ github.run_id }}","name: a01-standard-paper-phone-"+"$"+"{{ github.run_id }}")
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
    block += ["INPUTS","shasum -a 256 -c ../inputs","cat > ../a01-trees <<'A01_TREES'"]
    block += git("ls-tree",parent,"--",*SCOPE,*trees).decode().splitlines()
    block += ["A01_TREES","git ls-tree HEAD -- "+" ".join((*SCOPE,*trees))+" | cmp - ../a01-trees",
              'test -z "$(find '+" ".join(sorted(pins))+' -type l -print)"',
              "python3 -I -B - 3>&- <<'A01_OFFLINE'",
              "import pathlib,runpy,sys",
              "p=pathlib.Path('"+DIR+"/test_runner.py').resolve()",
              "sys.path.insert(0,str(p.parent))",
              "sys.argv=[str(p),'.','-q']",
              "runpy.run_path(str(p),run_name='__main__')",
              "A01_OFFLINE",
              'git clone -q --shared --no-checkout "$PWD" ../a01-current-prep',
              'git -C ../a01-current-prep checkout -q --detach "$GITHUB_SHA"',
              "(cd ../a01-current-prep && python3 -I -B "+DIR+"/capture.py prepare) > ../a01-source-check.log 2>&1 3>&-",
              'test "$(grep -xc \'A01_CAPTURE_EXPERIMENT A01-standard-paper-ordinary-phone-v1 '+GENERATED+'\' ../a01-source-check.log)" = 1',
              "(cd ../a01-current-prep && python3 -I -B "+DIR+"/capture.py fixture) > ../a01-fixture-check.log 2>&1 3>&-",
              'test "$(grep -c \'A01_FIXTURE_INPUT \' ../a01-fixture-check.log)" = 1',
              'rm -rf -- ../a01-current-prep',
              "printf 'A01_STANDARD_PAPER_SOURCE_REGRESSIONS OK\\n' >&3",
              'phase=CANDIDATE','test -z "$(git status --short --untracked-files=all)"',"printf 'CANDIDATE OK\\n' >&3"]
    t=before+"".join("          "+x+"\n" for x in block)+end+after
    fallback='''          if [[ ! -d "$DEVELOPER_DIR" ]]; then
            export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer
          fi
'''
    t=replace(t,fallback,'          test -d "$DEVELOPER_DIR"\n')
    t=replace(t,'GIT_TERMINAL_PROMPT=0 python3 -I -B ci/a03-decoder-preflight-draft/preflight.py run-disposable 3>&- || result=fail','RUNNER_TEMP="$temp" GIT_TERMINAL_PROMPT=0 bash '+DIR+'/run.sh 3>&- || result=fail')
    t=replace(t,"A03_NATIVE_OUTCOME","A01_STANDARD_PAPER_NATIVE_OUTCOME")
    t=replace(t,'bash ci/a03-geometry-receipt-draft/seal.sh phone',f'bash {DIR}/seal.sh')
    need(t.count(f"bash {DIR}/run.sh 3>&- || result=fail")==1 and t.count(f"bash {DIR}/seal.sh ")==1 and "swiftc" not in t and "combined35-compile-draft" not in t and "workflow_dispatch" not in t and "secrets." not in t and "duo-a01-standard-paper-phone-native" in t,"native-only A01 case scope")
    need(t.count("actions/upload-artifact@")==1 and t.count("path: ${{ runner.temp }}/a01-standard-paper-transfer/object.age")==1 and "duo-d09-root-273" in t and "cancel-in-progress: false" in t,"ciphertext-only serial native scope")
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
    print("A01 STANDARD PAPER NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"choose verify or output");verify(a.parent,a.verify_head);print("A01_STANDARD_PAPER_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
