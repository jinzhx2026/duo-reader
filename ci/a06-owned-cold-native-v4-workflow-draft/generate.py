"""Distinct A06 V4 exact user precision native workflow; dormant, no activation."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/a06-owned-cold-native-v4-draft"
OLD="ci/a06-owned-cold-native-v3-draft"
PRECISION="ci/a06-precision-step-draft"
FAILED="4895befbd3d3bcb4fd5e54b7b62023e3ce47f5b8"
FAILED_TREE="91dbd2a7b5ec5eb8adb5b24f3ece640f31878544"
FAILED_PARENT="50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33"
TEMPLATE=".github/workflows/duo-a06-owned-real-files-cold-v3.yml"
TEMPLATE_SHA="a9a8baa16715c47254fe462285823b513e144a0b21279ce59c853fa1b9c234ff"
FAILED_MESSAGE="Verify actual A06 owned TXT appearance and exact slider feedback cold persistence V3 [duo-a06-owned-real-files-cold-v3]"
FREEZE="7db59178f6ee96f2ef3ad4aa970a75d671dcc18e";TREE="c84b3d69ca3acaec09e7c2f5ea93b786f988baef"
PRECISION_FREEZE="b086349f3e96e3dce4c37b755276005bcc203709";PRECISION_TREE="57f4bf4343c9619867e2bb10cc1c93218286a6dd"
NEW=".github/workflows/duo-a06-owned-real-files-cold-v4.yml"
MESSAGE="Verify actual A06 owned TXT appearance and one-percent precision steps cold persistence V4 [duo-a06-owned-real-files-cold-v4]"
MARKER="A06_REAL_FILES_COLD_APPEARANCE_V4_PASS"
HOST="A06_PAPER_BRIGHTNESS_PRECISION_HOST_OK"
HOST_SOURCE="A06_PRECISION_HOST_SOURCE 3b469806dab648e5838fd005f1215c12eadeb3413038274de14fd315b61950be"
TRACE="A06 PRECISION STEP GATE OK "
DEPTH=512
PINS={
 TEMPLATE:TEMPLATE_SHA,
 "ci/a06-owned-cold-native-v4-draft/OwnedReadingAppearanceColdTests.swift":"bb7c311ec3802db2247591185076cfa48eea06b11109b75404d06b281e9c7f10",
 "ci/a06-owned-cold-native-v4-draft/README.md":"234d1d0d8c40f7102ae670b5f74ac31ec958e57b30b601162c692d915407a113",
 "ci/a06-owned-cold-native-v4-draft/run.sh":"cac6e6fc7189366358243050a511c584473a3d090dcb3feb2fcaf496326bccf4",
 "ci/a06-owned-cold-native-v4-draft/source_v4.py":"21bec6b2ff311ec1d722b2d4466c54d53859dee31da2ecabc7ac13e09fe55c8b",
 "ci/a06-owned-cold-native-v4-draft/test_v4.py":"aa3cd101926619d5dd58de4c9c1e33460a0b9d226c78c96f6f7d1c08cc1303c4",
 "ci/a06-owned-cold-native-v4-draft/v4.py":"198d1fd8d66018da97614fe69355ae4e921f96aa3aa6fe9cb133de7150b08a5b",
 "ci/a06-precision-step-draft/Fixture.swift.in":"c58bd9dc159ffe78e9f7cd75d794de9d093484cbd113317542d1cdf1aa3f5ec3",
 "ci/a06-precision-step-draft/README.md":"463e94f7c4663f39956bfe5e909a5826625596066ee14c1a9cbba5bea89592b6",
 "ci/a06-precision-step-draft/check.py":"d686507b9f759d4bc1712608d1803fd49c7f408695f4188e446eba5fbc65e9ea",
 "ci/a06-precision-step-draft/manifest.json":"b4863e5d5f0e54054f214fbf38cc081feeed0180dbf46c45c8818a56adb6672f",
 "ci/a06-precision-step-draft/precision.patch":"09c11dc798a5d10302ceb7cd3dc9fca65a46ee5fc513b14932fe8bc57a5879dd",
 "ci/a06-precision-step-draft/test_check.py":"bd5bb4f817a25b4d0e9e3577562044d75ad76546e7dc939aed12e9b8be1f4481",
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def blob(ref,p):
    row=git("ls-tree","-z",ref,"--",p)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",row) is not None,"unsafe input "+p)
    return git("show",ref+":"+p)
def once(t,a,b,count=1):
    need(t.count(a)==count,"exact failed template drift "+a[:70]);return t.replace(a,b)
def splitblock(t,start,end):
    need(t.count(start)==t.count(end)==1,"exact template block");a=t.index(start)+len(start);b=t.index(end,a)
    return t[:a],t[a:b],t[b:]
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(not git("ls-tree",parent,"--",NEW),"new V4 workflow already exists")
    for ref,tree in ((FAILED,FAILED_TREE),(FREEZE,TREE),(PRECISION_FREEZE,PRECISION_TREE)):
        need(git("rev-parse",ref+"^{tree}").decode().strip()==tree,"exact frozen tree")
        git("merge-base","--is-ancestor",ref,parent)
    need(not git("diff","--name-only","1cede001a6f0767e31b81f4980e47b206ff31c60",parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"),"formal scope drift")
    raw=blob(FAILED,TEMPLATE);need(sha(raw)==TEMPLATE_SHA,"exact actual terminal-failed V3 template")
    t=raw.decode()
    a,body,b=splitblock(t,"          cat > ../inputs <<'INPUTS'","          INPUTS\n")
    pins={};rows=body.strip("\n").splitlines();need(len(rows)==125,"exact old V3 125 pin lines")
    for line in rows:
        m=re.fullmatch(r"          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)",line)
        need(m is not None,"old V3 pin syntax")
        h,p=m.groups();need(p not in pins and sha(blob(FAILED,p))==sha(blob(parent,p))==h,"former V3 input drift "+p);pins[p]=h
    for p,h in PINS.items():
        frozen=FAILED if p==TEMPLATE else PRECISION_FREEZE if p.startswith(PRECISION+"/") else FREEZE
        need((p not in pins or pins[p]==h) and sha(blob(parent,p))==sha(blob(frozen,p))==h,"V4 exact new input "+p);pins[p]=h
    need(len(pins)==138,"exact V4 transitive input count")
    for d,ref in ((DIR,FREEZE),(PRECISION,PRECISION_FREEZE)):
        need(git("ls-tree","-r",ref,"--",d)==git("ls-tree","-r",parent,"--",d),"exact V4 package tree "+d)
    t=a+"\n"+"".join(f"          {h}  {p}\n" for p,h in sorted(pins.items()))+b
    a,body,b=splitblock(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY")
    lines=body.strip("\n").splitlines();need(len(lines)%3==0 and len(lines)>=3,"old V3 ancestor block")
    values={}
    for i in range(0,len(lines),3):
        m=re.fullmatch(r"          git cat-file -e ([0-9a-f]{40})\^\{commit\}",lines[i]);need(m is not None,"old ancestor syntax")
        r=m[1];need(r not in values and lines[i+1]==f"          git merge-base --is-ancestor {r} HEAD","old exact ancestry syntax")
        k=re.fullmatch(r'          test "\$\(git rev-list --count '+r+r'\.\.HEAD\)" = "([0-9]+)"',lines[i+2])
        need(k is not None and int(k[1])==int(git("rev-list","--count",r+".."+FAILED)),"actual V3 parent count")
        values[r]=int(git("rev-list","--count",r+".."+parent));git("merge-base","--is-ancestor",r,parent)
    for r in (FAILED,FREEZE,PRECISION_FREEZE):values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=DEPTH,"bounded depth512 insufficient")
    t=a+"\n"+"".join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"\n' for r,n in values.items())+b
    # Prior actual failed workflow path remains itself a pin. Replace only
    # activation references outside the immutable pin block.
    a,body,b=splitblock(t,"          cat > ../inputs <<'INPUTS'","          INPUTS\n")
    need(a.count(TEMPLATE)+b.count(TEMPLATE)==4,"exact previous activation path references")
    t=a.replace(TEMPLATE,NEW)+body+b.replace(TEMPLATE,NEW)
    t=once(t,FAILED_MESSAGE,MESSAGE)
    t=once(t,"name: A06 actual owned TXT appearance and exact slider feedback cold persistence V3","name: A06 actual owned TXT appearance and one-percent precision cold persistence V4")
    t=once(t,f"github.event.before == '{FAILED_PARENT}'",f"github.event.before == '{parent}'")
    t=once(t,"          base="+FAILED_PARENT,"          base="+parent)
    t=once(t,f'          test "$(git show -s --format=%P HEAD)" = "{FAILED_PARENT}"',f'          test "$(git show -s --format=%P HEAD)" = "{parent}"')
    need(t.count(f"--depth={DEPTH}")==1,"exact bounded512 template")
    anchor="          shasum -a 256 -c ../inputs\n"
    extra=""
    for d,ref,tree in ((DIR,FREEZE,TREE),(PRECISION,PRECISION_FREEZE,PRECISION_TREE)):
        extra+=f'          test "$(git rev-parse {ref}^{{tree}})" = "{tree}"\n          git ls-tree -r HEAD -- {d} | cmp - <(git ls-tree -r {ref} -- {d})\n          test -z "$(find {d} -type l -print)"\n'
    t=once(t,anchor,anchor+extra)
    # Replace only the previous V3 regression command. No old host15/feedback
    # rerun, and no Swift fixture execution in the static pretoolchain stage.
    start=f'          python3 -I -B {OLD}/test_v3.py . Tests.test_exact_reconstruct_and_strict_generated_filelist Tests.test_full_feedback_manifest_and_strict_old_gates Tests.test_stall_wrong_direction_infinite_and_false_marker Tests.test_exact_fixture_and_runner_delta -q 3>&-\n'
    t=once(t,start,f'          python3 -I -B {DIR}/test_v4.py . Tests.test_exact_reconstruct_and_strict_generated_filelist Tests.test_full_precision_manifest_and_strict_old_gates Tests.test_every_exact_bound_and_tap_negatives Tests.test_exact_fixture_and_runner_delta -q 3>&-\n')
    t=once(t,"A06_V3_SOURCE_REGRESSIONS OK","A06_V4_SOURCE_REGRESSIONS OK")
    t=once(t,f"{OLD}/source_v3.py prepare --ref",f"{DIR}/source_v4.py prepare --ref")
    t=once(t,"A06_SOURCE_PREPARED a06-owned-real-files-cold-v3 c581d8f075d928143babb3bfc99b7b33e2e77fba75e3472b14617bf86ef3256b",
              "A06_SOURCE_PREPARED a06-owned-real-files-cold-v4 bb7c311ec3802db2247591185076cfa48eea06b11109b75404d06b281e9c7f10")
    t=once(t,f'{OLD}/run.sh "$GITHUB_SHA"',f'{DIR}/run.sh "$GITHUB_SHA"')
    t=once(t,"A06_REAL_FILES_COLD_APPEARANCE_V3_PASS",MARKER)
    t=once(t,"A06_BRIGHTNESS_FEEDBACK_HOST_OK",HOST)
    t=once(t,"A06 SLIDER FEEDBACK GATE OK ",TRACE)
    anchor=f"              test \"$(grep -xc '{HOST}' citation-proof/run.log)\" = 1 || result=fail\n"
    t=once(t,anchor,anchor+f"              test \"$(grep -xc '{HOST_SOURCE}' citation-proof/run.log)\" = 1 || result=fail\n")
    t=t.replace("a06-cold-v3-transfer","a06-cold-v4-transfer").replace("a06-cold-v3-failed","a06-cold-v4-failed").replace("$RUNNER_TEMP/a06-cold-v3.","$RUNNER_TEMP/a06-cold-v4.")
    t=once(t,"name: a06-owned-cold-v3-","name: a06-owned-cold-v4-")
    need(t.count("bash "+DIR+"/run.sh")==1 and t.count("python3 -I -B ci/d09/seal.py")==1 and "test_pure_actual_feedback_swift" not in t and "test_v3.py . Tests." not in t and "workflow_dispatch" not in t and "secrets." not in t,"native V4 only")
    return t,pins,values
def verify(parent,head):
    t,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) and git("show","-s","--format=%P",head).decode().strip()==parent,"exact direct parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact child scope")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==t.encode(),"exact child mode/bytes")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"outside checkout")
    dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x") as f:f.write(t)
    print("A06 V4 NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("A06_V4_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:need(a.out is not None,"outside output required");build(a.parent,a.out)
