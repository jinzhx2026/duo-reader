"""One standalone E06 dependency repair host, dormant."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/e06-chapter-host-dependency-draft"
SOURCE="ci/e06-chapter-host-dependency-draft"
OLD="ci/combined39-e06-b02-f05-a08-compile-draft"
ACTUAL="922ce6d263fb3f6fbbc8596d92365a7570ec26f7"
ACTUAL_TREE="b9942e0fde48b382f1dd550fdc5bb9f7a66c34bc"
ACTUAL_PARENT="a85cd87f08fc307311276a97049c892d3ae426cd"
TEMPLATE=".github/workflows/duo-combined39-e06-b02-f05-a08-strict-compile.yml"
TEMPLATE_SHA="e58f017bd4b5514e85540a5713de4b0d2d31303628131002e7c0b77e5fb6ca7b"
ACTUAL_MESSAGE="Compile exact combined 39 E06 B02 F05 A08 paths and three new host fixtures [duo-combined39-e06-b02-f05-a08-strict-compile]"
SOURCE_FREEZE="f37a9432078a6ac77e05f75cf5f9d5380f5e9a04";SOURCE_TREE="efdfeda0ff7b8e5dbc6c93e4e1a07265dc808e40"
FREEZE="f37a9432078a6ac77e05f75cf5f9d5380f5e9a04";TREE="efdfeda0ff7b8e5dbc6c93e4e1a07265dc808e40"
NEW=".github/workflows/duo-e06-chapter-host-dependency-repair-v1.yml"
MESSAGE="Verify exact E06 chapter host dependency repair only [duo-e06-chapter-host-dependency-repair-v1]"
MARKER="E06_CHAPTER_HOST_DEPENDENCY_REPAIR_OK"
DEPTH=512
PINS={
 TEMPLATE:TEMPLATE_SHA,
 DIR+"/README.md":"5e392320d5b55e61f0b118e4d07942df60648c9675fc15c623cd4048927e1be8",
 DIR+"/run.py":"4d78ebbe64ae54284a8464ffedd6bd1e4cff9302020d6e76eefb9cd8cc1673ad",
 DIR+"/test_run.py":"dd84ee3c486118832a0361eaed433b8f525d74d01bb76b07b11e4622c5469643",
 "DuoReader/ReaderLayout.swift":"bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54",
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
    need(not git("ls-tree",parent,"--",NEW),"new E06 host-only workflow already exists")
    for ref,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE),(FREEZE,TREE)):
        need(git("rev-parse",ref+"^{tree}").decode().strip()==tree,"exact freeze tree")
        git("merge-base","--is-ancestor",ref,parent)
    need(not git("diff","--name-only","1cede001a6f0767e31b81f4980e47b206ff31c60",parent,"--","DuoReader","DuoReaderUITests","Config","Share","project.yml"),"formal scope drift")
    raw=blob(ACTUAL,TEMPLATE);need(sha(raw)==TEMPLATE_SHA,"actual failed combined39 template identity")
    t=raw.decode()
    a,body,b=splitblock(t,"          cat > ../inputs <<'END'","          END\n          printf")
    pins={}
    rows=body.strip("\n").splitlines()
    need(len(rows)==161,"exact prior actual161 pin lines")
    for line in rows:
        m=re.fullmatch(r"          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)",line)
        need(m is not None,"prior actual pin syntax")
        h,p=m.groups();need(p not in pins and sha(blob(ACTUAL,p))==sha(blob(parent,p))==h,"actual prior input drift "+p);pins[p]=h
    for p,h in PINS.items():
        frozen=FREEZE if p.startswith(DIR+"/") else ACTUAL
        need((p not in pins or pins[p]==h) and sha(blob(parent,p))==sha(blob(frozen,p))==h,"exact new input "+p);pins[p]=h
    need(len(pins)==166,"exact transitive new input count")
    for d,ref in ((DIR,FREEZE),):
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
    need(a.count(TEMPLATE)+b.count(TEMPLATE)==4,"exact prior activation path references")
    t=a.replace(TEMPLATE,NEW)+body+b.replace(TEMPLATE,NEW)
    t=once(t,ACTUAL_MESSAGE,MESSAGE)
    t=once(t,"name: Combined 39 E06 B02 F05 A08 paths and strict records compile","name: E06 chapter snapshot host dependency repair only")
    t=once(t,"Verified account, three new hosts and exact 39-path strict compile","Verified account, exact E06 repaired host only")
    t=once(t,f"github.event.before == '{ACTUAL_PARENT}'",f"github.event.before == '{parent}'")
    t=once(t,"          base="+ACTUAL_PARENT,"          base="+parent)
    t=once(t,f'          test "$(git show -s --format=%P HEAD)" = "{ACTUAL_PARENT}"',f'          test "$(git show -s --format=%P HEAD)" = "{parent}"')
    t=once(t,"    timeout-minutes: 150","    timeout-minutes: 60")
    anchor="          shasum -a 256 -c ../inputs\n"
    prefix=(
      f'          test "$(git rev-parse {ACTUAL}^{{tree}})" = "{ACTUAL_TREE}"\n'
      f'          test "$(git rev-parse {FREEZE}^{{tree}})" = "{TREE}"\n'
      f'          git ls-tree -r HEAD -- {DIR} | cmp - <(git ls-tree -r {FREEZE} -- {DIR})\n'
      f'          test -z "$(find {DIR} -type l -print)"\n')
    t=once(t,anchor,anchor+prefix)
    start='          python3 -I -B ci/combined39-e06-b02-f05-a08-compile-draft/test_run.py . -q > ../combined39-runner-regressions.log 2>&1 3>&-\n'
    end="          phase=ENCRYPTOR\n"
    a,body,b=splitblock(t,start,end)
    need("COMBINED39_E06_B02_F05_A08_SOURCE_REGRESSIONS_OK" in body and "/run.py prepare --ref" in body,"actual grouped pretoolchain")
    t=a[:-len(start)]+ f"""          python3 -I -B {DIR}/test_run.py . "$GITHUB_SHA" -q > ../e06-host-repair-regressions.log 2>&1 3>&-
          python3 -I -B {DIR}/run.py check --ref "$GITHUB_SHA" > ../e06-host-repair-source-check.log 2>&1 3>&-
          test "$(grep -xc 'E06_CHAPTER_HOST_DEPENDENCY_SOURCE_ONLY_OK' ../e06-host-repair-source-check.log)" = 1
          printf 'E06_HOST_REPAIR_REGRESSIONS OK\\nE06_CHAPTER_HOST_DEPENDENCY_SOURCE_ONLY_OK\\n' >&3
"""+b
    start="          phase=FIXTURES_AND_COMPILE\n"
    end='      - name: Transfer only encrypted compile diagnostics\n'
    a,body,b=splitblock(t,start,end)
    need("COMBINED39_NEW_HOST" in body and "COMBINED39_STRICT_APP" in body and "PY_DIAGNOSTICS" in body,"actual grouped compiler/transport body")
    t=a[:-len(start)]+f"""          phase=E06_HOST_ONLY
          result=pass
          runner_account=$(/usr/bin/id -un)
          [[ "$runner_account" =~ ^[A-Za-z_][A-Za-z0-9_.-]{{0,63}}$ ]]
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]+$ ]]
          printf 'E06_HOST_ONLY_RUN %s COMMIT %s\\n' "$GITHUB_RUN_ID" "$GITHUB_SHA" > ../host.log
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" \\
            DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer GIT_TERMINAL_PROMPT=0 \\
            python3 -I -B {DIR}/run.py host --ref "$GITHUB_SHA" >> ../host.log 2>&1 3>&- || result=fail
          grep -E '^MODULE (E06-fixture-bytes|ZIP-source-init|ZIP-source-fetch|ZIP-source-checkout|ZIP-module|E06-dependency-repair-compile|E06-dependency-repair-fixture) (BEGIN|OK)$|^E06_DEPENDENCY_REPAIR_HOST (PASS|FAIL)$' ../host.log >&3 || true
          if [[ "$(grep -xc '{MARKER}' ../host.log)" != 1 || "$(grep -xc 'E06_CHAPTER_SNAPSHOT_PROVENANCE_HOST_OK' ../host.log)" != 1 || "$(grep -xc 'E06_DEPENDENCY_REPAIR_HOST PASS' ../host.log)" != 1 ]]; then result=fail; fi
          for step in E06-fixture-bytes ZIP-source-init ZIP-source-fetch ZIP-source-checkout ZIP-module E06-dependency-repair-compile E06-dependency-repair-fixture; do
            if [[ "$(grep -xc "MODULE $step BEGIN" ../host.log)" != 1 || "$(grep -xc "MODULE $step OK" ../host.log)" != 1 ]]; then result=fail; fi
          done
          if grep -qx 'E06_DEPENDENCY_REPAIR_HOST FAIL' ../host.log; then result=fail; fi
          printf 'E06_HOST_ONLY_OUTCOME %s\\n' "$result" >> ../host.log
          phase=DIAGNOSTICS_ENCRYPT
          mkdir -m 700 "$RUNNER_TEMP/e06-chapter-host-repair-transfer"
          python3 -I -B - 3>&- <<'PY_DIAGNOSTICS'
          from pathlib import Path
          import stat
          p=Path('../host.log')
          st=p.lstat()
          if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size<=0: raise SystemExit(1)
          PY_DIAGNOSTICS
          ../age/age --encrypt --recipient "$RECIPIENT" -o "$RUNNER_TEMP/e06-chapter-host-repair-transfer/diagnostics.age" < ../host.log 3>&-
          test -s "$RUNNER_TEMP/e06-chapter-host-repair-transfer/diagnostics.age"
          test -f "$RUNNER_TEMP/e06-chapter-host-repair-transfer/diagnostics.age" && test ! -L "$RUNNER_TEMP/e06-chapter-host-repair-transfer/diagnostics.age"
          printf "ENCRYPTED_E06_HOST_DIAGNOSTICS %s\\n" "$(shasum -a 256 "$RUNNER_TEMP/e06-chapter-host-repair-transfer/diagnostics.age" | cut -d' ' -f1)" >&3
          if [[ "$result" == fail ]]; then touch "$RUNNER_TEMP/e06-chapter-host-repair-failed"; else printf "{MARKER}\\n" >&3; fi
"""+b
    t=once(t,"combined39-new3-strict-compile-diagnostics-","e06-chapter-host-dependency-repair-diagnostics-")
    t=once(t,"/"+ "combined39-new3-transfer/diagnostics.age","/e06-chapter-host-repair-transfer/diagnostics.age")
    t=once(t,"$RUNNER_TEMP/combined39-new3-failed","$RUNNER_TEMP/e06-chapter-host-repair-failed")
    t=once(t,"Transfer only encrypted compile diagnostics","Transfer only encrypted exact host diagnostics")
    t=once(t,"Preserve compile-only outcome","Preserve repaired host outcome")
    need(t.count(f"{DIR}/run.py host --ref")==1 and "/run.py compile --ref" not in t and "/run.py prepare --ref" not in t and "COMBINED39_NEW_HOST" not in t and "COMBINED39_STRICT_APP" not in t and "workflow_dispatch" not in t and "simctl" not in t and "test-without-building" not in t and "secrets." not in t,"corrected E06 host only")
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
    print("E06_HOST_ONLY",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("E06_HOST_ONLY_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
