"""Dormant A02 midpoint termination UI one-case original/receipt workflow renderer."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
DIR="ci/a02-midpoint-native-workflow-draft";UI="ci/a02-midpoint-ui-draft";RUNNER="ci/a02-midpoint-native-runner-draft"
NEW=".github/workflows/duo-a02-first-hint-midpoint-structural-v1.yml"
MESSAGE="Verify actual A02 first hint midpoint termination and cold seen suppression [duo-a02-first-hint-midpoint-structural-v1]"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
HIST="78e94919ff2500b96f36e271248faf99b0763621";HIST_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
COMPILE=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml";COMPILE_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
TEMPLATE=".github/workflows/duo-f05-direct-topic-structural-v1.yml";TEMPLATE_ACT="ebebb89d2495f2d0f2f57829ce53d0ff07421347";TEMPLATE_TREE="051ab94fa0d78640dbf092d0119c18e27d5c61d5";TEMPLATE_SHA="62d7ab50761c8850a5d0a872c036b877304825e2a2e14ea9b38c60b9cb18fb47"
SOURCE="37f6f1cc5aa9b64b36d424a9ac968fb81e977ea4";SOURCE_TREE="b129a27b6e386da3472de7ca1e7ee1a78b8724b1"
STRICT="364d621d90ec510364874c54c4aaef0689ec0064";STRICT_TREE="f4f8fadcb0e6f2fdd136ca5e237da475cfa9be78"
UI_FREEZE="f37a9432078a6ac77e05f75cf5f9d5380f5e9a04";UI_TREE="efdfeda0ff7b8e5dbc6c93e4e1a07265dc808e40"
NATIVE="00461de13e1c9a9e14cf00dc219a68dafc6c27b4";NATIVE_TREE="8a871038d1d19fd44978162710debee01ad7cb1c"
FREEZES=((HIST,HIST_TREE),(TEMPLATE_ACT,TEMPLATE_TREE),(SOURCE,SOURCE_TREE),(STRICT,STRICT_TREE),(UI_FREEZE,UI_TREE),(NATIVE,NATIVE_TREE))
PACKAGES=(
 (SOURCE,"ci/a02-first-hint-persistence-draft",{"PaperHintChecks.swift":"f50408bd4b2f0f85868ab27d4ad58822e1b854e3a1a48b620504dd7b47dbef56","README.md":"b0151cb87c00a9b84400247c16ded450de6d4f6eed81b1c594d7d9b70a62be48","a02-first-hint-after36.patch":"975a819c816df3dd28e5392292b2057afbffea00d1ecb28af1edec6f3218c3bf","prepare.py":"94b40af1309eb368aab0360427870caf4b53b37d70475a73822cc612a739041e","test_source.py":"19f7f2b096a9f4bae3302976846d2879e2627c9a38c8af5da0ea7387a13668ac"}),
 (STRICT,"ci/a02-hint-36-compile-draft",{"README.md":"192ba463ad0222a48c25cfb8675472e63c5895b49954979bde3d8c528c6a4c86","run.py":"6bb60023926db23a9afc036db54ae5ffae323d527e3c38d5673377da8617bcd6","test_run.py":"86dce001c7d42594a4fa7bba18b105afaaec7f15ed65fa6d4ab29ca1251b7360"}),
 (UI_FREEZE,UI,{"A02MidpointHintUITests.swift":"96e2c2f3af84fd80b4b7f66b3151d1bab97a0a539b8502061fc7df2abc5b843f","README.md":"1bc9cd207282af1bc90161bb02922be8ab128c936fa937e0742fc9e6b0183172","host_observation.py":"e2b90f559000382bced7cb8a0a94966c2783900a712c02f1635ee4df19193e1d","midpoint-observer.patch":"e393880112655a95b61a16419c7a98e47504b08e03adf365fdc506cee738cdae","prepare.py":"eb7f4168d4165b26eb1389d5fad22713815202cc47ce7e2b8db420459851d8d5","replay.py":"2ff24a03310c20b9fe15aed2dadec8f8f7d6763f7e55b609b94d920ee2b71022","test_midpoint.py":"1df99375e7f9917eeeda1f137a21485886a7295cd32594d38f7aef7fabfd137f"}),
 (NATIVE,RUNNER,{"README.md":"1e448fc3ebf53962d758b8e32f81b902ace856a989e82647bd9c9538a4114890","receipt.py":"7403482b904c978c7ab8d55d860ae96fc0e8955181823b1e96d6d5ce5ef360f2","run.sh":"f2ad69d75ee0e0228425235a40ee708fb5c8c5518f39818128df47f9170eb3a0","runner.py":"2399e116f3ec4254c71d1f9d9aa18f509dc5ec2e3b461f0e9ad9f70286b55b01","seal.sh":"d7eec37ac79e6e3c369f57352b4e4d5141bdbcea9fa431a55a72a565091dec49","test_runner.py":"491ab4cfc9e7baae3f6abbd7233a8ad0f0c2cc584453f6e77756142cd9be2fc7"}),
)
EXTRA={COMPILE:COMPILE_SHA,TEMPLATE:TEMPLATE_SHA,"ci/compile_inner_ticks.py":"bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4",
 "ci/archive-live-generated-v5-draft/cipher_sha.py":"bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c",
 "ci/a03-geometry-receipt-draft/receipt.py":"9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2",
 "ci/receipt/verify.py":"3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1",
}
CASE="DuoReaderUITests/A02MidpointHintUITests/testPhoneHintMidpointTerminateAndColdSeenSuppression"
MAP="01850105601c6eb6ab49f45fad0b51fdd12bfb6c1b6872d8553d9912cc69f3fc"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,"ls-tree",ref,"--",p).decode().strip()
def blob(repo,ref,p):
    need(re.fullmatch(r"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p),row(repo,ref,p)),"unsafe reviewed input "+p)
    return git(repo,"show",ref+":"+p)
def block(t,a,b):
    need(t.count(a)==t.count(b)==1,"exact reviewed block boundary");i=t.index(a)+len(a);return t[i:t.index(b,i)]
def once(t,a,b):need(t.count(a)==1,"reviewed template anchor "+a[:65]);return t.replace(a,b,1)
def module(raw,name,path):
    m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,str(path),"exec"),m.__dict__);return m

def render(repo,parent):
    repo=Path(repo).resolve()
    need(re.fullmatch("[0-9a-f]{40}",parent) and not row(repo,parent,NEW) and git(repo,"rev-parse","--is-shallow-repository").strip()==b"false","exact fresh full-history parent")
    for ref,h in FREEZES:
        need(git(repo,"rev-parse",ref+"^{tree}").decode().strip()==h,"official source freeze")
        git(repo,"merge-base","--is-ancestor",ref,parent)
    for p in ("DuoReader","Config","Share","DuoReaderUITests","project.yml"):
        need(row(repo,parent,p)==row(repo,BASE,p),"formal source tree drift "+p)
    need(not git(repo,"log","--format=%H","-G","a02-midpoint-native-runner-draft/run.sh|testPhoneHintMidpointTerminateAndColdSeenSuppression",SOURCE+".."+parent,"--",".github/workflows"),"previous A02 distinct midpoint activation")
    former=blob(repo,HIST,COMPILE);template=blob(repo,TEMPLATE_ACT,TEMPLATE)
    need(sha(former)==COMPILE_SHA==sha(blob(repo,parent,COMPILE)) and sha(template)==TEMPLATE_SHA==sha(blob(repo,parent,TEMPLATE)),"exact actual prior compile/outer shell")
    former=former.decode();template=template.decode();pins={}
    for line in block(former,"          cat > ../inputs <<'END'","          END\n          printf").strip("\n").splitlines():
        m=re.fullmatch(r"          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)",line)
        need(m and m[2] not in pins and sha(blob(repo,HIST,m[2]))==m[1],"prior exact compiler pins")
        pins[m[2]]=m[1]
    need(len(pins)==126,"actual prior strict source ledger")
    def add(p,h,ref=None):
        need(p not in pins or pins[p]==h,"overlapping source drift "+p)
        need(sha(blob(repo,parent,p))==h and (ref is None or sha(blob(repo,ref,p))==h),"source bytes "+p)
        pins[p]=h
    for p,h in EXTRA.items():add(p,h,NATIVE)
    for ref,folder,files in PACKAGES:
        need(row(repo,parent,folder)==row(repo,ref,folder),"exact frozen package tree "+folder)
        names=git(repo,"ls-tree","-r","--name-only",parent,"--",folder).decode().splitlines()
        need(set(names)=={folder+"/"+n for n in files},"exact frozen package inventory")
        for n,h in files.items():add(folder+"/"+n,h,ref)
    runner=module(blob(repo,NATIVE,RUNNER+"/runner.py"),"reviewed_a02_midpoint_runner",repo/(RUNNER+"/runner.py"))
    need(runner.CASE==CASE and runner.MAP==MAP and runner.CLIPS==("01-first-midpoint","02-cold-suppression") and runner.SOURCE_FREEZE==UI_FREEZE,"actual one-case source and originals")
    for p,h in runner.PINS.items():add(p,h,NATIVE)
    ui=module(blob(repo,UI_FREEZE,UI+"/prepare.py"),"reviewed_a02_midpoint_ui",repo/(UI+"/prepare.py"))
    for p,h in ui.PINS.items():add(p,h,UI_FREEZE)
    compile_source=module(blob(repo,STRICT,"ci/a02-hint-36-compile-draft/run.py"),"reviewed_a02_compile",repo/"ci/a02-hint-36-compile-draft/run.py")
    for p,h in compile_source.PINS.items():add(p,h,STRICT)
    capture=module(blob(repo,NATIVE,runner.CAPTURE),"reviewed_capture",repo/runner.CAPTURE)
    for p,h in capture.PINS.items():add(p,h,NATIVE)
    transport=module(blob(repo,NATIVE,"ci/a03-geometry-receipt-draft/receipt.py"),"reviewed_transport",repo/"ci/a03-geometry-receipt-draft/receipt.py")
    for p,h in transport.PINS.items():add("ci/"+p,h,NATIVE)
    own=git(repo,"ls-tree","-r","--name-only",parent,"--",DIR).decode().splitlines()
    need(set(own)=={DIR+"/"+n for n in ("README.md","generate.py","test_wiring.py")},"exact own generator inventory")
    for p in own:
        raw=blob(repo,parent,p);need((repo/p).read_bytes()==raw,"generator checkout drift");add(p,sha(raw))
    for p,h in pins.items():need(sha(blob(repo,parent,p))==h,"exact transitive pin "+p)
    refs=[]
    rows=block(former,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY").strip("\n").splitlines()
    for line in rows[::3]:
        m=re.fullmatch(r"          git cat-file -e ([0-9a-f]{40})\^\{commit\}",line)
        need(m and m[1] not in refs,"actual historic ancestor list");refs.append(m[1])
    refs=list(dict.fromkeys([*refs,*(r for r,_ in FREEZES)]));counts={}
    for ref in refs:
        git(repo,"merge-base","--is-ancestor",ref,parent);counts[ref]=int(git(repo,"rev-list","--count",ref+".."+parent))+1
    need(max(counts.values())+1<=512,"bounded512 ancestry insufficient")
    head=f"""name: A02 actual first hint midpoint termination structural diagnostic
'on':
  push:
    branches: [codex/shelf-atlas-273]
    paths: [{NEW}]
permissions: {{}}
concurrency:
  group: duo-d09-root-273
  cancel-in-progress: false
jobs:
  verify:
    if: >-
      success() && !cancelled() && github.repository == 'jinzhx2026/duo-reader' && github.event.repository.private == false &&
      github.ref == 'refs/heads/codex/shelf-atlas-273' && github.run_attempt == '1' &&
      github.event.before == '{parent}' && github.event.head_commit.message == '{MESSAGE}'
    runs-on: xcode-27
    timeout-minutes: 120
    steps:
      - name: Exact A02 midpoint UI, raw preferences and private originals
        shell: bash
        run: |
          set +x
          set -euo pipefail
          umask 077
          exec 3>&1
          exec >/dev/null 2>&1
          phase=INPUTS
          trap 'printf "%s FAIL\\n" "$phase" >&3' ERR
          test -z "${{RUNNER_DEBUG:-}}"
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{{1,20}}$ ]]
          [[ "$GITHUB_SHA" =~ ^[a-f0-9]{{40}}$ ]]
          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
          temp="$(mktemp -d "$runner_temp/a02-midpoint.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/a02midpoint-transfer-$GITHUB_RUN_ID"
          mkdir -m 700 "$transfer"
          cd "$temp"
          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1
          git init -q repo
          cd repo
          git -c credential.helper= fetch -q --no-tags --depth=512 https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
          git checkout -q --detach FETCH_HEAD
          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
          base={parent}
          test "$(git show -s --format=%P HEAD)" = "$base"
          test "$(git show -s --format=%B HEAD)" = '{MESSAGE}'
          test "$(git diff --no-renames --name-status "$base" HEAD --)" = "$(printf 'A\\t%s' {NEW})"
          test "$(git ls-tree HEAD -- {NEW} | cut -d' ' -f1)" = 100644
          git diff --quiet {BASE} HEAD -- DuoReader Config Share DuoReaderUITests project.yml
          test "$(git rev-parse HEAD:ci)" = "{git(repo,'rev-parse',parent+':ci').decode().strip()}"
"""
    head+="".join("          git cat-file -e "+r+"^{commit}\n          git merge-base --is-ancestor "+r+" HEAD\n          test \"$(git rev-list --count "+r+"..HEAD)\" = \""+str(n)+"\"\n" for r,n in counts.items())
    head+="".join("          test \"$(git rev-parse "+r+"^{tree})\" = \""+h+"\"\n" for r,h in FREEZES)
    head+="          cat > ../inputs <<'END'\n"+"".join("          "+h+"  "+p+"\n" for p,h in sorted(pins.items()))+"          END\n          shasum -a 256 -c ../inputs\n"
    head+=fr'''          phase=SOURCE_STATIC
          mkdir -m 700 "$temp/regression-tmp"
          regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
          test "$regression_tmp" = "$temp/regression-tmp"
          export TMPDIR="$regression_tmp"
          regression_utc() {{
            local stamp
            stamp="$(/bin/date -u +%Y-%m-%dT%H:%M:%SZ 3>&-)" || return 1
            [[ "$stamp" =~ ^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}T[0-9]{{2}}:[0-9]{{2}}:[0-9]{{2}}Z$ ]] || return 1
            printf '%s' "$stamp"
          }}
          run_regression() {{
            local label="$1" script="$2" started ended status outcome
            shift 2
            started="$(regression_utc)" || return 1
            printf 'A02MID REGRESSION %s script=%s BEGIN utc=%s\n' "$label" "$script" "$started" >&3
            if "$@" 3>&-; then status=0; else status=$?; fi
            ended="$(regression_utc)" || return 1
            [[ "$status" =~ ^[0-9]{{1,3}}$ ]] && (( status <= 255 )) || return 1
            if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
            printf 'A02MID REGRESSION %s script=%s END utc=%s %s exit=%s\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
            return "$status"
          }}
          run_regression UI {UI}/test_midpoint.py python3 -I -B - <<'UI_STATIC'
          import pathlib,runpy,sys
          p=pathlib.Path('{UI}/test_midpoint.py').resolve()
          sys.path.insert(0,str(p.parent))
          sys.argv=[str(p),'.','-q']
          runpy.run_path(str(p),run_name='__main__')
          UI_STATIC
          run_regression RUNNER {RUNNER}/test_runner.py python3 -I -B - <<'RUNNER_STATIC'
          import pathlib,runpy,sys
          p=pathlib.Path('{RUNNER}/test_runner.py').resolve()
          sys.path.insert(0,str(p.parent))
          sys.argv=[str(p),'.','-q']
          runpy.run_path(str(p),run_name='__main__')
          RUNNER_STATIC
          run_regression SOURCE {UI}/prepare.py python3 -I -B {UI}/prepare.py check --ref "$GITHUB_SHA"
          test -z "$(git status --short --untracked-files=all)"
          printf 'A02 MIDPOINT UI AND NATIVE SOURCE REGRESSIONS OK\n' >&3
'''
    toolchain="          phase=TOOLCHAIN\n"+block(template,"          phase=TOOLCHAIN\n","          phase=RECEIPT_REGRESSIONS\n")
    toolchain=once(toolchain,'          if [[ ! -d "$DEVELOPER_DIR" ]]; then export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer; fi\n','          test -d "$DEVELOPER_DIR"\n')
    toolchain=once(toolchain,"          tar -C .. -xzf ../age.tgz age/age age/age-keygen","          tar -C .. -xzf ../age.tgz age/age")
    native=fr'''          phase=NATIVE
          result=pass
          native_rc=0
          env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" RUNNER_TEMP="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 \
            bash {RUNNER}/run.sh "$GITHUB_SHA" > "$temp/native-entry.log" 2>&1 3>&- || native_rc=$?
          if (( native_rc != 0 )); then result=fail; fi
          if [[ "$result" == pass ]]; then
            if [[ -f citation-proof/run.log && ! -L citation-proof/run.log && -s citation-proof/run.log ]]; then
              test "$(grep -xc 'A02MID_NATIVE_STRUCTURAL_PASS' citation-proof/run.log)" = 1 || result=fail
              test "$(grep -c '^A02MID ORIGINAL SAMPLE GATE OK ' citation-proof/run.log)" = 1 || result=fail
              test "$(grep -c '^A02MID_OBSERVED ' citation-proof/run.log)" = 5 || result=fail
            else result=fail; fi
          fi
          if [[ "$result" == fail ]]; then
            if [[ ! -e citation-proof && ! -L citation-proof ]]; then mkdir -m 700 citation-proof; fi
            if [[ -d citation-proof && ! -L citation-proof && ! -e citation-proof/run.log && ! -L citation-proof/run.log ]]; then
              {{ printf 'A02MID ACTUAL NATIVE ENTRY EXIT %s\n' "$native_rc"; cat "$temp/native-entry.log"; }} > citation-proof/run.log
            fi
          fi
          phase=SEAL
          seal_result() {{
            env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" RUNNER_TEMP="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA" \
              bash {RUNNER}/seal.sh "$1" "$temp/age/age" "$transfer" 3>&-
          }}
          if ! seal_result "$result"; then
            # A failed positive replay becomes a failure-only envelope, never a positive receipt.
            test "$result" = pass
            test ! -e "$transfer/object.age" && test ! -L "$transfer/object.age"
            test -z "$(find "$transfer" -mindepth 1 -maxdepth 1 -print)"
            result=fail
            seal_result fail
          fi
          phase=SEALED
          test -s "$transfer/object.age"
          [[ -f "$transfer/object.age" && ! -L "$transfer/object.age" ]]
          test "$(find "$transfer" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = 1
          cipher_sha="$(python3 -I -B ci/archive-live-generated-v5-draft/cipher_sha.py "$transfer/object.age" 3>&-)"
          [[ "$cipher_sha" =~ ^[0-9a-f]{{64}}$ ]]
          printf 'A02MID CIPHERTEXT SHA256 %s\n' "$cipher_sha" >&3
          if [[ "$result" == fail ]]; then touch "$runner_temp/a02midpoint-failed-$GITHUB_RUN_ID"; fi
          printf 'A02MID NATIVE RECEIPT OUTCOME %s; VISUAL REVIEW SEPARATE\n' "$result" >&3
'''
    tail="      - name: Transfer ciphertext only\n"+template.split("      - name: Transfer ciphertext only\n",1)[1]
    tail=tail.replace("f05direct-transfer-","a02midpoint-transfer-").replace("f05direct-failed-","a02midpoint-failed-").replace("f05-direct-topic-structural-v1-","a02-first-hint-midpoint-structural-v1-")
    text=head+toolchain+native+tail
    need(text.count("actions/upload-artifact@")==1 and text.count("bash "+RUNNER+"/run.sh")==1 and text.count("bash "+RUNNER+"/seal.sh")==1 and "workflow_dispatch" not in text and "secrets." not in text and "f05-direct-topic-receipt-draft/run.py" not in text,"one distinct actual A02 midpoint lane")
    return text,pins,counts
def verify(repo,parent,head):
    text,_,_=render(repo,parent)
    need(re.fullmatch("[0-9a-f]{40}",head) and git(repo,"show","-s","--format=%P",head).decode().strip()==parent and git(repo,"show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact child identity")
    need(git(repo,"diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW and row(repo,head,NEW).startswith("100644 blob ") and blob(repo,head,NEW)==text.encode(),"exact child path/mode/bytes")
def build(repo,parent,out):
    text,pins,counts=render(repo,parent);repo=Path(repo).resolve();out=Path(out).resolve();need(out!=repo and repo not in out.parents,"external fresh output")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(text)
    print("A02 MIDPOINT NATIVE OUTER",parent,len(pins),max(counts.values()),sha(text.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",required=True,type=Path);p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:need(a.out is None,"choose verification or output");verify(a.repo,a.parent,a.verify_head);print("A02_MIDPOINT_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:need(a.out is not None,"fresh external output required");build(a.repo,a.parent,a.out)
