"""Distinct combined39 D01/E01/E04/E05 new4 strict compile native outer, dormant."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/combined39-d01-e01-e04-e05-compile-draft"
OLD="ci/combined36-purge-filelist-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_PARENT="92a5cc2257dfb3f961ef26aa3b45509b243d1e57"
TEMPLATE=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
TEMPLATE_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
ACTUAL_MESSAGE="Compile combined 36 cue-cleared paths and exact SwiftFileList records [duo-combined36-d04-purge-exact-filelist]"
FREEZE="7db59178f6ee96f2ef3ad4aa970a75d671dcc18e";TREE="c84b3d69ca3acaec09e7c2f5ea93b786f988baef"
NEW=".github/workflows/duo-combined39-d01-e01-e04-e05-strict-compile.yml"
MESSAGE="Compile exact combined 39 D01 E01 E04 E05 paths and four new host fixtures [duo-combined39-d01-e01-e04-e05-strict-compile]"
MARKER="COMBINED39_D01_E01_E04_E05_NEW4_AND_STRICT_APP_OK"
CHECK="COMBINED39_D01_E01_E04_E05_SOURCE_REGRESSIONS_OK"
PREP="COMBINED39_D01_E01_E04_E05_SOURCE_ONLY_OK"
HOST_MARKERS=("D01_VISIBLE_FALLBACK_WIDTH_OK","E01 exact tapped imported row admission OK","E04_STUDY_MOTION_POLICY_OK","E05 truthful local graph scope and progress isolation OK")
HOSTS=("D01","E01","E04","E05")
DEPTH=512
PACKAGES={
 "ci/d01-recent-layout-draft":("50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33","9a074e6d3187614e04182fbf417898f619e39bc9"),
 "ci/d01-recent-36-compile-draft":("4684cd2a7122c6645ff08d50972e7b9168a79f4e","c04b3af57a4716087ab9f4cc39eca9bba4aea5cd"),
 "ci/e01-imported-admission-draft":("50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33","9a074e6d3187614e04182fbf417898f619e39bc9"),
 "ci/e01-imported-36-compile-draft":("4684cd2a7122c6645ff08d50972e7b9168a79f4e","c04b3af57a4716087ab9f4cc39eca9bba4aea5cd"),
 "ci/e04-reduced-motion-draft":("dde3f7abe621ec000d00b658308b454fcd2f3a6f","bd5bb5ea9261a3960ae1bdec89ac21848010ff5e"),
 "ci/e04-motion-38-compile-draft":("50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33","9a074e6d3187614e04182fbf417898f619e39bc9"),
 "ci/e05-scope-caption-draft":("dde3f7abe621ec000d00b658308b454fcd2f3a6f","bd5bb5ea9261a3960ae1bdec89ac21848010ff5e"),
 "ci/e05-scope-37-compile-draft":("50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33","9a074e6d3187614e04182fbf417898f619e39bc9"),
 "ci/combined39-d01-e01-e04-e05-compile-draft":("7db59178f6ee96f2ef3ad4aa970a75d671dcc18e","c84b3d69ca3acaec09e7c2f5ea93b786f988baef"),
}
PINS={
 TEMPLATE:TEMPLATE_SHA,
 "ci/d01-recent-layout-draft/Fixture.swift.in":"b76460ce8b07333abba4a25512b7217209134305d1649e48c5ce22ca1639f66d",
 "ci/d01-recent-layout-draft/README.md":"c8f3db1c5dbb22f9d047b41fc302ee76feb29a851eed02232f10dc2a1de9414a",
 "ci/d01-recent-layout-draft/check.py":"c595549c007ced93bd151147adb174614802675e334907902982dd0eeaef88bb",
 "ci/d01-recent-layout-draft/d01-visible-fallback-after36.patch":"b6a3e14ee1bd5af49171d559ea4cbcc84370aa74fa624b897b8d8a0a6407f5a0",
 "ci/d01-recent-layout-draft/manifest.json":"c76ff77c5faae974acc669eccc954f73c4d0c025381076fb552790a37b945b24",
 "ci/d01-recent-layout-draft/test_check.py":"7d0f7cd8ef2a011406f22815bb4e9fc0d9cc8ecd6d636924ba9af0862d5a840a",
 "ci/d01-recent-36-compile-draft/README.md":"6f6bd7f68576f825b1002f3dddf5ec2a7dd63751862817fde4c229382e7a1d22",
 "ci/d01-recent-36-compile-draft/run.py":"f3350a171818d6df475001c373117624d6e4c0cead0a3a7426395e229cf0cde2",
 "ci/d01-recent-36-compile-draft/test_run.py":"6b082b725333a08a26306906020d1b5d07c4a03c6a81a8515ca5391756b43dbd",
 "ci/e01-imported-admission-draft/AnnotationAdmissionTests.swift":"3b9a0cb0c18c48c7f5ce2fcc26afad447a8ed5592d35278ccd439e40f2a67779",
 "ci/e01-imported-admission-draft/README.md":"402e8bb12988374cb4555574c3dc5b146360189f340c1bf1479a6714832a58bf",
 "ci/e01-imported-admission-draft/imported-annotation-admission.patch":"216f7b373ef4f7255f938b2d77244ccf9f61ecbec961995eee066c9a8f19209c",
 "ci/e01-imported-admission-draft/prepare.py":"581e404ee7f637d9d7023401ffe211ad3cea0bc73a2c1e0ac21d0c3a951818cd",
 "ci/e01-imported-admission-draft/test_source.py":"21853073750a37f7bb618d86f3458d6f8dd910ef55934b28262e5e684365c29b",
 "ci/e01-imported-36-compile-draft/README.md":"409fc906b043be1dbf9e559c4be5ad8053d99dd2c397bca34d3953ca5501951e",
 "ci/e01-imported-36-compile-draft/run.py":"ec1bb472191a0aa2381484336980e79facfb95a3ccdde99589327cd5d7514194",
 "ci/e01-imported-36-compile-draft/test_run.py":"e659bd8e841809e070a5a7d3c7218a15a6f5aa3a330aba69cc7510d1c134a5be",
 "ci/e04-reduced-motion-draft/README.md":"348140390451f10b8f461395a9324a8f1c56774dcce6355b46a781a665529245",
 "ci/e04-reduced-motion-draft/StudyMotionChecks.swift":"b528302e4361707928eb4bbe8efa975db042f470a05ba16ba410fe9ef3699c38",
 "ci/e04-reduced-motion-draft/e04-quiet-motion.patch":"8cfd807a1943643c85a3df6d4b77fd0c124a7aa726ee0180e84fba539396c044",
 "ci/e04-reduced-motion-draft/prepare.py":"6d922b3890d624399ca74f453ba7f850f533c4e83a966b56b1df94e2820928a9",
 "ci/e04-reduced-motion-draft/test_source.py":"b3decf539a8eb14c2cb78b2666eff4f872879e7e84fe5a8ff3c542f5dab3a14f",
 "ci/e04-motion-38-compile-draft/README.md":"fd8a3ae6db792f1a95eeb32ccb1c52dc4220950818d427a27751dca544398c48",
 "ci/e04-motion-38-compile-draft/run.py":"cc744f43b11d4c5506209e61da9c8a472c81057ac9a2034c8ea10df40401f7b4",
 "ci/e04-motion-38-compile-draft/test_run.py":"c319eeae1adb16444df195fe232c8cf56efb4fdf5e934f091ffbe9d5cce11fac",
 "ci/e05-scope-caption-draft/E05ScopeProbe.swift":"6409ba270de8a1da7da39a5f0a073b6f29b158b91fd854770e36d0e183b5a34b",
 "ci/e05-scope-caption-draft/README.md":"665d102469db5f7cd14181660d602af0526fed4a2ac1251b53ac6bdb0c9e58fd",
 "ci/e05-scope-caption-draft/manifest.json":"e89519d82748025f4d10df080ee17571f505d8c2659e4a8c807a55b09249b69e",
 "ci/e05-scope-caption-draft/scope-caption.patch":"0fdb4bd8985d228e6f0501aa7bfda34f790ea79cd83083b22f93221ba2fbd562",
 "ci/e05-scope-caption-draft/test_scope.py":"dc246be7e1e9152765f163d943c1a97ef8c0b46f10d8fdf4fd6d0ce19e51c541",
 "ci/e05-scope-37-compile-draft/README.md":"31075f45720bfad8811a8944428f0226eeb1984d9c4eaf23b074ff7b5f02fc2f",
 "ci/e05-scope-37-compile-draft/run.py":"153f111085573ed6de73221fa824138f91cd93b491edc7b74408fda41509a36e",
 "ci/e05-scope-37-compile-draft/test_run.py":"09a6838cb3ccc7e6aa533c2dd915815947463eb2bb6dec4c773168e7e3d9a36e",
 "ci/combined39-d01-e01-e04-e05-compile-draft/README.md":"d59127c4b2eae4f64875a981ada6d9d65f3233f61ed5e26b5e033550265ed819",
 "ci/combined39-d01-e01-e04-e05-compile-draft/run.py":"7c12ee2d3815df50f3b4313d3063ad3ed995b4ac9efc6b21fb15e920106920a4",
 "ci/combined39-d01-e01-e04-e05-compile-draft/test_run.py":"3ff83701f43e4446f74bfb8aa618a3b86e41bfde493fdbf9fac5b58e9a9e401b",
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
    need(not git("ls-tree",parent,"--",NEW),"new combined39 workflow already exists")
    for ref,tree in dict(((ACTUAL,ACTUAL_TREE),*PACKAGES.values())).items():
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
        frozen=ACTUAL if p==TEMPLATE else PACKAGES[p.rsplit("/",1)[0]][0]
        need((p not in pins or pins[p]==h) and sha(blob(parent,p))==sha(blob(frozen,p))==h,"exact new input "+p);pins[p]=h
    need(len(pins)==163,"exact transitive new input count")
    for d,(ref,_) in PACKAGES.items():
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
    for r in dict.fromkeys((ACTUAL,*(x[0] for x in PACKAGES.values()))):
        values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=DEPTH,"bounded depth512 insufficient")
    t=a+"\n"+"".join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"\n' for r,n in values.items())+b
    # The actual old workflow path is itself a reviewed pin. Rewrite only
    # activation header/scope references, never the pin path in its block.
    a,body,b=splitblock(t,"          cat > ../inputs <<'END'","          END\n          printf")
    need(a.count(TEMPLATE)+b.count(TEMPLATE)==3,"exact prior activation path references")
    t=a.replace(TEMPLATE,NEW)+body+b.replace(TEMPLATE,NEW)
    t=once(t,ACTUAL_MESSAGE,MESSAGE)
    t=once(t,"name: Combined 36 cue-cleared paths and exact records compile","name: Combined 39 D01 E01 E04 E05 paths and strict records compile")
    t=once(t,"Verified account, five host outcomes and cue-cleared 36-path exact-record compile","Verified account, four new hosts and exact 39-path strict compile")
    t=once(t,f"github.event.before == '{ACTUAL_PARENT}'",f"github.event.before == '{parent}'")
    t=once(t,"          base="+ACTUAL_PARENT,"          base="+parent)
    t=once(t,f'          test "$(git show -s --format=%P HEAD)" = "{ACTUAL_PARENT}"',f'          test "$(git show -s --format=%P HEAD)" = "{parent}"')
    t=once(t,"--depth=256",f"--depth={DEPTH}")
    anchor="          shasum -a 256 -c ../inputs\n"
    prefix=(
      f'          test "$(git ls-tree HEAD -- {NEW} | cut -d\' \' -f1)" = 100644\n'
      f'          git diff --quiet 1cede001a6f0767e31b81f4980e47b206ff31c60 HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
      +''.join(f'          test "$(git rev-parse {ref}^{{tree}})" = "{tree}"\n' for ref,tree in dict(((ACTUAL,ACTUAL_TREE),*PACKAGES.values())).items())
      +''.join(f'          git ls-tree -r HEAD -- {d} | cmp - <(git ls-tree -r {ref} -- {d})\n' for d,(ref,_) in PACKAGES.items())
      +f'          test -z "$(find {" ".join(PACKAGES)} -type l -print)"\n')
    t=once(t,anchor,anchor+prefix)
    start=f'          python3 -I -B {OLD}/run.py check --ref "$GITHUB_SHA" > ../combined-source-check.log 2>&1 3>&-\n'
    end="          phase=ENCRYPTOR\n"
    a,body,b=splitblock(t,start,end)
    need("THIRD_F04_SOURCE_ONLY PASS" in body and "COMBINED35_D04_EXACT_EXTRACT_ONLY PASS" in body and "COMBINED36_PURGE_SOURCE_ONLY_OK" in body,"actual old source path")
    t=a[:-len(start)]+f'''          python3 -I -B {DIR}/test_run.py . -q > ../combined39-runner-regressions.log 2>&1 3>&-
          python3 -I -B {DIR}/run.py check --ref "$GITHUB_SHA" > ../combined39-source-check.log 2>&1 3>&-
          test "$(grep -xc '{CHECK}' ../combined39-source-check.log)" = 1
          printf 'COMBINED39_D01_E01_E04_E05_NEW_SOURCE_AND_RUNNER_REGRESSIONS OK\\n{CHECK}\\n' >&3
          phase=PREPARE
          python3 -I -B {DIR}/run.py prepare --ref "$GITHUB_SHA" 3>&-
          printf '{PREP}\\n' >&3
'''+b
    t=once(t,f'{OLD}/run.py compile --ref',f'{DIR}/run.py compile --ref')
    oldgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^COMBINED_HOST_FIXTURE (E02-annotation|A06-appearance|A07-progress|D04-removal-focus|A03-rtl-offset) (PASS|FAIL)$|^COMBINED_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    newgrep="          grep -E '^MODULE [A-Za-z0-9_-]+ (BEGIN|OK)$|^PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS$|^PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS$|^COMBINED39_D01_E01_E04_E05_NEW_HOST (D01|E01|E04|E05) (PASS|FAIL)$|^COMBINED39_D01_E01_E04_E05_STRICT_APP (PASS|FAIL)$' ../compile.log >&3 || true"
    t=once(t,oldgrep,newgrep)
    t=once(t,"COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK",MARKER,2)
    anchor=f"          if ! grep -qx '{MARKER}' ../compile.log; then result=fail; fi"
    gates=[f"          if [[ \"$(grep -xc '{MARKER}' ../compile.log)\" != 1 ]]; then result=fail; fi"]
    for marker,host in zip(HOST_MARKERS,HOSTS):
        gates.append(f"          if [[ \"$(grep -xc '{marker}' ../compile.log)\" != 1 || \"$(grep -xc 'COMBINED39_D01_E01_E04_E05_NEW_HOST {host} PASS' ../compile.log)\" != 1 ]]; then result=fail; fi")
    gates.append("          if [[ \"$(grep -xc 'COMBINED39_D01_E01_E04_E05_STRICT_APP PASS' ../compile.log)\" != 1 || \"$(grep -c '^COMBINED39_D01_E01_E04_E05_EXACT_INPUTS {' ../compile.log)\" != 1 ]]; then result=fail; fi")
    t=once(t,anchor,"\n".join(gates))
    t=once(t,"combined36-purge-filelist-diagnostics-","combined39-d01-e01-e04-e05-new4-strict-compile-diagnostics-")
    t=t.replace("module-compile-transfer","combined39-d01-e01-e04-e05-new4-transfer").replace("module-compile-failed","combined39-d01-e01-e04-e05-new4-failed")
    need(t.count(f"{DIR}/run.py compile --ref")==1 and "COMBINED_HOST_FIXTURE" not in t and "workflow_dispatch" not in t and "simctl" not in t and "test-without-building" not in t and "secrets." not in t,"four new hosts and compile-only")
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
    print("COMBINED39_NEW4",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("COMBINED39_NEW4_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
