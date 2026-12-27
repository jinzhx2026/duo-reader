"""Dormant independent group37 optimization outer; sole F03 host, strict App."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/combined37-b10-c-d10-f03-compile-draft"
OLD="ci/combined36-purge-filelist-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_PARENT="92a5cc2257dfb3f961ef26aa3b45509b243d1e57"
TEMPLATE=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
TEMPLATE_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
ACTUAL_MESSAGE="Compile combined 36 cue-cleared paths and exact SwiftFileList records [duo-combined36-d04-purge-exact-filelist]"
SOURCE="226cae75d6d1144993e5d08d6ae1812d5e6ab1ea"
SOURCE_TREE="8d56ac14549d661157cc9c097b18ba10463f800d"
FREEZE="e76bcc85b3da95b699cd3c037d0e49ee4b19e6b0"
TREE="200fafbb87f776b82349dc6439c29e89c5cfbd9e"
BOOT="ci/combined39-b-early-diagnostics-v3-draft/bootstrap.txt"
BOOT_SHA="2c496197eafc14d64a58978945d6d4238711d4013811382fdcc693269cf23c4a"
BOOT_FREEZE="00ec7470f84fe617cc4ff4787e0ddf0b47e31405"
BOOT_TREE="c3336da6372f8c1d5d6b99c1b32a0a365df162c3"
NEW=".github/workflows/duo-combined37-b10-c-d10-f03-strict-compile.yml"
MESSAGE="Compile exact combined 37 B10 C-preview D10 F03 with one new host [duo-combined37-b10-c-d10-f03-strict-compile]"
MARKER="COMBINED37_B10_C_D10_F03_NEW1_AND_STRICT_APP_OK"
HOST="F03_COLD_COUNT_SOURCE_REPARSE_OK"
CHECK="COMBINED37_B10_C_D10_F03_SOURCE_REGRESSIONS_OK"
PREP="COMBINED37_B10_C_D10_F03_SOURCE_ONLY_OK"
DEPTH=512
PINS={
 TEMPLATE:TEMPLATE_SHA,
 BOOT:BOOT_SHA,
 "DuoReader/ClosingJacket.swift":"9717458bb842db7ceaeb6740cf5224a173c7ce6a2925898149601793d2839abb",
 "ci/b10-closing-quiet-draft/README.md":"a7e490cd840d23fe65d8bc073dfa560529d878577634177dddde53796ab32273",
 "ci/b10-closing-quiet-draft/closing-quiet.patch":"aa2b43b2c666d03442f687854adddaecc07312e0398b50267bb38d82783875ad",
 "ci/b10-closing-quiet-draft/test_source.py":"52d012006133b5bd75012677a0e52c1262248f290663eb26a5c66b69635a588b",
 "ci/c-preview-lifecycle-draft/README.md":"62fbf1195785b18b52537e84e59b1e10d7ae5cf809bc58d3e00a5476b1a660a6",
 "ci/c-preview-lifecycle-draft/preview-route-loss.patch":"b10257baea6d2e7d5f4aa2d14ec7698939bd6ca1c5ecc34210865956c293af1b",
 "ci/c-preview-lifecycle-draft/test_source.py":"84f747f68060776dcaeae930e970209bd2c0631cb897f9a05cec67c8ba3a41ae",
 "ci/d10-history-boundary-draft/README.md":"3f31c6c6a094238e42afa022243e6f52a74d8301400edc2474fca7626d73a1ba",
 "ci/d10-history-boundary-draft/check.py":"00376dc6d82a17d099f10e5c367cffb9d34a3ef180ab55d8cbc82803e0833f50",
 "ci/d10-history-boundary-draft/history-boundary.patch":"5b976685bfa26a73368e9a5b742ca07de64f5fb83a49902ad6432e9ffc1e5168",
 "ci/d10-history-boundary-draft/test_check.py":"6102a5284089a3756d814a68a54eda12930ca705cb675dae0213bdd57916a615",
 "ci/f03-cold-count-draft/ColdCountCheck.swift":"56a3515d9c7fa1e729d720a6ba358efaea85d9a1ed70dc237dcab22ed3cdbf03",
 "ci/f03-cold-count-draft/README.md":"2772ccae2c9537e003ccff6bcd863b14b53aeef45f15bf99474f63c077c4c735",
 "ci/f03-cold-count-draft/cold-count.patch":"4eda8ff6d7a704abb31b477ca33cc7607bb87dc287b0d4c039cc313f37eb07c2",
 "ci/f03-cold-count-draft/test_cold_count.py":"3e49c33c6c2ba240548075169da685ee59c14b4c86f25039b85dd74e3dba3af9",
 DIR+"/README.md":"6570b0d8af4323d9fcad335c807cf39c055f9003d4d7cef7b555246a200370cf",
 DIR+"/run.py":"6dd52b539ebee2d54a07f2d2d73771f60a9f019f066026a231f21aaafd801e5c",
 DIR+"/test_run.py":"bdeecc410efeafcae65c89a0a5016caa1df7524c426655a07ad582fd29373b8f",
}
PACKAGES={d:SOURCE for d in ("ci/b10-closing-quiet-draft","ci/c-preview-lifecycle-draft","ci/d10-history-boundary-draft","ci/f03-cold-count-draft")}
PACKAGES[DIR]=FREEZE
PACKAGES[BOOT.rsplit("/",1)[0]]=BOOT_FREEZE
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=90)
def blob(ref,p):
    need(re.fullmatch(rb"100(?:644|755) blob [0-9a-f]{40}\t"+re.escape(p.encode())+rb"\0",git("ls-tree","-z",ref,"--",p)) is not None,"exact tracked blob "+p)
    return git("show",ref+":"+p)
def once(t,a,b,count=1):
    need(t.count(a)==count,"exact actual template drift "+a[:90]);return t.replace(a,b)
def block(t,start,end):
    need(t.count(start)==t.count(end)==1,"exact template block");a=t.index(start)+len(start);b=t.index(end,a);return t[:a],t[a:b],t[b:]
def boot_source(raw):
    need(sha(raw)==BOOT_SHA,"exact reviewed V3 bootstrap")
    s=raw.decode()
    s=once(s,'names=("input-journal","inputs.log","combined39-runner-regressions.log","closure-regressions.log","combined39-source-check.log","combined39-prepare.log")',
        'names=("input-journal","inputs.log","combined37-runner-regressions.log","combined37-source-check.log","combined37-prepare.log")')
    s=once(s,'allowed=("FETCH","ANCESTRY","PINS","PACKAGE_TREES","GROUP_REGRESSIONS","CLOSURE_REGRESSIONS","SOURCE_CHECK","PREPARE")',
        'allowed=("FETCH","ANCESTRY","PINS","PACKAGE_TREES","GROUP_REGRESSIONS","SOURCE_CHECK","PREPARE")')
    s=once(s,"COMBINED39-B-V3-EARLY-1","COMBINED37-OPT-EARLY-1")
    s=once(s,"COMBINED39_B_V3_EARLY_INPUT_DIAGNOSTICS","COMBINED37_OPT_EARLY_INPUT_DIAGNOSTICS")
    s=once(s,"combined39-b-host-closure-v3-transfer","combined37-optimization-transfer")
    s=once(s,"combined39-b-host-closure-v3-failed","combined37-optimization-failed")
    return s
def render(parent):
    need(re.fullmatch("[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(not git("ls-tree",parent,"--",NEW),"new workflow already exists")
    for ref,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE,SOURCE_TREE),(FREEZE,TREE),(BOOT_FREEZE,BOOT_TREE)):
        git("merge-base","--is-ancestor",ref,parent);need(git("rev-parse",ref+"^{tree}").decode().strip()==tree,"exact frozen input")
    need(not git("diff","--name-only","1cede001a6f0767e31b81f4980e47b206ff31c60",parent,"--","DuoReader","DuoReaderUITests","Config","Share","project.yml"),"formal scope drift")
    raw=blob(ACTUAL,TEMPLATE);need(sha(raw)==TEMPLATE_SHA,"exact actual successful template");t=raw.decode()
    a,body,b=block(t,"          cat > ../inputs <<'END'","          END\n          printf")
    pins={}
    for line in body.strip("\n").splitlines():
        m=re.fullmatch(r"          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)",line);need(m is not None,"exact prior pin syntax")
        h,p=m.groups();need(p not in pins and sha(blob(ACTUAL,p))==sha(blob(parent,p))==h,"actual prior input drift "+p);pins[p]=h
    need(len(pins)==126,"exact old126")
    for p,h in PINS.items():
        ref=ACTUAL if p==TEMPLATE or p.startswith("DuoReader/") else BOOT_FREEZE if p==BOOT else FREEZE if p.startswith(DIR+"/") else SOURCE
        need((p not in pins or pins[p]==h) and sha(blob(parent,p))==sha(blob(ref,p))==h,"exact frozen new input "+p);pins[p]=h
    need(len(pins)==146,"exact transitive pin count")
    for d,ref in PACKAGES.items():
        need(git("ls-tree","-r",parent,"--",d)==git("ls-tree","-r",ref,"--",d),"exact frozen package "+d)
    t=a+"\n"+"".join(f"          {h}  {p}\n" for p,h in sorted(pins.items()))+b
    a,body,b=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY")
    lines=body.strip("\n").splitlines();need(len(lines)%3==0,"exact old ancestry")
    values={}
    for i in range(0,len(lines),3):
        m=re.fullmatch(r"          git cat-file -e ([0-9a-f]{40})\^\{commit\}",lines[i]);need(m is not None,"old ancestor syntax")
        r=m[1];need(r not in values and lines[i+1]==f"          git merge-base --is-ancestor {r} HEAD","old ancestor gate")
        k=re.fullmatch(r'          test "\$\(git rev-list --count '+r+r'\.\.HEAD\)" = "([0-9]+)"',lines[i+2])
        need(k is not None and int(k[1])==int(git("rev-list","--count",r+".."+ACTUAL)),"old exact ancestor count")
        git("merge-base","--is-ancestor",r,parent);values[r]=int(git("rev-list","--count",r+".."+parent))
    for r in (ACTUAL,SOURCE,FREEZE,BOOT_FREEZE):values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=DEPTH,"bounded depth512")
    t=a+"\n"+"".join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"\n' for r,n in values.items())+b
    a,body,b=block(t,"          cat > ../inputs <<'END'","          END\n          printf")
    need(a.count(TEMPLATE)+b.count(TEMPLATE)==3,"exact path trigger refs")
    t=a.replace(TEMPLATE,NEW)+body+b.replace(TEMPLATE,NEW)
    t=once(t,ACTUAL_MESSAGE,MESSAGE)
    t=once(t,"name: Combined 36 cue-cleared paths and exact records compile","name: Combined 37 B10 C-preview D10 F03 strict compile")
    t=once(t,"Verified account, five host outcomes and cue-cleared 36-path exact-record compile","Verified account, one new F03 host and strict 37-path App compile")
    t=once(t,"github.event.before == '"+ACTUAL_PARENT+"'","github.event.before == '"+parent+"'")
    t=once(t,"          base="+ACTUAL_PARENT,"          base="+parent)
    t=once(t,'          test "$(git show -s --format=%P HEAD)" = "'+ACTUAL_PARENT+'"','          test "$(git show -s --format=%P HEAD)" = "'+parent+'"')
    t=once(t,"--depth=256","--depth=512")
    a,_,b=block(t,"          phase=INPUTS\n","          git init -q repo\n")
    t=a[:-len("          phase=INPUTS\n")]+boot_source(blob(BOOT_FREEZE,BOOT))+b
    t=once(t,"          # BEGIN PINNED BASELINE ANCESTRY","          done_stage\n          stage ANCESTRY\n          # BEGIN PINNED BASELINE ANCESTRY")
    t=once(t,"          # END PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY\n          done_stage\n          stage PINS")
    anchor="          shasum -a 256 -c ../inputs\n"
    prefix=("          done_stage\n          stage PACKAGE_TREES\n"+
        f'          test "$(git ls-tree HEAD -- {NEW} | cut -d\' \' -f1)" = 100644\n'+
        '          git diff --quiet 1cede001a6f0767e31b81f4980e47b206ff31c60 HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'+
        "".join(f'          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in ((ACTUAL,ACTUAL_TREE),(SOURCE,SOURCE_TREE),(FREEZE,TREE),(BOOT_FREEZE,BOOT_TREE)))+
        "".join(f"          git ls-tree -r HEAD -- {d} | cmp - <(git ls-tree -r {ref} -- {d})\n" for d,ref in PACKAGES.items())+
        f'          test -z "$(find {" ".join(PACKAGES)} -type l -print)"\n')
    t=once(t,anchor,anchor+prefix)
    start=f'          python3 -I -B {OLD}/run.py check --ref "$GITHUB_SHA" > ../combined-source-check.log 2>&1 3>&-\n'
    end="          phase=FIXTURES_AND_COMPILE\n"
    a,body,b=block(t,start,end);need("phase=ENCRYPTOR" in body and "THIRD_F04_SOURCE_ONLY PASS" in body and "COMBINED36_PURGE_SOURCE_ONLY_OK" in body,"old source+age block")
    t=a[:-len(start)]+f'''          done_stage
          stage GROUP_REGRESSIONS
          python3 -I -B {DIR}/test_run.py . "$GITHUB_SHA" -q > ../combined37-runner-regressions.log 2>&1 3>&-
          done_stage
          stage SOURCE_CHECK
          python3 -I -B {DIR}/run.py check --ref "$GITHUB_SHA" > ../combined37-source-check.log 2>&1 3>&-
          test "$(grep -Fxc '{CHECK}' ../combined37-source-check.log)" = 1
          printf '{CHECK}\\n' >&3
          done_stage
          stage PREPARE
          python3 -I -B {DIR}/run.py prepare --ref "$GITHUB_SHA" > ../combined37-prepare.log 2>&1 3>&-
          test "$(grep -Fxc '{PREP}' ../combined37-prepare.log)" = 1
          printf '{PREP}\\n' >&3
          done_stage
          trap 'printf "%s FAIL\\n" "$phase" >&3' ERR
'''+b
    t=once(t,f"{OLD}/run.py compile --ref",f"{DIR}/run.py compile --ref")
    oldgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^COMBINED_HOST_FIXTURE (E02-annotation|A06-appearance|A07-progress|D04-removal-focus|A03-rtl-offset) (PASS|FAIL)$|^COMBINED_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    newgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS$|^COMBINED37_B10_C_D10_F03_NEW_HOST F03 (PASS|FAIL)$|^COMBINED37_B10_C_D10_F03_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    t=once(t,oldgrep,newgrep)
    t=once(t,"COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK",MARKER,2)
    anchor=f"          if ! grep -qx '{MARKER}' ../compile.log; then result=fail; fi"
    t=once(t,anchor,f'''          if [[ "$(grep -Fxc '{MARKER}' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -Fxc '{HOST}' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -Fxc 'COMBINED37_B10_C_D10_F03_NEW_HOST F03 PASS' ../compile.log)" != 1 || "$(grep -Fxc 'COMBINED37_B10_C_D10_F03_STRICT_APP PASS' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -c '^COMBINED37_B10_C_D10_F03_EXACT_INPUTS {{' ../compile.log)" != 1 ]]; then result=fail; fi''')
    t=once(t,"combined36-purge-filelist-diagnostics-","combined37-optimization-strict-compile-diagnostics-")
    t=t.replace("module-compile-transfer","combined37-optimization-transfer").replace("module-compile-failed","combined37-optimization-failed")
    need(t.count(f"{DIR}/run.py compile --ref")==1 and t.count("age-v1.3.1-darwin-arm64.tar.gz")==1 and "COMBINED_HOST_FIXTURE" not in t and "workflow_dispatch" not in t and "simctl" not in t and "test-without-building" not in t and "test_actual_swift" not in t and "secrets." not in t,"sole F03 host/compile only")
    return t,pins,values
def verify(parent,head):
    t,_,_=render(parent)
    need(re.fullmatch("[0-9a-f]{40}",head) and git("show","-s","--format=%P",head).decode().strip()==parent,"exact direct parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head).decode().strip()=="A\t"+NEW and git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==t.encode(),"exact sole workflow child")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"external output")
    file=out/NEW;file.parent.mkdir(parents=True,exist_ok=True)
    with file.open("x") as f:f.write(t)
    print("COMBINED37_B10_C_D10_F03_OUTER",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("COMBINED37_B10_C_D10_F03_WORKFLOW_SCOPE_ONLY_OK")
    else:need(a.out is not None,"output required");build(a.parent,a.out)
