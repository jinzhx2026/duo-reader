"""Distinct E07 Character and Admission two new pure hosts and strict36 compile workflow, dormant."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/e07-admission-36-compile-draft"
SOURCE="ci/e07-citation-character-boundary-draft"
CHAR_RUN="ci/e07-citation-36-compile-draft"
ADMIT="ci/e07-prompt-admission-draft"
CHAR_RUN_FREEZE="447875c01edfb0a65b9e95f2689c6d0b5672a11b";CHAR_RUN_TREE="955cac01d423d236ecb9be16f9cca0d59ec52a7e"
ADMIT_FREEZE="226cae75d6d1144993e5d08d6ae1812d5e6ab1ea";ADMIT_TREE="8d56ac14549d661157cc9c097b18ba10463f800d"
BOOT="ci/combined39-b-early-diagnostics-v3-draft/bootstrap.txt"
BOOT_FREEZE="00ec7470f84fe617cc4ff4787e0ddf0b47e31405";BOOT_TREE="c3336da6372f8c1d5d6b99c1b32a0a365df162c3"
OLD="ci/combined36-purge-filelist-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_PARENT="92a5cc2257dfb3f961ef26aa3b45509b243d1e57"
TEMPLATE=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
TEMPLATE_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
ACTUAL_MESSAGE="Compile combined 36 cue-cleared paths and exact SwiftFileList records [duo-combined36-d04-purge-exact-filelist]"
SOURCE_FREEZE="ba91c8e6c51942f5189a986386eed3032e2b9bc3";SOURCE_TREE="8935bdecd3bbd841cc996997e10dff3c952991cb"
FREEZE="e76bcc85b3da95b699cd3c037d0e49ee4b19e6b0";TREE="200fafbb87f776b82349dc6439c29e89c5cfbd9e"
NEW=".github/workflows/duo-e07-admission-two-hosts-strict36-compile.yml"
MESSAGE="Compile E07 Character and Admission and strict 36 paths [duo-e07-admission-two-hosts-strict36-compile]"
MARKER="E07_ADMISSION_36_TWO_NEW_HOSTS_STRICT_COMPILE_ONLY OK"
DEPTH=512
PINS={
 TEMPLATE:TEMPLATE_SHA,
 'ci/e07-citation-character-boundary-draft/CitationCharacterBoundaryTests.swift':'f2bb527a27adcecc989cb816cb34f8468029af009b420c9f09bfa21f10fec77a',
 'ci/e07-citation-character-boundary-draft/README.md':'44e61e9cca74948f146730b4f8b49a47d7b2eca21af9550d3c0bbb606b43e627',
 'ci/e07-citation-character-boundary-draft/check.py':'95f036f774b6627fa52fca4e7437eb23c44b62506b13a44fcf2f5f06996e086e',
 'ci/e07-citation-character-boundary-draft/citation-character-boundary.patch':'c9b08e280cc00fd6afe8e768a0a87280e6eb46e8305690867b8b03657b73e166',
 'ci/e07-citation-character-boundary-draft/manifest.json':'fbe01160cfe4b776018ef299207a0431a43d9a5e54aa0b8c5b95a1aea42dc1c0',
 'ci/e07-citation-character-boundary-draft/test_source.py':'e3cf17e817f99d9b49b63ec43bd62c4435e266b1de3a142fa44b43c256626cd9',
 'ci/e07-citation-36-compile-draft/README.md':'d58080468e94b7535d3c8938535f614000bd740705cae0ad5c6f979bdd8f8c06',
 'ci/e07-citation-36-compile-draft/run.py':'f850401787c328ef07ea4e65da3f670cae13e2f798784e806cdcd354d118dde2',
 'ci/e07-citation-36-compile-draft/test_run.py':'df9e690095ededd69c0875904215b1448f475f9317f8194e4eb990e889fc38f5',
 'ci/e07-prompt-admission-draft/PromptAdmissionTests.swift':'f55b5061e24ec215761372b1918f4a5ce1ac49bc835b8b4ca58d76d00c1ccd62',
 'ci/e07-prompt-admission-draft/README.md':'1fffc8253556175dbaea2066e8529924ff1cd858f9161d0f574a9a2cd61ad8c0',
 'ci/e07-prompt-admission-draft/check.py':'9fe05705af47ff6559d60b3d97488b7d8e84a0d44046a307e4bc262d3e484519',
 'ci/e07-prompt-admission-draft/manifest.json':'533bd75b7b900f29b62927a7018ac6dea0dc7c48987ca2dad4526f474fc094dd',
 'ci/e07-prompt-admission-draft/prompt-admission.patch':'3df8d2676b3878c1343bfa7ab32a55680ca2990b79426d4d097a1584971a43e4',
 'ci/e07-prompt-admission-draft/test_source.py':'9fc957f87597c9cec6b045a6508e4639b190063e1cf0ec1238bac46ab554df4b',
 'ci/e07-admission-36-compile-draft/README.md':'991f134de64cd2fa26f616aea852ba69f22331ee90cf677c6e2eb56feaf0257a',
 'ci/e07-admission-36-compile-draft/run.py':'65bd278bdd1c1db709577219b9684147b0b433a35576239e373098f43c88c9f1',
 'ci/e07-admission-36-compile-draft/test_run.py':'e32ee545ae5927dbe0eb5ca8135c2af16e562065baeecb4002645841b4e3b80b',
 'ci/combined39-b-early-diagnostics-v3-draft/bootstrap.txt':'2c496197eafc14d64a58978945d6d4238711d4013811382fdcc693269cf23c4a',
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
    need(not git("ls-tree",parent,"--",NEW),"new E07 admission workflow already exists")
    for ref,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE),(CHAR_RUN_FREEZE,CHAR_RUN_TREE),(ADMIT_FREEZE,ADMIT_TREE),(FREEZE,TREE),(BOOT_FREEZE,BOOT_TREE)):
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
        frozen=SOURCE_FREEZE if p.startswith(SOURCE+"/") else CHAR_RUN_FREEZE if p.startswith(CHAR_RUN+"/") else ADMIT_FREEZE if p.startswith(ADMIT+"/") else BOOT_FREEZE if p==BOOT else FREEZE
        need((p not in pins or pins[p]==h) and sha(blob(parent,p))==sha(blob(frozen,p))==h,"exact new input "+p);pins[p]=h
    need(len(pins)==146,"exact transitive new input count")
    for d,ref in ((SOURCE,SOURCE_FREEZE),(CHAR_RUN,CHAR_RUN_FREEZE),(ADMIT,ADMIT_FREEZE),(DIR,FREEZE)):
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
    for r in (ACTUAL,SOURCE_FREEZE,CHAR_RUN_FREEZE,ADMIT_FREEZE,FREEZE,BOOT_FREEZE):
        values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=DEPTH,"bounded depth512 insufficient")
    t=a+"\n"+"".join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"\n' for r,n in values.items())+b
    # The actual old workflow path is itself a reviewed pin. Rewrite only
    # activation header/scope references, never the pin path in its block.
    a,body,b=splitblock(t,"          cat > ../inputs <<'END'","          END\n          printf")
    need(a.count(TEMPLATE)+b.count(TEMPLATE)==3,"exact prior activation path references")
    t=a.replace(TEMPLATE,NEW)+body+b.replace(TEMPLATE,NEW)
    t=once(t,ACTUAL_MESSAGE,MESSAGE)
    t=once(t,"name: Combined 36 cue-cleared paths and exact records compile","name: E07 two new pure hosts and strict 36-path compile")
    t=once(t,"Verified account, five host outcomes and cue-cleared 36-path exact-record compile","Verified account, two new E07 pure hosts and exact 36-path strict compile")
    t=once(t,f"github.event.before == '{ACTUAL_PARENT}'",f"github.event.before == '{parent}'")
    t=once(t,"          base="+ACTUAL_PARENT,"          base="+parent)
    t=once(t,f'          test "$(git show -s --format=%P HEAD)" = "{ACTUAL_PARENT}"',f'          test "$(git show -s --format=%P HEAD)" = "{parent}"')
    t=once(t,"--depth=256",f"--depth={DEPTH}")
    anchor="          shasum -a 256 -c ../inputs\n"
    prefix=(
      f'          test "$(git ls-tree HEAD -- {NEW} | cut -d\' \' -f1)" = 100644\n'
      f'          git diff --quiet 1cede001a6f0767e31b81f4980e47b206ff31c60 HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
      f'          test "$(git rev-parse {SOURCE_FREEZE}^{{tree}})" = "{SOURCE_TREE}"\n'
      f'          test "$(git rev-parse {FREEZE}^{{tree}})" = "{TREE}"\n'
      f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {SOURCE_FREEZE} -- {SOURCE})\n'
      f'          git ls-tree -r HEAD -- {DIR} | cmp - <(git ls-tree -r {FREEZE} -- {DIR})\n'
      f'          test "$(git rev-parse {CHAR_RUN_FREEZE}^{{tree}})" = "{CHAR_RUN_TREE}"\n'
      f'          test "$(git rev-parse {ADMIT_FREEZE}^{{tree}})" = "{ADMIT_TREE}"\n'
      f'          test "$(git rev-parse {BOOT_FREEZE}^{{tree}})" = "{BOOT_TREE}"\n'
      f'          git ls-tree -r HEAD -- {CHAR_RUN} | cmp - <(git ls-tree -r {CHAR_RUN_FREEZE} -- {CHAR_RUN})\n'
      f'          git ls-tree -r HEAD -- {ADMIT} | cmp - <(git ls-tree -r {ADMIT_FREEZE} -- {ADMIT})\n'
      f'          test -z "$(find {SOURCE} {CHAR_RUN} {ADMIT} {DIR} -type l -print)"\n')
    t=once(t,anchor,anchor+prefix)
    start=f'          python3 -I -B {OLD}/run.py check --ref "$GITHUB_SHA" > ../combined-source-check.log 2>&1 3>&-\n'
    end="          phase=ENCRYPTOR\n"
    a,body,b=splitblock(t,start,end)
    need("THIRD_F04_SOURCE_ONLY PASS" in body and "COMBINED35_D04_EXACT_EXTRACT_ONLY PASS" in body and "COMBINED36_PURGE_SOURCE_ONLY_OK" in body,"actual old source path")
    t=a[:-len(start)]+f'''          python3 -I -B {DIR}/test_run.py . -q > ../e07-admission-runner-regressions.log 2>&1 3>&-
          python3 -I -B {DIR}/run.py check --ref "$GITHUB_SHA" > ../e07-admission-source-check.log 2>&1 3>&-
          test "$(grep -xc 'E07_ADMISSION_36_SOURCE_REGRESSIONS OK' ../e07-admission-source-check.log)" = 1
          printf 'E07_ADMISSION_NEW_SOURCE_AND_RUNNER_REGRESSIONS OK\\nE07_ADMISSION_36_SOURCE_REGRESSIONS OK\\n' >&3
          phase=PREPARE
          python3 -I -B {DIR}/run.py prepare --ref "$GITHUB_SHA" 3>&-
          printf 'E07_ADMISSION_36_SOURCE_ONLY_OK\\n' >&3
'''+b
    t=once(t,f'{OLD}/run.py compile --ref',f'{DIR}/run.py compile --ref')
    oldgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^COMBINED_HOST_FIXTURE (E02-annotation|A06-appearance|A07-progress|D04-removal-focus|A03-rtl-offset) (PASS|FAIL)$|^COMBINED_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    newgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS$|^E07_NEW_HOST (Character|Admission) (PASS|FAIL)$|^E07_ADMISSION_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    t=once(t,oldgrep,newgrep)
    t=once(t,"COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK",MARKER,2)
    anchor=f"          if ! grep -qx '{MARKER}' ../compile.log; then result=fail; fi"
    t=once(t,anchor,f'''          if [[ "$(grep -xc '{MARKER}' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -xc 'E07_CITATION_CHARACTER_BOUNDARY_HOST_OK' ../compile.log)" != 1 || "$(grep -xc 'E07_PROMPT_ADMISSION_HOST_OK' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -xc 'E07_NEW_HOST Character PASS' ../compile.log)" != 1 || "$(grep -xc 'E07_NEW_HOST Admission PASS' ../compile.log)" != 1 || "$(grep -xc 'E07_ADMISSION_STRICT_APP PASS' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -c '^E07_ADMISSION_EXACT36_INPUTS {{' ../compile.log)" != 1 ]]; then result=fail; fi''')
    t=once(t,"combined36-purge-filelist-diagnostics-","e07-admission36-compile-diagnostics-")
    t=t.replace("module-compile-transfer","e07-admission36-transfer").replace("module-compile-failed","e07-admission36-failed")
    # Reuse exact reviewed physical scratch and early encrypted diagnostics.
    boot=blob(BOOT_FREEZE,BOOT).decode();need(sha(boot.encode())==PINS[BOOT],"exact reviewed bootstrap")
    boot=boot.replace("COMBINED39-B-V3-EARLY-1","E07-ADMISSION36-EARLY-1").replace("COMBINED39_B_V3_EARLY_INPUT_DIAGNOSTICS","E07_ADMISSION36_EARLY_INPUT_DIAGNOSTICS")
    boot=boot.replace("combined39-b-host-closure-v3-","e07-admission36-")
    boot=once(boot,'"combined39-runner-regressions.log","closure-regressions.log","combined39-source-check.log","combined39-prepare.log"','"e07-admission-runner-regressions.log","e07-admission-source-check.log","e07-admission-prepare.log"')
    boot=once(boot,'"GROUP_REGRESSIONS","CLOSURE_REGRESSIONS"','"RUNNER_REGRESSIONS"')
    a,_,b=splitblock(t,"          phase=INPUTS\n","          git init -q repo\n")
    t=a[:-len("          phase=INPUTS\n")]+boot+b
    t=once(t,"          # BEGIN PINNED BASELINE ANCESTRY","          done_stage\n          stage ANCESTRY\n          # BEGIN PINNED BASELINE ANCESTRY")
    t=once(t,"          # END PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY\n          done_stage\n          stage PINS")
    t=once(t,"          shasum -a 256 -c ../inputs\n","          shasum -a 256 -c ../inputs\n          done_stage\n          stage PACKAGE_TREES\n")
    start=f"          python3 -I -B {DIR}/test_run.py . -q"
    t=once(t,start,"          done_stage\n          stage RUNNER_REGRESSIONS\n"+start)
    start=f'          python3 -I -B {DIR}/run.py check'
    t=once(t,start,"          done_stage\n          stage SOURCE_CHECK\n"+start)
    t=once(t,"          phase=PREPARE\n","          done_stage\n          stage PREPARE\n")
    t=once(t,f'          python3 -I -B {DIR}/run.py prepare --ref "$GITHUB_SHA" 3>&-\n',f'          python3 -I -B {DIR}/run.py prepare --ref "$GITHUB_SHA" > ../e07-admission-prepare.log 2>&1 3>&-\n          test "$(grep -xc \'E07_ADMISSION_36_SOURCE_ONLY_OK\' ../e07-admission-prepare.log)" = 1\n')
    a,age,b=splitblock(t,"          phase=ENCRYPTOR\n","          phase=FIXTURES_AND_COMPILE\n")
    need("age-v1.3.1-darwin-arm64.tar.gz" in age and "v1.3.1" in age,"exact prior age")
    t=a[:-len("          phase=ENCRYPTOR\n")]+"          done_stage\n          trap 'printf \"%s FAIL\\n\" \"$phase\" >&3' ERR\n"+b
    need(t.count("age-v1.3.1-darwin-arm64.tar.gz")==1 and "export TMPDIR=\"$temp\"" in t,"physical scratch and one pinned encryptor")
    need(t.count(f"{DIR}/run.py compile --ref")==1 and "COMBINED_HOST_FIXTURE" not in t and "workflow_dispatch" not in t and "simctl" not in t and "test-without-building" not in t and "secrets." not in t,"two new hosts and compile-only")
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
    print("E07_ADMISSION36",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("E07_ADMISSION36_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
