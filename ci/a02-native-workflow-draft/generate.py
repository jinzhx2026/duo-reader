"""Distinct dormant A02 ordinary phone first hint lifecycle native workflow; no activation."""
import argparse,hashlib,json,re,subprocess as sp,types
from pathlib import Path
DIR="ci/a02-native-runner-draft"
UI="ci/a02-first-hint-draft"
OWN="ci/a02-native-workflow-draft"
UI_FREEZE="60809a1d722c8ac40fde4351e8fe1af5db111162"
UI_TREE="4567d0affdafec0701dbf2c38fd0c3587386112a"
FROZEN="75afccbcf3c34518a845a7911b86097cb147c7d1"
TREE="3c51ef6a57be20feabbcba241f3c4dc1b1589d6c"
NATIVE="3d093c8e209da4e3058379ac5f5c7ed16027f483"
NATIVE_TREE="4e11bdb64820af0f1f7658fb20864fb2f3c6f614"
TEMPLATE=".github/workflows/duo-a03-geometry-phone-decoder-preflight.yml"
TEMPLATE_SHA="fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95"
TEMPLATE_PARENT="8c52defc9fe7e5939d9ed5e7c628b8ac9f1e47c4"
NEW=".github/workflows/duo-a02-first-hint-phone-native.yml"
MESSAGE="Verify actual A02 ordinary phone first paper hint lifecycle [duo-a02-first-hint-phone-native]"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
TITLE="A02 actual ordinary phone first paper hint lifecycle"
PINS={
'.github/workflows/duo-a03-geometry-phone-decoder-preflight.yml':'fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95',
'ci/a02-first-hint-draft/A02FirstHintUITests.swift':'af1030e2bf3a3f96a1ed1b75a49a8e7f004f0711f3a7956efd8f23f78c6cbab0',
'ci/a02-first-hint-draft/README.md':'39012de4aec51374fb10d406200ebade7e298f0fda79d819e8bdb82bba454a47',
'ci/a02-first-hint-draft/first-hint-observer.patch':'f32bbffe1c55f9564ac133098fe44fb2950c980bd79228b1e6cdb7a598d2db03',
'ci/a02-first-hint-draft/prepare.py':'899317c157405cea0d1db08dd2d53ef62f648bc711c2b4a1654c22bc4ffdaa8d',
'ci/a02-first-hint-draft/replay.py':'61ceeae4f9f3be062aa3d9794f04ba50c09795f30ded85c4b4d54a1c34fb62c2',
'ci/a02-first-hint-draft/test_native.py':'76ff4040ccc4ece47d11da028db017a918a827acd68eb05eabbd18ef637182fe',
'ci/a02-native-runner-draft/README.md':'5016f74b474e21a2d6cd6074646e9139a345578b0e103f06778158a9430010b9',
'ci/a02-native-runner-draft/capture.py':'bbd39f118c42859c7befcdbdfd5136e7942af637f6287ae41455a933ef2c9406',
'ci/a02-native-runner-draft/observation.py':'0ecf7c999545f01b2f9d12053380f0e50f43054dc252610bad906f6edbd4d7c9',
'ci/a02-native-runner-draft/receipt.py':'097de63a312fb7057395bf5209d4cf1ab54c8c8e56a25d26df6055e3b85b9903',
'ci/a02-native-runner-draft/run.sh':'d3fa71d513b17ae55f779c5852763116579ab6e7300608f3d7be17dd51ab03cd',
'ci/a02-native-runner-draft/seal.sh':'ab48d24f3f585822403f08292be9fd78733cfda3545c39d441d649b1c43e1cab',
'ci/a02-native-runner-draft/test_runner.py':'d556de4ee83b71b4beb510355a3f1d98de04b7935eabbf331264d13e23ed8876',
'ci/a03-geometry-receipt-draft/receipt.py':'9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2',
'ci/compile_inner_ticks.py':'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4',
'ci/receipt/verify.py':'3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1',
'ci/test_d09_original_gate.py':'b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8',

}
CASE='DuoReaderUITests/A02FirstHintUITests/testPhoneFirstHintNoWarmOrColdRecurrence'
GENERATED='c754b977aa8494f75461c39510df99980f0c48fe09261e435c7cd75967c5fb75'
RECORDER='e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02'
DECODER='9fe500ccd0ffc3d270119e0ab94902ce0a78c3320d3bf208f8d16417cfce0946'
EXPECTED_PIN_COUNT=35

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
        need(git("show","-s","--format=%T",ref).decode().strip()==tree_hash,"A02 frozen tree drift")
        git("merge-base","--is-ancestor",ref,parent)
    git("merge-base","--is-ancestor",BASE,parent)
    need(git("ls-tree",BASE,"--",*SCOPE)==git("ls-tree",parent,"--",*SCOPE),"formal source tree drift")
    for p,h in PINS.items():need(sha(blob(parent,p))==h and sha(blob(FROZEN,p))==h,"A02 frozen input drift "+p)
    trees={}
    for folder,ref in ((DIR,FROZEN),(UI,UI_FREEZE)):
        rows=git("ls-tree","-r",parent,"--",folder)
        need(rows==git("ls-tree","-r",ref,"--",folder),"A02 exact source/support folder drift "+folder)
        names={line.split("\t",1)[1] for line in rows.decode().splitlines()}
        need(names=={p for p in PINS if p.startswith(folder+"/")} and all(line.startswith(b"100644 blob ") for line in rows.splitlines()),"exact A02 folder inventory/modes")
        for p in names:need(sha(blob(ref,p))==PINS[p],"original frozen A02 file drift "+p)
        trees[folder]=rows
    cap=module(blob(parent,DIR+"/capture.py"),"reviewed_a02",DIR+"/capture.py")
    need(cap.CASE==CASE and cap.GENERATED==GENERATED and cap.RECORDER==RECORDER and cap.DECODER==DECODER and cap.CLIPS==("01-first-paper","02-warm-paper","03-cold-paper") and cap.EXPERIMENT=="A02-first-hint-ordinary-phone-v1","exact A02 case and original source")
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
    need(len(pins)==EXPECTED_PIN_COUNT,"exact A02 total transitive input scope")
    values={ref:int(git("rev-list","--count",ref+".."+parent)) for ref in (BASE,FROZEN,UI_FREEZE,NATIVE)}
    depth=next((n for n in (128,256) if max(values.values())+2+8<=n),None);need(depth is not None,"bounded ancestry depth insufficient")
    t=blob(NATIVE,TEMPLATE).decode()
    need(sha(t.encode())==TEMPLATE_SHA,"reviewed native template drift")
    t=replace(t,"name: A03 actual RTL phone geometry with exact precompiled HEVC decoder","name: "+TITLE)
    t=replace(t,TEMPLATE,NEW,3)
    t=replace(t,TEMPLATE_PARENT,parent,3)
    t=replace(t,"--depth=256","--depth="+str(depth))
    t=replace(t,"Verify actual A03 unscaled RTL phone geometry with precompiled HEVC decoder [duo-a03-phone-decoder-preflight]",MESSAGE)
    t=t.replace("a03-geo-transfer","a02-first-hint-transfer").replace("a03-geo-failed","a02-first-hint-failed").replace("$RUNNER_TEMP/a03-geo.","$RUNNER_TEMP/a02-first-hint.")
    t=replace(t,"name: a03-geo-phone-preflight-"+"$"+"{{ github.run_id }}","name: a02-first-hint-phone-"+"$"+"{{ github.run_id }}")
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
    block += ["INPUTS","shasum -a 256 -c ../inputs","cat > ../a02-trees <<'A02_TREES'"]
    block += git("ls-tree",parent,"--",*SCOPE,*trees).decode().splitlines()
    block += ["A02_TREES","git ls-tree HEAD -- "+" ".join((*SCOPE,*trees))+" | cmp - ../a02-trees",
              'test -z "$(find '+" ".join(sorted(pins))+' -type l -print)"',
              "python3 -I -B - 3>&- <<'A02_OFFLINE'",
              "import pathlib,runpy,sys",
              "p=pathlib.Path('"+DIR+"/test_runner.py').resolve()",
              "sys.path.insert(0,str(p.parent))",
              "sys.argv=[str(p),'.','-q']",
              "runpy.run_path(str(p),run_name='__main__')",
              "A02_OFFLINE",
              'git clone -q --shared --no-checkout "$PWD" ../a02-current-prep',
              'git -C ../a02-current-prep checkout -q --detach "$GITHUB_SHA"',
              "(cd ../a02-current-prep && python3 -I -B "+DIR+"/capture.py prepare) > ../a02-source-check.log 2>&1 3>&-",
              'test "$(grep -xc \'A02_CAPTURE_EXPERIMENT A02-first-hint-ordinary-phone-v1 '+GENERATED+'\' ../a02-source-check.log)" = 1',
              'rm -rf -- ../a02-current-prep',
              "printf 'A02_FIRST_HINT_SOURCE_REGRESSIONS OK\\n' >&3",
              'phase=CANDIDATE','test -z "$(git status --short --untracked-files=all)"',"printf 'CANDIDATE OK\\n' >&3"]
    t=before+"".join("          "+x+"\n" for x in block)+end+after
    fallback='''          if [[ ! -d "$DEVELOPER_DIR" ]]; then
            export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer
          fi
'''
    t=replace(t,fallback,'          test -d "$DEVELOPER_DIR"\n')
    t=replace(t,'GIT_TERMINAL_PROMPT=0 python3 -I -B ci/a03-decoder-preflight-draft/preflight.py run-disposable 3>&- || result=fail','RUNNER_TEMP="$temp" GIT_TERMINAL_PROMPT=0 bash '+DIR+'/run.sh 3>&- || result=fail')
    t=replace(t,"A03_NATIVE_OUTCOME","A02_FIRST_HINT_NATIVE_OUTCOME")
    t=replace(t,'bash ci/a03-geometry-receipt-draft/seal.sh phone',f'bash {DIR}/seal.sh')
    need(t.count(f"bash {DIR}/run.sh 3>&- || result=fail")==1 and t.count(f"bash {DIR}/seal.sh ")==1 and "swiftc" not in t and "combined35-compile-draft" not in t and "workflow_dispatch" not in t and "secrets." not in t and "duo-a02-first-hint-phone-native" in t,"native-only A02 case scope")
    need(t.count("actions/upload-artifact@")==1 and t.count("path: ${{ runner.temp }}/a02-first-hint-transfer/object.age")==1 and "duo-d09-root-273" in t and "cancel-in-progress: false" in t,"ciphertext-only serial native scope")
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
    print("A02 FIRST HINT NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"choose verify or output");verify(a.parent,a.verify_head);print("A02_FIRST_HINT_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
