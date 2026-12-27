"""Distinct E05 one new host fixture and strict37 compile workflow, dormant."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/e05-scope-37-compile-draft"
SOURCE="ci/e05-scope-caption-draft"
OLD="ci/combined36-purge-filelist-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_PARENT="92a5cc2257dfb3f961ef26aa3b45509b243d1e57"
TEMPLATE=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
TEMPLATE_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
ACTUAL_MESSAGE="Compile combined 36 cue-cleared paths and exact SwiftFileList records [duo-combined36-d04-purge-exact-filelist]"
SOURCE_FREEZE="dde3f7abe621ec000d00b658308b454fcd2f3a6f";SOURCE_TREE="bd5bb5ea9261a3960ae1bdec89ac21848010ff5e"
FREEZE="50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33";TREE="9a074e6d3187614e04182fbf417898f619e39bc9"
NEW=".github/workflows/duo-e05-scope-strict37-compile.yml"
MESSAGE="Compile E05 truthful graph scope and strict 37 paths [duo-e05-scope-strict37-compile]"
MARKER="E05_SCOPE_37_STRICT_COMPILE_ONLY OK"
DEPTH=512
PINS={
 TEMPLATE:TEMPLATE_SHA,
 'DuoReader/LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8',
 'ci/e05-scope-37-compile-draft/README.md':'31075f45720bfad8811a8944428f0226eeb1984d9c4eaf23b074ff7b5f02fc2f',
 'ci/e05-scope-37-compile-draft/run.py':'153f111085573ed6de73221fa824138f91cd93b491edc7b74408fda41509a36e',
 'ci/e05-scope-37-compile-draft/test_run.py':'09a6838cb3ccc7e6aa533c2dd915815947463eb2bb6dec4c773168e7e3d9a36e',
 'ci/e05-scope-caption-draft/E05ScopeProbe.swift':'6409ba270de8a1da7da39a5f0a073b6f29b158b91fd854770e36d0e183b5a34b',
 'ci/e05-scope-caption-draft/README.md':'665d102469db5f7cd14181660d602af0526fed4a2ac1251b53ac6bdb0c9e58fd',
 'ci/e05-scope-caption-draft/manifest.json':'e89519d82748025f4d10df080ee17571f505d8c2659e4a8c807a55b09249b69e',
 'ci/e05-scope-caption-draft/scope-caption.patch':'0fdb4bd8985d228e6f0501aa7bfda34f790ea79cd83083b22f93221ba2fbd562',
 'ci/e05-scope-caption-draft/test_scope.py':'dc246be7e1e9152765f163d943c1a97ef8c0b46f10d8fdf4fd6d0ce19e51c541',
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
    need(not git("ls-tree",parent,"--",NEW),"new E05 workflow already exists")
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
    need(len(pins)==135,"exact transitive new input count")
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
    t=once(t,"name: Combined 36 cue-cleared paths and exact records compile","name: E05 truthful graph scope and strict 37-path compile")
    t=once(t,"Verified account, five host outcomes and cue-cleared 36-path exact-record compile","Verified account, one new E05 host and exact 37-path strict compile")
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
    t=a[:-len(start)]+f'''          python3 -I -B {SOURCE}/test_scope.py . -q > ../e05-source-regressions.log 2>&1 3>&-
          python3 -I -B {DIR}/test_run.py . -q > ../e05-runner-regressions.log 2>&1 3>&-
          python3 -I -B {DIR}/run.py check --ref "$GITHUB_SHA" > ../e05-source-check.log 2>&1 3>&-
          test "$(grep -xc 'E05_SCOPE_37_SOURCE_REGRESSIONS OK' ../e05-source-check.log)" = 1
          printf 'E05_NEW_SOURCE_AND_RUNNER_REGRESSIONS OK\\nE05_SCOPE_37_SOURCE_REGRESSIONS OK\\n' >&3
          phase=PREPARE
          python3 -I -B {DIR}/run.py prepare --ref "$GITHUB_SHA" 3>&-
          printf 'E05_SCOPE_37_SOURCE_ONLY_OK\\n' >&3
'''+b
    t=once(t,f'{OLD}/run.py compile --ref',f'{DIR}/run.py compile --ref')
    oldgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^COMBINED_HOST_FIXTURE (E02-annotation|A06-appearance|A07-progress|D04-removal-focus|A03-rtl-offset) (PASS|FAIL)$|^COMBINED_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    newgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS$|^E05_SCOPE_HOST (PASS|FAIL)$|^E05_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    t=once(t,oldgrep,newgrep)
    t=once(t,"COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK",MARKER,2)
    anchor=f"          if ! grep -qx '{MARKER}' ../compile.log; then result=fail; fi"
    t=once(t,anchor,f'''          if [[ "$(grep -xc '{MARKER}' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -xc 'E05 truthful local graph scope and progress isolation OK' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -xc 'E05_SCOPE_HOST PASS' ../compile.log)" != 1 || "$(grep -xc 'E05_STRICT_APP PASS' ../compile.log)" != 1 ]]; then result=fail; fi
          if [[ "$(grep -c '^E05_EXACT37_INPUTS {{' ../compile.log)" != 1 ]]; then result=fail; fi''')
    t=once(t,"combined36-purge-filelist-diagnostics-","e05-scope37-compile-diagnostics-")
    t=t.replace("module-compile-transfer","e05-scope37-transfer").replace("module-compile-failed","e05-scope37-failed")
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
    print("E05_SCOPE37",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("E05_SCOPE37_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
