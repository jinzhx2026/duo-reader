"""Distinct dormant depth512 D06 real permission native workflow successor."""
import argparse,hashlib,re,subprocess as sp,types
from pathlib import Path
DIR="ci/d06-permission-workflow-depth512-draft";FILES=("README.md","generate.py","test_generate.py")
OLD_OUTER="ci/d06-permission-workflow-draft";OLD_FREEZE="478acb8a139cf764860d815ef5d9a48cef2accb8";OLD_TREE="94693af108a6ffb11b5d5e9e3fcc4e44f7fd04b0"
OLD_PINS={OLD_OUTER+"/README.md":"0179ae525fcd5b0cde8f7f6e7a46e4443eafa30e362731c38d275baa5df901dd",OLD_OUTER+"/generate.py":"249f633645e6ea1db408dc5b07e3e29efbc2eecf8e5f596643cf0bdb459048f5",OLD_OUTER+"/test_generate.py":"5f219c7f32913c4c96b1f66376ab1f2dbb4ebac9841fd646aa668d95a4e3b554"}
OLD_WORKFLOW=".github/workflows/duo-d06-real-os-permission-denial-v2.yml"
SOURCE="ci/d06-permission-native-draft"
RUNNER="ci/d06-permission-runner-v2-draft"
SOURCE_FREEZE="7d1fa7d6e941f94b96b3d48afc6b6696b7855932"
SOURCE_TREE="3732012a8f00f36114c891ee0dc4e56ca253dea7"
FREEZE="b749cbf91eeeaddb86730a9c446d1c3dae4d20ff";TREE="f63a1c6cbe2a9953d65260dd83dc2c4e93878581"
TEMPLATE=".github/workflows/duo-a03-geometry-phone-rtl-logical-offset-rebind.yml"
TEMPLATE_REF="26a01e2faa2836e9228d44a634b0fdc85d7fb3b9"
TEMPLATE_PARENT="88650543f2780bcae73545e36ee1ea97d72eefc5"
TEMPLATE_SHA="ab241d574fd18a923c7363f2a54e7c97e0a9c18bbf83dd870ad019da4e7827a6"
ACTUAL="f3452710e0748055f2738935a79a9ad3752800af"
ACTUAL_WORKFLOW=".github/workflows/duo-second-batch-final-d07-e06-rebind.yml"
ACTUAL_SHA="0ae675c10b90ad1242666ecc7055005759371a049a9ee62d3a006aed15bcb2e9"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
OLDEST="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
TEST_BASE="2328c449e210c8de31a6f86ebb4691db25a0a5af"
NEW=".github/workflows/duo-d06-real-os-permission-denial-v2-depth512.yml"
MESSAGE="Verify actual D06 OS denial and source reopen with bounded depth512 [duo-d06-real-os-permission-denial-v2-depth512]"
PINS={
TEMPLATE:TEMPLATE_SHA,ACTUAL_WORKFLOW:ACTUAL_SHA,
RUNNER+"/README.md":"efd60b80c9cae466e3d07f5c07873d23099cfca0390e2256ec6340953d39d981",
RUNNER+"/native.py":"e345145d034d47efd34779056947b781950d67814e27d741a806ac79407aeee3",
RUNNER+"/receipt.py":"8b637cbc7f7e1300e247db4fe519ba199a0a509d89383d3aa9eaec2b86a3a0c1",
RUNNER+"/run.sh":"f5cd6296ea36946926ee3a6bf3b0fe5392baf229ff0c2aa192a816d2a8ea1d09",
RUNNER+"/seal.sh":"2be74382de6f0faa694b309c5911d9224bb0f83058fdf5376ba93af82cbab6ef",
RUNNER+"/test_native.py":"71525fe28a754ed8366ccfdfccde2c679253fee265ffc7513cf814b958a708fd",
"ci/a03-geometry-receipt-draft/receipt.py":"9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2",
"ci/receipt/verify.py":"3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1",
"ci/test_d09_original_gate.py":"b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8",
"ci/compile_inner_ticks.py":"bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4"}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def blob(ref,p):
    row=git("ls-tree","-z",ref,"--",p)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",row) is not None,"unsafe input "+p)
    return git("show",ref+":"+p)
def once(s,a,b):
    need(s.count(a)==1,"exact template drift "+a[:60]);return s.replace(a,b)
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(not git("ls-tree",parent,"--",NEW) and not git("log","--format=%H",OLD_FREEZE+".."+parent,"--",NEW),"unique new workflow")
    need(not git("ls-tree",parent,"--",OLD_WORKFLOW),"prior dormant workflow must remain inactive")
    for ref,tree in ((FREEZE,TREE),(SOURCE_FREEZE,SOURCE_TREE),(OLD_FREEZE,OLD_TREE)):
        need(git("rev-parse",ref+"^{tree}").decode().strip()==tree,"exact D06 frozen source tree")
    need(not git("diff","--name-only",BASE,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"),"formal product drift")
    old=blob(ACTUAL,ACTUAL_WORKFLOW).decode()
    need(sha(old.encode())==ACTUAL_SHA,"actual earlier compiler source")
    hist=re.search(r"<<'END'\n(.*?)\n          END",old,re.S)
    need(hist is not None,"actual previous pin section")
    pins={}
    for line in hist[1].splitlines():
        h,p=line.strip().split("  ",1)
        need(p not in pins and sha(blob(ACTUAL,p))==h,"actual previous source pin")
        pins[p]=h
    need(len(pins)==84,"actual previous84")
    for p,h in PINS.items():
        need(p not in pins or pins[p]==h,"conflicting input pin");pins[p]=h
    n=types.ModuleType("frozen_d06_native");n.__file__=RUNNER+"/native.py"
    need(sha(blob(FREEZE,RUNNER+"/native.py"))==PINS[RUNNER+"/native.py"],"exact native source bytes")
    exec(compile(blob(FREEZE,RUNNER+"/native.py"),n.__file__,"exec"),n.__dict__)
    need(n.CASE=="DuoReaderUITests/D06PermissionTests/testRealOSLocationDenialAndSourceReopen" and n.GENERATED=="f42bf6829c8e085c0dd790336925eed4992606c49d1773779e880766712c283e" and n.MAP=="95b503f8d4e004bad449d29dd5bfc5bb773a4c77fa09c3c424d9b5595f6e7c0a" and n.EXPERIMENT=="d06-real-os-location-denial-v2","exact source/test identity")
    for p,h in n.PINS.items():
        need(p not in pins or pins[p]==h,"native overlap pin");pins[p]=h
    for p,h in pins.items():need(sha(blob(parent,p))==sha(blob(FREEZE,p))==h,"exact frozen input drift "+p)
    need(git("ls-tree","-r",parent,"--",OLD_OUTER)==git("ls-tree","-r",OLD_FREEZE,"--",OLD_OUTER),"exact historical outer directory")
    for p,h in OLD_PINS.items():need(sha(blob(OLD_FREEZE,p))==sha(blob(parent,p))==h,"exact prior outer pin");pins[p]=h
    own=git("ls-tree","-r","--name-only",parent,"--",DIR).decode().splitlines();need(set(own)=={DIR+"/"+n for n in FILES},"exact successor outer inventory")
    for p in own:pins[p]=sha(blob(parent,p))
    need(blob(parent,DIR+"/generate.py")==Path(__file__).read_bytes() and len(pins)==117,"exact successor generator and inventory")
    trees={}
    for d,ref in ((SOURCE,SOURCE_FREEZE),(RUNNER,FREEZE)):
        trees[d]=git("ls-tree","-r",parent,"--",d)
        need(trees[d]==git("ls-tree","-r",ref,"--",d),"exact native package drift "+d)
    refs=[BASE,OLDEST,ACTUAL,SOURCE_FREEZE,FREEZE,TEST_BASE,TEMPLATE_REF,OLD_FREEZE,TEMPLATE_PARENT]
    refs+=re.findall(r"git cat-file -e ([a-f0-9]{40})\^\{commit\}",old)
    values={}
    for r in dict.fromkeys(refs):
        git("merge-base","--is-ancestor",r,parent);values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+8<512,"bounded depth512 reserve insufficient")
    t=blob(TEMPLATE_REF,TEMPLATE).decode();need(sha(t.encode())==TEMPLATE_SHA,"exact actual native template")
    t=once(t,"name: A03 corrected RTL phone geometry fresh allocation","name: D06 real OS location denial and source reopen depth512")
    t=t.replace(TEMPLATE,NEW).replace(TEMPLATE_PARENT,parent)
    t=once(t,"Verify actual A03 corrected RTL phone geometry in fresh allocation [duo-a03-phone-rtl-logical-offset-rebind]",MESSAGE)
    t=t.replace("a03-rtl-rebind-transfer","d06-permission-depth512-transfer").replace("a03-rtl-rebind-failed","d06-permission-depth512-failed").replace("$RUNNER_TEMP/a03-rtl-rebind.","$runner_temp/d06-permission-depth512.")
    t=once(t,"--depth=256","--depth=512")
    t=once(t,"export GIT_TERMINAL_PROMPT=0","export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1")
    t=once(t,'          test -z "${RUNNER_DEBUG:-}"\n','          test -z "${RUNNER_DEBUG:-}"\n          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]\n          [[ "$GITHUB_SHA" =~ ^[a-f0-9]{40}$ ]]\n          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"\n')
    t=t.replace("$RUNNER_TEMP/d06-permission-depth512-transfer","$runner_temp/d06-permission-depth512-transfer-$GITHUB_RUN_ID").replace("$RUNNER_TEMP/d06-permission-depth512-failed","$runner_temp/d06-permission-depth512-failed-$GITHUB_RUN_ID")
    t=once(t,"name: a03-geo-phone-rtl-logical-offset-rebind-","name: d06-real-os-permission-denial-v2-depth512-")
    a="          for ancestor in ";b="          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n"
    need(t.count(a)==t.count(b)==1,"exact preflight boundaries")
    pre,tail=t.split(a,1);_,rest=tail.split(b,1)
    block=["# BEGIN PINNED BASELINE ANCESTRY"]
    for r,nv in values.items():
        block.extend([f"git cat-file -e {r}^{{commit}}",f"git merge-base --is-ancestor {r} HEAD",f'test "$(git rev-list --count {r}..HEAD)" = "{nv+1}"'])
    block += ["# END PINNED BASELINE ANCESTRY",f'test "$(git rev-parse {SOURCE_FREEZE}^{{tree}})" = "{SOURCE_TREE}"',f'test "$(git rev-parse {FREEZE}^{{tree}})" = "{TREE}"',
              f'test "$(git rev-parse {OLD_FREEZE}^{{tree}})" = "{OLD_TREE}"',f"git diff --quiet {BASE} HEAD -- DuoReader Config Share DuoReaderUITests project.yml",f"test \"$(git show -s --format=%B HEAD)\" = '{MESSAGE}'",f'test "$(git rev-parse HEAD:ci)" = "{git("rev-parse",parent+":ci").decode().strip()}"',"cat > ../inputs <<'INPUTS'"]
    block += [f"{h}  {p}" for p,h in sorted(pins.items())]
    block += ["INPUTS","shasum -a 256 -c ../inputs"]
    for d,ref in ((SOURCE,SOURCE_FREEZE),(RUNNER,FREEZE)):
        block.extend([f"git ls-tree -r HEAD -- {d} | cmp - <(git ls-tree -r {ref} -- {d})",f'test -z "$(find {d} -type l -print)"'])
    block += ['mkdir -m 700 "$temp/regression-tmp"','export TMPDIR="$(cd "$temp/regression-tmp" && pwd -P)"',f'python3 -I -B {SOURCE}/test_candidate.py . -q 3>&-',f'python3 -I -B {RUNNER}/test_native.py . -q 3>&-',
              "printf 'D06_SOURCE_AND_RECEIPT_REGRESSIONS OK\\n' >&3","phase=CANDIDATE",
              'git worktree add --detach ../d06-prepare "$GITHUB_SHA" 3>&-',
              f'(cd ../d06-prepare && python3 -I -B {RUNNER}/native.py prepare "$GITHUB_SHA") > ../d06-prepare.log 2>&1 3>&-',
              "test \"$(grep -c '^D06_NATIVE_SOURCE ' ../d06-prepare.log)\" = 1",
              'git worktree remove --force ../d06-prepare 3>&-',
              'test -z "$(git status --short --untracked-files=all)"',
              "printf 'D06_EXACT_31_SOURCE_AND_CAPTURE_PREPARED OK\\nCANDIDATE OK\\n' >&3"]
    t=pre+"".join("          "+x+"\n" for x in block)+b+rest
    t=once(t,"ci/a03-rtl-fix-workflow-draft/runner.py run-disposable 3>&- || result=fail",RUNNER+'/native.py run-disposable "$GITHUB_SHA" 3>&- || result=fail')
    t=once(t,"          printf 'A03_NATIVE_OUTCOME %s\\n' \"$result\" >&3\n",'''          if [[ "$result" == pass ]]; then
            if [[ -f citation-proof/run.log && ! -L citation-proof/run.log && -s citation-proof/run.log ]]; then
              test "$(grep -c '^D06 ORIGINAL SAMPLE GATE OK ' citation-proof/run.log)" = 1 || result=fail
              test "$(grep -c '^D06 ORIGINAL SPAN PLAUSIBILITY OK ' citation-proof/run.log)" = 1 || result=fail
            else result=fail; fi
          fi
          printf 'D06_NATIVE_OUTCOME %s\\n' "$result" >&3
''')
    t=once(t,"bash ci/a03-geometry-receipt-draft/seal.sh phone",f"bash {RUNNER}/seal.sh phone")
    t=once(t,"x['version']=='27.3' and x.get('isAvailable') is True","x['version']=='27.3' and x.get('buildversion')=='24C64' and x.get('isAvailable') is True")
    t=once(t,"      - name: Transfer one ciphertext\n","      - name: Transfer one ciphertext\n        id: transfer_ciphertext\n        if: ${{ success() && !cancelled() }}\n        timeout-minutes: 3\n")
    t=once(t,"path: ${{ runner.temp }}/d06-permission-depth512-transfer/object.age","path: ${{ runner.temp }}/d06-permission-depth512-transfer-${{ github.run_id }}/object.age")
    t=once(t,'      - name: Preserve the native outcome\n        shell: bash\n        run: test ! -e "$runner_temp/d06-permission-depth512-failed-$GITHUB_RUN_ID"\n',
'''      - name: Preserve actual transfer and native outcome
        if: ${{ !cancelled() }}
        timeout-minutes: 1
        env:
          TRANSFER_OUTCOME: ${{ steps.transfer_ciphertext.outcome }}
          TRANSFER_ID: ${{ steps.transfer_ciphertext.outputs['artifact-id'] }}
          TRANSFER_DIGEST: ${{ steps.transfer_ciphertext.outputs['artifact-digest'] }}
        shell: bash
        run: |
          set +x
          set -euo pipefail
          exec >/dev/null 2>&1
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]
          test "$TRANSFER_OUTCOME" = success
          [[ "$TRANSFER_ID" =~ ^[1-9][0-9]*$ ]]
          [[ "$TRANSFER_DIGEST" =~ ^[a-f0-9]{64}$ ]]
          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
          test ! -e "$runner_temp/d06-permission-depth512-failed-$GITHUB_RUN_ID" && test ! -L "$runner_temp/d06-permission-depth512-failed-$GITHUB_RUN_ID"
      - name: Remove only this run ciphertext
        if: ${{ always() && !cancelled() }}
        timeout-minutes: 1
        shell: bash
        run: |
          set +x
          set -euo pipefail
          exec >/dev/null 2>&1
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]
          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
          transfer="$runner_temp/d06-permission-depth512-transfer-$GITHUB_RUN_ID"
          marker="$runner_temp/d06-permission-depth512-failed-$GITHUB_RUN_ID"
          test ! -L "$transfer" && test ! -L "$marker"
          if [[ -d "$transfer" ]]; then rm -f -- "$transfer/object.age"; rmdir -- "$transfer"; fi
          rm -f -- "$marker"
''')
    need(t.count(RUNNER+'/native.py run-disposable "$GITHUB_SHA"')==1 and t.count(RUNNER+"/seal.sh phone")==1 and "workflow_dispatch" not in t and "secrets." not in t and "run.py compile" not in t,"exact native-only secretless wrapper")
    return t,pins,values
def verify(parent,head):
    text,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) and git("show","-s","--format=%P",head).decode().strip()==parent,"exact child parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact child scope")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==text.encode(),"exact child mode/bytes")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(t)
    print("D06 NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"choose verify or output");verify(a.parent,a.verify_head);print("D06_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
