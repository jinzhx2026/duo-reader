"""Distinct dormant A07 V2 exact native workflow; no activation."""
import argparse,hashlib,re,subprocess as sp,types
from pathlib import Path
DIR="ci/a07-progress-native-v2-draft"
OLDGEN="ci/a07-progress-native-workflow-draft/generate.py"
OLDGEN_SHA="58981c62de1b2aafb68a5846fd2a6b666bcf77e0bcd14fb02ff25b1018d209e7"
FREEZE="2fe3a6ebcc1a4fbdd72115a863decbc7c953e539";TREE="54d769ba6262cebcee095241f3ed476e648883b1"
ACTUAL_TEMPLATE=".github/workflows/duo-a03-geometry-phone-rtl-logical-offset-rebind.yml"
ACTUAL_REF="26a01e2faa2836e9228d44a634b0fdc85d7fb3b9"
ACTUAL_SHA="ab241d574fd18a923c7363f2a54e7c97e0a9c18bbf83dd870ad019da4e7827a6"
TEST_BASE="b749cbf91eeeaddb86730a9c446d1c3dae4d20ff"
NEW=".github/workflows/duo-a07-progress-orientation-native-v2.yml"
MESSAGE="Verify actual A07 phone progress orientation cancellation and reopen V2 [duo-a07-progress-orientation-native-v2]"
PINS={
OLDGEN:OLDGEN_SHA,ACTUAL_TEMPLATE:ACTUAL_SHA,
DIR+"/README.md":"df202e17a567b9a5ac1e79a2b9e3d666390c3ad56bfa815c38233e1200415ffd",
DIR+"/a07.py":"d95c67f53904a5fc6b3ec042ab5fa410600f8587dd11615f1d318f62c5e5e860",
DIR+"/receipt.py":"cf234e16f71a9f8ae67b2075596f57be28f6daf7be23a22b1ca62ddb873351f1",
DIR+"/run.sh":"573f40d8331d2622f27ec3026a5e99b4b458abe84d60215616173c83a9e3b189",
DIR+"/seal.sh":"6f604ebd6b93e30eb345d32549c62426fcc3b7b25d027ad6471613ae9deeb6f4",
DIR+"/test_a07.py":"3c716537e2f5833f79ce9fbf7730e301be242b6170ae6b6486bfcf580ce58934",
"ci/strict-swift-filelist-draft/filelist.py":"920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d"}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def blob(ref,p):
    row=git("ls-tree","-z",ref,"--",p)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",row) is not None,"unsafe input "+p)
    return git("show",ref+":"+p)
def once(s,a,b):
    need(s.count(a)==1,"exact old workflow drift "+a[:60]);return s.replace(a,b)
def block(s,a,b,body):
    need(s.count(a)==s.count(b)==1,"exact old block")
    i=s.index(a)+len(a);j=s.index(b,i);return s[:i]+body+s[j:]
def module(raw,name,path):
    m=types.ModuleType(name);m.__file__=path;exec(compile(raw,path,"exec"),m.__dict__);return m
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(not git("ls-tree",parent,"--",NEW),"new workflow already exists")
    need(git("rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"V2 frozen tree")
    for r in (FREEZE,TEST_BASE,ACTUAL_REF):git("merge-base","--is-ancestor",r,parent)
    for p,h in PINS.items():need(sha(blob(parent,p))==sha(blob(FREEZE,p))==h,"frozen V2 input drift "+p)
    need(git("ls-tree","-r",parent,"--",DIR)==git("ls-tree","-r",FREEZE,"--",DIR),"exact V2 package tree")
    old=module(blob(parent,OLDGEN),"reviewed_a07_v1_generator",OLDGEN)
    old.NEW=NEW;old.MESSAGE=MESSAGE;old.TITLE="A07 actual phone progress orientation cancellation and reopen V2"
    t,pins,values=old.render(parent)
    need(len(pins)==134,"exact previous A07 transitive pins")
    a=module(blob(parent,DIR+"/a07.py"),"reviewed_a07_v2",DIR+"/a07.py")
    need(a.CASE=="DuoReaderUITests/ProgressRotationTests/testRealPhoneScrubRotationCancelConfirmAndReopen" and a.GENERATED=="842c128b42a6967b5401158b058ca49112e529f9de0b22439e2101ed636c1aa9" and a.FINAL_MAP=="8297fbe093866984bd12f96c6794d5726e82e2f1ad7e0cf604cc7254e9765e06" and a.EXPERIMENT=="actual-a07-progress-orientation-v2","exact source/case V2")
    for p,h in {**PINS,**a.PINS}.items():
        need(sha(blob(parent,p))==sha(blob(FREEZE,p))==h and (p not in pins or pins[p]==h),"V2 transitive input "+p);pins[p]=h
    for r in (FREEZE,TEST_BASE,ACTUAL_REF):values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=256,"bounded depth256 insufficient")
    ancestry="\n"+"".join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"\n' for r,n in values.items())
    t=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY",ancestry)
    t=block(t,"          cat > ../inputs <<'INPUTS'","          INPUTS\n","\n"+"".join(f"          {h}  {p}\n" for p,h in sorted(pins.items())))
    anchor="          shasum -a 256 -c ../inputs\n"
    t=once(t,anchor,anchor+f'          test "$(git rev-parse {FREEZE}^{{tree}})" = "{TREE}"\n          git ls-tree -r HEAD -- {DIR} | cmp - <(git ls-tree -r {FREEZE} -- {DIR})\n          test -z "$(find {DIR} -type l -print)"\n')
    t=once(t,"ci/a07-progress-native-draft/test_a07.py . -q",DIR+"/test_a07.py . -q")
    t=once(t,"          phase=CANDIDATE\n",f'''          phase=CANDIDATE
          git worktree add --detach ../a07-v2-prepare "$GITHUB_SHA" 3>&-
          (cd ../a07-v2-prepare && python3 -I -B {DIR}/a07.py prepare "$GITHUB_SHA") > ../a07-v2-prepare.log 2>&1 3>&-
          test "$(grep -xc 'A07_CAPTURE_EXPERIMENT actual-a07-progress-orientation-v2 {a.GENERATED} {a.FINAL_MAP}' ../a07-v2-prepare.log)" = 1
          git worktree remove --force ../a07-v2-prepare 3>&-
''')
    # Actual corrected A03 workflow demonstrated alternative installed
    # path. Copy exactly that verified fallback; no new toolchain/version.
    actual=blob(ACTUAL_REF,ACTUAL_TEMPLATE).decode();need(sha(actual.encode())==ACTUAL_SHA,"actual A03 fallback source")
    export="          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n"
    next_phase="          phase=TOOLCHAIN\n"
    fallback=actual.split(export,1)[1].split(next_phase,1)[0]
    need(fallback=='          if [[ ! -d "$DEVELOPER_DIR" ]]; then\n            export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer\n          fi\n',"actual known toolchain fallback drift")
    need(t.count(export+fallback+next_phase)==1,"prior A07 must preserve actual known Xcode fallback")
    t=t.replace("a07-progress-transfer","a07-progress-v2-transfer").replace("a07-progress-failed","a07-progress-v2-failed").replace("$RUNNER_TEMP/a07-progress.","$RUNNER_TEMP/a07-progress-v2.")
    t=once(t,"name: a07-progress-phone-","name: a07-progress-phone-v2-")
    t=once(t,"ci/a07-progress-native-draft/a07.py run-disposable",DIR+"/a07.py run-disposable")
    t=once(t,"ci/a07-progress-native-draft/seal.sh phone",DIR+"/seal.sh phone")
    t=once(t,"          printf 'A07_NATIVE_OUTCOME %s\\n' \"$result\" >&3\n",'''          if [[ "$result" == pass ]]; then
            if [[ -f citation-proof/run.log && ! -L citation-proof/run.log && -s citation-proof/run.log ]]; then
              test "$(grep -c '^A07 ORIGINAL SAMPLE GATE OK ' citation-proof/run.log)" = 1 || result=fail
              test "$(grep -c '^A07 ORIGINAL SPAN PLAUSIBILITY OK ' citation-proof/run.log)" = 1 || result=fail
            else result=fail; fi
          fi
          printf 'A07_NATIVE_OUTCOME %s\\n' "$result" >&3
''')
    need(t.count(DIR+"/a07.py run-disposable")==1 and t.count(DIR+"/seal.sh phone")==1 and "ci/a07-progress-native-draft/test_a07.py . -q" not in t and "run.py compile" not in t and "workflow_dispatch" not in t and "secrets." not in t,"native V2 scope")
    return t,pins,values
def verify(parent,head):
    text,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) and git("show","-s","--format=%P",head).decode().strip()==parent,"exact child parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact child path")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==text.encode(),"exact child mode/bytes")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(t)
    print("A07 V2 NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"choose verify or output");verify(a.parent,a.verify_head);print("A07_V2_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
