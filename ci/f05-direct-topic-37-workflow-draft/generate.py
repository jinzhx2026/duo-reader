"""Distinct F05 one new host fixture and strict37 compile workflow, dormant."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/f05-direct-topic-37-compile-draft"
SOURCE="ci/f05-direct-topic-source-draft"
OLD="ci/combined36-purge-filelist-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_PARENT="92a5cc2257dfb3f961ef26aa3b45509b243d1e57"
TEMPLATE=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
TEMPLATE_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
ACTUAL_MESSAGE="Compile combined 36 cue-cleared paths and exact SwiftFileList records [duo-combined36-d04-purge-exact-filelist]"
SOURCE_FREEZE="078d29d84bf12ff9511c70002a9b97445f40bdc9";SOURCE_TREE="5b63ef15bb3cc5f2c0db96dd075bf59ef0534551"
FREEZE="e8dfde6bf21f73a98031a93ffd0305e3948d333e";TREE="2c81bd0dd16f766dd4d657b9d32929017b3bf1a9"
NEW=".github/workflows/duo-f05-direct-topic-source-strict37-compile.yml"
MESSAGE="Compile F05 exact direct topic source route and strict 37 paths [duo-f05-direct-topic-source-strict37-compile]"
MARKER="F05_DIRECT_TOPIC_37_STRICT_COMPILE_ONLY OK"
DEPTH=512
OWN="ci/f05-direct-topic-37-workflow-draft"
CIPHER="ci/archive-live-generated-v5-draft/cipher_sha.py"
PINS={
 TEMPLATE:TEMPLATE_SHA,
 CIPHER:"bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c",
 SOURCE+"/README.md":"ffd246ae7a218783e0e754e98db2435be0f7c1281fc7f884f35853ac4a78cd0f",
 SOURCE+"/TopicSourceRouteTests.swift":"489c3bc80034396525ba16bf5c4ab9d7e4a3303aa7fd2a9ac13c51bc0425f4e0",
 SOURCE+"/AtlasTopicSourceRoute.swift":"e112b90e40396883738dd8a840056617ee68ead42f8d3ef8f79473b40bd6cca2",
 SOURCE+"/topic-source.patch":"06871978866bfd5febf61b69d2b33ccb52814d33e19f50ef088e3672566ab8ba",
 SOURCE+"/prepare.py":"43762b0d7ff3fc78b16c986cfdd53b640369f9d795639ffc30f8afcff1115114",
 SOURCE+"/test_candidate.py":"bc365618abb79adca1a9d3f5e8d84e803d086d3e975b7da1c923518ab590cd21",
 DIR+"/README.md":"ad6f39e37fba5b1ca0006ca29ac564d92970e06e9a69bb60509e8ba00a8f4f21",
 DIR+"/run.py":"685941f7994769f142b897c9dd364c5668b01e0dbd84e63d0985d31001c082e8",
 DIR+"/test_run.py":"e7153848bd1425a9df6160e30068c1dc93c31859cfe1bc305ccd47114fc09b67",
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def blob(ref,p):
    row=git("ls-tree","-z",ref,"--",p)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",row) is not None,"unsafe input "+p)
    return git("show",ref+":"+p)
def once(t,a,b,count=1):
    need(t.count(a)==count,"exact actual template drift "+a[:70]);return t.replace(a,b)
def splitblock(t,start,end):
    need(t.count(start)==t.count(end)==1,"exact template block");a=t.index(start)+len(start);b=t.index(end,a)
    return t[:a],t[a:b],t[b:]
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(not git("ls-tree",parent,"--",NEW),"new F05 workflow already exists")
    for ref,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE),(FREEZE,TREE)):
        need(git("rev-parse",ref+"^{tree}").decode().strip()==tree,"exact freeze tree")
        git("merge-base","--is-ancestor",ref,parent)
    need(not git("diff","--name-only","1cede001a6f0767e31b81f4980e47b206ff31c60",parent,"--","DuoReader","DuoReaderUITests","Config","Share","project.yml"),"formal scope drift")
    raw=blob(ACTUAL,TEMPLATE);need(sha(raw)==TEMPLATE_SHA,"actual successful template identity")
    t=raw.decode()
    a,body,b=splitblock(t,"          cat > ../inputs <<'END'","          END\n          printf")
    pins={}
    rows=body.strip("\n").splitlines()
    need(len(rows)==126,"exact prior actual 126 pin lines")
    for line in rows:
        m=re.fullmatch(r"          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)",line)
        need(m is not None,"prior actual pin syntax")
        h,p=m.groups();need(p not in pins and sha(blob(ACTUAL,p))==sha(blob(parent,p))==h,"actual prior input drift "+p);pins[p]=h
    for p,h in PINS.items():
        frozen=SOURCE_FREEZE if p.startswith(SOURCE+"/") else FREEZE
        need((p not in pins or pins[p]==h) and sha(blob(parent,p))==sha(blob(frozen,p))==h,"exact new input "+p);pins[p]=h
    own=git("ls-tree","-r","--name-only",parent,"--",OWN).decode().splitlines()
    need(set(own)=={OWN+"/"+n for n in ("README.md","generate.py","test_generate.py")},"exact generator inventory")
    for p in own:pins[p]=sha(blob(parent,p))
    need(blob(parent,OWN+"/generate.py")==Path(__file__).read_bytes(),"exact generator source")
    need(len(pins)==140,"exact transitive new input count")
    for d,ref in ((SOURCE,SOURCE_FREEZE),(DIR,FREEZE)):
        need(git("ls-tree","-r",parent,"--",d)==git("ls-tree","-r",ref,"--",d),"exact package tree "+d)
    t=a+"\n"+"".join(f"          {h}  {p}\n" for p,h in sorted(pins.items()))+b
    a,body,b=splitblock(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY")
    lines=body.strip("\n").splitlines();need(len(lines)%3==0 and len(lines)>=3,"actual ancestor block")
    values={}
    for i in range(0,len(lines),3):
        m=re.fullmatch(r"          git cat-file -e ([0-9a-f]{40})\^\{commit\}",lines[i]);need(m is not None,"prior ancestor syntax")
        r=m[1];need(r not in values and lines[i+1]==f"          git merge-base --is-ancestor {r} HEAD","prior exact ancestry syntax")
        k=re.fullmatch(r'          test "\$\(git rev-list --count '+r+r'\.\.HEAD\)" = "([0-9]+)"',lines[i+2])
        need(k is not None and int(k[1])==int(git("rev-list","--count",r+".."+ACTUAL)),"actual prior count")
        values[r]=int(git("rev-list","--count",r+".."+parent));git("merge-base","--is-ancestor",r,parent)
    for r in (ACTUAL,SOURCE_FREEZE,FREEZE):
        values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=DEPTH,"bounded depth512 insufficient")
    t=a+"\n"+"".join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"\n' for r,n in values.items())+b
    # The actual old workflow path is itself a reviewed pin. Rewrite only
    # activation header/scope references, never the pin path in its block.
    a,body,b=splitblock(t,"          cat > ../inputs <<'END'","          END\n          printf")
    need(a.count(TEMPLATE)+b.count(TEMPLATE)==3,"exact prior activation path references")
    t=a.replace(TEMPLATE,NEW)+body+b.replace(TEMPLATE,NEW)
    t=once(t,ACTUAL_MESSAGE,MESSAGE)
    t=once(t,"name: Combined 36 cue-cleared paths and exact records compile","name: F05 direct topic source and strict 37-path compile")
    t=once(t,"Verified account, five host outcomes and cue-cleared 36-path exact-record compile","Verified account, one new F05 host and exact 37-path strict compile")
    t=once(t,f"github.event.before == '{ACTUAL_PARENT}'",f"github.event.before == '{parent}'")
    t=once(t,"          base="+ACTUAL_PARENT,"          base="+parent)
    t=once(t,f'          test "$(git show -s --format=%P HEAD)" = "{ACTUAL_PARENT}"',f'          test "$(git show -s --format=%P HEAD)" = "{parent}"')
    t=once(t,"--depth=256",f"--depth={DEPTH}")
    t=once(t,"      github.repository ==","      success() && !cancelled() && github.repository ==")
    t=once(t,'          temp=$(mktemp -d "$RUNNER_TEMP/modules.XXXXXXXX")','          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"\n          temp="$(mktemp -d "$runner_temp/f05-topic37.XXXXXXXX")"')
    t=once(t,'          export GIT_TERMINAL_PROMPT=0','          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1')
    t=once(t,'          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"','          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"\n          test "$(git show -s --format=%B HEAD)" = "'+MESSAGE+'"')

    anchor="          shasum -a 256 -c ../inputs\n"
    prefix=(
      f'          test "$(git ls-tree HEAD -- {NEW} | cut -d\' \' -f1)" = 100644\n'
      f'          git diff --quiet 1cede001a6f0767e31b81f4980e47b206ff31c60 HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
      f'          test "$(git rev-parse {SOURCE_FREEZE}^{{tree}})" = "{SOURCE_TREE}"\n'
      f'          test "$(git rev-parse {FREEZE}^{{tree}})" = "{TREE}"\n'
      f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {SOURCE_FREEZE} -- {SOURCE})\n'
      f'          git ls-tree -r HEAD -- {DIR} | cmp - <(git ls-tree -r {FREEZE} -- {DIR})\n'
      f'          test -z "$(find {SOURCE} {DIR} -type l -print)"\n')
    t=once(t,anchor,anchor+prefix)
    start=f'          python3 -I -B {OLD}/run.py check --ref "$GITHUB_SHA" > ../combined-source-check.log 2>&1 3>&-\n'
    end="          phase=ENCRYPTOR\n"
    a,body,b=splitblock(t,start,end)
    need("THIRD_F04_SOURCE_ONLY PASS" in body and "COMBINED35_D04_EXACT_EXTRACT_ONLY PASS" in body and "COMBINED36_PURGE_SOURCE_ONLY_OK" in body,"actual old source path")
    t=a[:-len(start)]+fr'''          regression_tmp="$(cd "$temp" && pwd -P)"
          test "$regression_tmp" = "$temp"
          export TMPDIR="$regression_tmp"
          phase=SOURCE_STATIC
          python3 -I -B - 3>&- > ../f05-source-regressions.log 2>&1 <<'F05_STATIC'
          import sys, unittest
          sys.path.insert(0, "{SOURCE}")
          from test_candidate import Tests
          methods = ("test_exact_prepare_and_tamper_rejection", "test_exact_two_product_paths_and_comparison_unchanged", "test_read_only_semantic_selection_and_fresh_check")
          result = unittest.TextTestRunner(verbosity=1).run(unittest.TestSuite(Tests(name) for name in methods))
          if result.testsRun != 3 or result.skipped or not result.wasSuccessful(): raise SystemExit(1)
          F05_STATIC
          phase=RUNNER_REGRESSIONS
          python3 -I -B {DIR}/test_run.py . -q > ../f05-runner-regressions.log 2>&1 3>&-
          phase=SOURCE_CHECK
          python3 -I -B {DIR}/run.py check --ref "$GITHUB_SHA" > ../f05-source-check.log 2>&1 3>&-
          test "$(grep -xc 'F05_DIRECT_TOPIC_37_SOURCE_REGRESSIONS OK' ../f05-source-check.log)" = 1
          test -z "$(git status --short --untracked-files=all)"
          printf 'F05_NEW_SOURCE_AND_RUNNER_REGRESSIONS OK\nF05_DIRECT_TOPIC_37_SOURCE_REGRESSIONS OK\n' >&3
          phase=PREPARE
          python3 -I -B {DIR}/run.py prepare --ref "$GITHUB_SHA" 3>&-
          printf 'F05_DIRECT_TOPIC_37_SOURCE_ONLY_OK\n' >&3
'''+b
    t=once(t,f'{OLD}/run.py compile --ref',f'{DIR}/run.py compile --ref')
    oldgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^COMBINED_HOST_FIXTURE (E02-annotation|A06-appearance|A07-progress|D04-removal-focus|A03-rtl-offset) (PASS|FAIL)$|^COMBINED_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    newgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS$|^F05_TOPIC_SOURCE_HOST (PASS|FAIL)$|^F05_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    t=once(t,oldgrep,newgrep)
    t=once(t,"COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK",MARKER,2)
    anchor=f"          if ! grep -qx '{MARKER}' ../compile.log; then result=fail; fi"
    t=once(t,anchor,f'''          if [[ "$(grep -xc '{MARKER}' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -xc 'F05_DIRECT_TOPIC_SOURCE_ROUTE_OK' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -xc 'F05_TOPIC_SOURCE_HOST PASS' ../compile.log)" != 1 || "$(grep -xc 'F05_STRICT_APP PASS' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -c '^F05_EXACT37_INPUTS {{' ../compile.log)" != 1 ]]; then result=fail; fi''')
    t=once(t,"combined36-purge-filelist-diagnostics-","f05-topic37-compile-diagnostics-")
    t=t.replace("module-compile-transfer","f05-topic37-transfer").replace("module-compile-failed","f05-topic37-failed")
    old_digest="          printf \"ENCRYPTED_COMPILE_DIAGNOSTICS %s\\n\" \"$(shasum -a 256 \"$RUNNER_TEMP/f05-topic37-transfer/diagnostics.age\" | cut -d' ' -f1)\" >&3"
    t=once(t,old_digest,'          digest="$(python3 -I -B '+CIPHER+' "$runner_temp/f05-topic37-transfer/diagnostics.age" 3>&-)"\n          [[ "$digest" =~ ^[a-f0-9]{64}$ ]]\n          printf "ENCRYPTED_COMPILE_DIAGNOSTICS %s\\n" "$digest" >&3')
    t=once(t,"      - name: Transfer only encrypted compile diagnostics\n        uses:","      - name: Transfer only encrypted compile diagnostics\n        id: transfer_ciphertext\n        if: ${{ success() && !cancelled() }}\n        timeout-minutes: 3\n        uses:")
    t=once(t,'      - name: Preserve compile-only outcome\n        shell: bash\n        run: test ! -e "$RUNNER_TEMP/f05-topic37-failed"','''      - name: Preserve actual compile and transfer outcome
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
          umask 077
          exec >/dev/null 2>&1
          test "$TRANSFER_OUTCOME" = success
          [[ "$TRANSFER_ID" =~ ^[1-9][0-9]*$ ]]
          [[ "$TRANSFER_DIGEST" =~ ^[a-f0-9]{64}$ ]]
          test ! -e "$RUNNER_TEMP/f05-topic37-failed"''')

    need(t.count(f"{DIR}/run.py compile --ref")==1 and "COMBINED_HOST_FIXTURE" not in t and "workflow_dispatch" not in t and "simctl" not in t and "test-without-building" not in t and "secrets." not in t,"single new host and compile-only")
    return t,pins,values
def verify(parent,head):
    t,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) and git("show","-s","--format=%P",head).decode().strip()==parent,"exact direct parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact child path")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==t.encode(),"exact child mode/bytes")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x") as f:f.write(t)
    print("F05_TOPIC37",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("F05_TOPIC37_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
