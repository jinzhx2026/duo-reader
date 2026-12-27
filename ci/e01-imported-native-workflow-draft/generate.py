"""Dormant E01 true Files long-row UI one-case original/receipt workflow renderer."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
DIR="ci/e01-imported-native-workflow-draft";UI="ci/e01-imported-ui-draft";RUNNER="ci/e01-imported-native-runner-draft"
NEW=".github/workflows/duo-e01-imported-long-row-structural-v1.yml"
MESSAGE="Verify actual E01 imported long paragraph annotation with strict originals [duo-e01-imported-long-row-structural-v1]"
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
HIST="78e94919ff2500b96f36e271248faf99b0763621";HIST_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
COMPILE=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml";COMPILE_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
TEMPLATE=".github/workflows/duo-f05-direct-topic-structural-v1.yml";TEMPLATE_ACT="ebebb89d2495f2d0f2f57829ce53d0ff07421347";TEMPLATE_TREE="051ab94fa0d78640dbf092d0119c18e27d5c61d5";TEMPLATE_SHA="62d7ab50761c8850a5d0a872c036b877304825e2a2e14ea9b38c60b9cb18fb47"
SOURCE="50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33";SOURCE_TREE="9a074e6d3187614e04182fbf417898f619e39bc9"
STRICT="4684cd2a7122c6645ff08d50972e7b9168a79f4e";STRICT_TREE="c04b3af57a4716087ab9f4cc39eca9bba4aea5cd"
UI_FREEZE="11705eb4b2ad7476590a8fc5677d1610f3a3d493";UI_TREE="4d560f9a9f7a3d6979b5a66a47213ca4404ec6fb"
NATIVE="fe8eac5ba4be78134886aecf473b4cb657437db0";NATIVE_TREE="ebda72ff911fe3f2a4adc6e3a2ddea8130e24028"
FREEZES=((HIST,HIST_TREE),(TEMPLATE_ACT,TEMPLATE_TREE),(SOURCE,SOURCE_TREE),(STRICT,STRICT_TREE),(UI_FREEZE,UI_TREE),(NATIVE,NATIVE_TREE))
PACKAGES=(
 (SOURCE,"ci/e01-imported-admission-draft",{"AnnotationAdmissionTests.swift":"3b9a0cb0c18c48c7f5ce2fcc26afad447a8ed5592d35278ccd439e40f2a67779","README.md":"402e8bb12988374cb4555574c3dc5b146360189f340c1bf1479a6714832a58bf","imported-annotation-admission.patch":"216f7b373ef4f7255f938b2d77244ccf9f61ecbec961995eee066c9a8f19209c","prepare.py":"581e404ee7f637d9d7023401ffe211ad3cea0bc73a2c1e0ac21d0c3a951818cd","test_source.py":"21853073750a37f7bb618d86f3458d6f8dd910ef55934b28262e5e684365c29b"}),
 (STRICT,"ci/e01-imported-36-compile-draft",{"README.md":"409fc906b043be1dbf9e559c4be5ad8053d99dd2c397bca34d3953ca5501951e","run.py":"ec1bb472191a0aa2381484336980e79facfb95a3ccdde99589327cd5d7514194","test_run.py":"e659bd8e841809e070a5a7d3c7218a15a6f5aa3a330aba69cc7510d1c134a5be"}),
 (UI_FREEZE,UI,{"E01HarborLong.txt":"25e87b878c2a87206fc5c27d4664045024deb091ae908033b3601b4531fcfdd7","E01ImportedAnnotationUITests.swift":"98e80efbec8660813fdd2d140a143b677e1b1291a1d66905f27dc3d202ad1860","README.md":"a648f709173e6099d3726dd473891ced01463e7be1c96a52f91f3358f07e182e","prepare.py":"a6971bae33de71541388a87682e519388b1b096be9173bdc9bdd1f602ee06b61","replay.py":"675f384801232bee97097f66ae08217a345333a4ccae502deb9acf4cd0205e99","test_native.py":"e3a87bf95b174a797a452d8240bb0d03ecee96932f6bb3ae53f51bfbb47715cc"}),
 (NATIVE,RUNNER,{"README.md":"5451733adeaa02a2510d126a1a19553195707479963d20fc4b8fc997e30ba9b0","receipt.py":"cb203f1cfb755ae15dd5c86f03049fae0484e4f2357effe7f2b9aab319c60ca9","run.sh":"de1e93ca5e38bbe1923d079f7def8e428a95d432cd8b51394cd297bbb311120a","runner.py":"33b2a62e8e3f13b28ec0640aa80c4b68b3366e4195bd661e3d801d78d70d8e44","seal.sh":"3b430d90247dae49cb86bb416238791acd49138d09b87df9c3b7e9e5bf2f9b96","test_runner.py":"efeb06811b20f81fb6e915ecb9dee7003024a60cae10a3bc4fc457b89097f2a7"}),
)
EXTRA={COMPILE:COMPILE_SHA,TEMPLATE:TEMPLATE_SHA,"ci/compile_inner_ticks.py":"bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4",
 "ci/archive-live-generated-v5-draft/cipher_sha.py":"bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c",
 "ci/a03-geometry-receipt-draft/receipt.py":"9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2",
 "ci/receipt/verify.py":"3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1",
}
CASE="DuoReaderUITests/E01ImportedAnnotationUITests/testActualFilesLongParagraphExactDoubleTap"
MAP="2ffec88a492e333483dc1641157c0de3322478568c6206790367e9ac58740088"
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
    need(not git(repo,"log","--format=%H","-G","e01-imported-native-runner-draft/run.sh|testActualFilesLongParagraphExactDoubleTap",SOURCE+".."+parent,"--",".github/workflows"),"previous E01 distinct activation")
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
    runner=module(blob(repo,NATIVE,RUNNER+"/runner.py"),"reviewed_e01_runner",repo/(RUNNER+"/runner.py"))
    need(runner.CASE==CASE and runner.MAP==MAP and runner.CLIPS==("01-export","02-import") and runner.SOURCE_FREEZE==UI_FREEZE,"actual one-case source and originals")
    for p,h in runner.PINS.items():add(p,h,NATIVE)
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
    head=f"""name: E01 actual imported long paragraph annotation structural diagnostic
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
      - name: Exact E01 actual source, long-row UI and private originals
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
          temp="$(mktemp -d "$runner_temp/e01-imported.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/e01imported-transfer-$GITHUB_RUN_ID"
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
            printf 'E01 REGRESSION %s script=%s BEGIN utc=%s\n' "$label" "$script" "$started" >&3
            if "$@" 3>&-; then status=0; else status=$?; fi
            ended="$(regression_utc)" || return 1
            [[ "$status" =~ ^[0-9]{{1,3}}$ ]] && (( status <= 255 )) || return 1
            if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
            printf 'E01 REGRESSION %s script=%s END utc=%s %s exit=%s\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
            return "$status"
          }}
          run_regression UI {UI}/test_native.py python3 -I -B - <<'UI_STATIC'
          import pathlib,runpy,sys
          p=pathlib.Path('{UI}/test_native.py').resolve()
          sys.path.insert(0,str(p.parent))
          sys.argv=[str(p),'.','-q']
          runpy.run_path(str(p),run_name='__main__')
          UI_STATIC
          run_regression RUNNER {RUNNER}/test_runner.py python3 -I -B - <<'RUNNER_STATIC'
          import pathlib,runpy,sys
          p=pathlib.Path('{RUNNER}/test_runner.py').resolve()
          sys.path.insert(0,str(p.parent))
          sys.argv=[str(p),'.','{UI}','-q']
          runpy.run_path(str(p),run_name='__main__')
          RUNNER_STATIC
          run_regression SOURCE {UI}/prepare.py python3 -I -B {UI}/prepare.py check --ref "$GITHUB_SHA"
          test -z "$(git status --short --untracked-files=all)"
          printf 'E01 IMPORTED UI AND NATIVE SOURCE REGRESSIONS OK\n' >&3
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
              test "$(grep -xc 'E01_IMPORTED_NATIVE_STRUCTURAL_PASS' citation-proof/run.log)" = 1 || result=fail
              test "$(grep -c '^E01 ORIGINAL SAMPLE GATE OK ' citation-proof/run.log)" = 1 || result=fail
              test "$(grep -c '^E01_RAW_STATE ' citation-proof/run.log)" = 1 || result=fail
            else result=fail; fi
          fi
          if [[ "$result" == fail ]]; then
            if [[ ! -e citation-proof && ! -L citation-proof ]]; then mkdir -m 700 citation-proof; fi
            if [[ -d citation-proof && ! -L citation-proof && ! -e citation-proof/run.log && ! -L citation-proof/run.log ]]; then
              {{ printf 'E01 ACTUAL NATIVE ENTRY EXIT %s\n' "$native_rc"; cat "$temp/native-entry.log"; }} > citation-proof/run.log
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
          printf 'E01 CIPHERTEXT SHA256 %s\n' "$cipher_sha" >&3
          if [[ "$result" == fail ]]; then touch "$runner_temp/e01imported-failed-$GITHUB_RUN_ID"; fi
          printf 'E01 NATIVE RECEIPT OUTCOME %s; VISUAL REVIEW SEPARATE\n' "$result" >&3
'''
    tail="      - name: Transfer ciphertext only\n"+template.split("      - name: Transfer ciphertext only\n",1)[1]
    tail=tail.replace("f05direct-transfer-","e01imported-transfer-").replace("f05direct-failed-","e01imported-failed-").replace("f05-direct-topic-structural-v1-","e01-imported-long-row-structural-v1-")
    text=head+toolchain+native+tail
    need(text.count("actions/upload-artifact@")==1 and text.count("bash "+RUNNER+"/run.sh")==1 and text.count("bash "+RUNNER+"/seal.sh")==1 and "workflow_dispatch" not in text and "secrets." not in text and "f05-direct-topic-receipt-draft/run.py" not in text,"one distinct actual E01 lane")
    return text,pins,counts
def verify(repo,parent,head):
    text,_,_=render(repo,parent)
    need(re.fullmatch("[0-9a-f]{40}",head) and git(repo,"show","-s","--format=%P",head).decode().strip()==parent and git(repo,"show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact child identity")
    need(git(repo,"diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW and row(repo,head,NEW).startswith("100644 blob ") and blob(repo,head,NEW)==text.encode(),"exact child path/mode/bytes")
def build(repo,parent,out):
    text,pins,counts=render(repo,parent);repo=Path(repo).resolve();out=Path(out).resolve();need(out!=repo and repo not in out.parents,"external fresh output")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(text)
    print("E01 NATIVE OUTER",parent,len(pins),max(counts.values()),sha(text.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",required=True,type=Path);p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:need(a.out is None,"choose verification or output");verify(a.repo,a.parent,a.verify_head);print("E01_IMPORTED_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:need(a.out is not None,"fresh external output required");build(a.repo,a.parent,a.out)
