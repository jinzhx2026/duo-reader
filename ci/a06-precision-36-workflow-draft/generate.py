"""Distinct A06 precision one new host fixture and strict36 compile workflow, dormant."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/a06-precision-36-compile-draft"
SOURCE="ci/a06-precision-step-draft"
OLD="ci/combined36-purge-filelist-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_PARENT="92a5cc2257dfb3f961ef26aa3b45509b243d1e57"
TEMPLATE=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
TEMPLATE_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
ACTUAL_MESSAGE="Compile combined 36 cue-cleared paths and exact SwiftFileList records [duo-combined36-d04-purge-exact-filelist]"
SOURCE_FREEZE="b086349f3e96e3dce4c37b755276005bcc203709";SOURCE_TREE="57f4bf4343c9619867e2bb10cc1c93218286a6dd"
FREEZE="7db59178f6ee96f2ef3ad4aa970a75d671dcc18e";TREE="c84b3d69ca3acaec09e7c2f5ea93b786f988baef"
NEW=".github/workflows/duo-a06-brightness-precision-strict36-compile.yml"
MESSAGE="Compile A06 brightness precision and strict 36 paths [duo-a06-brightness-precision-strict36-compile]"
MARKER="A06_BRIGHTNESS_PRECISION_36_STRICT_COMPILE_ONLY OK"
DEPTH=512
PINS={
 TEMPLATE:TEMPLATE_SHA,
 'ci/a06-precision-step-draft/Fixture.swift.in':'c58bd9dc159ffe78e9f7cd75d794de9d093484cbd113317542d1cdf1aa3f5ec3',
 'ci/a06-precision-step-draft/README.md':'463e94f7c4663f39956bfe5e909a5826625596066ee14c1a9cbba5bea89592b6',
 'ci/a06-precision-step-draft/check.py':'d686507b9f759d4bc1712608d1803fd49c7f408695f4188e446eba5fbc65e9ea',
 'ci/a06-precision-step-draft/manifest.json':'b4863e5d5f0e54054f214fbf38cc081feeed0180dbf46c45c8818a56adb6672f',
 'ci/a06-precision-step-draft/precision.patch':'09c11dc798a5d10302ceb7cd3dc9fca65a46ee5fc513b14932fe8bc57a5879dd',
 'ci/a06-precision-step-draft/test_check.py':'bd5bb4f817a25b4d0e9e3577562044d75ad76546e7dc939aed12e9b8be1f4481',
 'ci/a06-precision-36-compile-draft/README.md':'66652af80c6e8048436b38716872b9a554ed3aa4476202a2e9421c2353b30fa8',
 'ci/a06-precision-36-compile-draft/run.py':'ffa4f305fa60b319ad963ec29c77fa6b3ca5d73819da17f68b48a84b1457d227',
 'ci/a06-precision-36-compile-draft/test_run.py':'a3eccc98680bcc76b5a4abd499c2e42b27c1983efadc299c01cabe97fccfd0d8',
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
    need(not git("ls-tree",parent,"--",NEW),"new A06 precision workflow already exists")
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
        frozen=SOURCE_FREEZE if p.startswith(SOURCE+"/") or p.startswith("DuoReader/") else FREEZE
        need((p not in pins or pins[p]==h) and sha(blob(parent,p))==sha(blob(frozen,p))==h,"exact new input "+p);pins[p]=h
    need(len(pins)==136,"exact transitive new input count")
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
    t=once(t,"name: Combined 36 cue-cleared paths and exact records compile","name: A06 brightness precision and strict 36-path compile")
    t=once(t,"Verified account, five host outcomes and cue-cleared 36-path exact-record compile","Verified account, one new A06 precision host and exact 36-path strict compile")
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
      f'          test -z "$(find {SOURCE} {DIR} -type l -print)"\n')
    t=once(t,anchor,anchor+prefix)
    start=f'          python3 -I -B {OLD}/run.py check --ref "$GITHUB_SHA" > ../combined-source-check.log 2>&1 3>&-\n'
    end="          phase=ENCRYPTOR\n"
    a,body,b=splitblock(t,start,end)
    need("THIRD_F04_SOURCE_ONLY PASS" in body and "COMBINED35_D04_EXACT_EXTRACT_ONLY PASS" in body and "COMBINED36_PURGE_SOURCE_ONLY_OK" in body,"actual old source path")
    t=a[:-len(start)]+f'''          python3 -I -B {DIR}/test_run.py . -q > ../a06-precision-runner-regressions.log 2>&1 3>&-
          python3 -I -B {DIR}/run.py check --ref "$GITHUB_SHA" > ../a06-precision-source-check.log 2>&1 3>&-
          test "$(grep -xc 'A06_BRIGHTNESS_PRECISION_36_SOURCE_REGRESSIONS OK' ../a06-precision-source-check.log)" = 1
          printf 'A06_PRECISION_NEW_SOURCE_AND_RUNNER_REGRESSIONS OK\\nA06_BRIGHTNESS_PRECISION_36_SOURCE_REGRESSIONS OK\\n' >&3
          phase=PREPARE
          python3 -I -B {DIR}/run.py prepare --ref "$GITHUB_SHA" 3>&-
          printf 'A06_BRIGHTNESS_PRECISION_36_SOURCE_ONLY_OK\\n' >&3
'''+b
    t=once(t,f'{OLD}/run.py compile --ref',f'{DIR}/run.py compile --ref')
    oldgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^COMBINED_HOST_FIXTURE (E02-annotation|A06-appearance|A07-progress|D04-removal-focus|A03-rtl-offset) (PASS|FAIL)$|^COMBINED_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    newgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS$|^A06_PRECISION_HOST (PASS|FAIL)$|^A06_PRECISION_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    t=once(t,oldgrep,newgrep)
    t=once(t,"COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK",MARKER,2)
    anchor=f"          if ! grep -qx '{MARKER}' ../compile.log; then result=fail; fi"
    t=once(t,anchor,f'''          if [[ "$(grep -xc '{MARKER}' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -xc 'A06_PAPER_BRIGHTNESS_PRECISION_HOST_OK' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -xc 'A06_PRECISION_HOST PASS' ../compile.log)" != 1 || "$(grep -xc 'A06_PRECISION_STRICT_APP PASS' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -c '^A06_PRECISION_EXACT36_INPUTS {{' ../compile.log)" != 1 ]]; then result=fail; fi''')
    t=once(t,"combined36-purge-filelist-diagnostics-","a06-precision36-compile-diagnostics-")
    t=t.replace("module-compile-transfer","a06-precision36-transfer").replace("module-compile-failed","a06-precision36-failed")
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
    print("A06_PRECISION36",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("A06_PRECISION36_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
