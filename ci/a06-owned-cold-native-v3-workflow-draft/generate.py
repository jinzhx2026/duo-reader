"""Distinct A06 V3 exact feedback native workflow; dormant, no activation."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR="ci/a06-owned-cold-native-v3-draft"
OLD="ci/a06-owned-cold-native-draft"
OLD2="ci/a06-owned-cold-native-v2-draft"
FAILED="1ff317b94f95b86d3de131d162b1b682451848d7"
FAILED_TREE="6e2e558621f3eb3786dd5e50d9a4499084e6ca59"
FAILED_PARENT="60809a1d722c8ac40fde4351e8fe1af5db111162"
TEMPLATE=".github/workflows/duo-a06-owned-real-files-cold-v2.yml"
TEMPLATE_SHA="fef7b79245534771e1290cb42003dd4f8eee9b39d66a3802d803bb17a50e51f6"
FAILED_MESSAGE="Verify actual A06 owned TXT appearance and cold persistence V2 [duo-a06-owned-real-files-cold-v2]"
FREEZE="dde3f7abe621ec000d00b658308b454fcd2f3a6f";TREE="bd5bb5ea9261a3960ae1bdec89ac21848010ff5e"
NEW=".github/workflows/duo-a06-owned-real-files-cold-v3.yml"
MESSAGE="Verify actual A06 owned TXT appearance and exact slider feedback cold persistence V3 [duo-a06-owned-real-files-cold-v3]"
MARKER="A06_REAL_FILES_COLD_APPEARANCE_V3_PASS"
DEPTH=512
PINS={
 TEMPLATE:TEMPLATE_SHA,
 DIR+"/OwnedBrightnessFeedback.swift":"1c05502264fe9576fb1f6d817f23e6ea951500eab9c32a0ca9064b015cb0d0e5",
 DIR+"/OwnedBrightnessFeedbackChecks.swift":"5e8c8494b0dbaeead2495d06fa591da1974d6988b35355cdd2a9fb131001a3b3",
 DIR+"/OwnedReadingAppearanceColdTests.swift":"c581d8f075d928143babb3bfc99b7b33e2e77fba75e3472b14617bf86ef3256b",
 DIR+"/README.md":"d3fab098c7cd0be0ebc0cdb7dafa8f672c0c21f4969925a49173c118c5da68ff",
 DIR+"/run.sh":"64806dae7ea7aa21d20aa82a255fe19e022b02d08ffe451353b4dc3bd2fb385a",
 DIR+"/source_v3.py":"ab9ed213987f5fcccf70c065ebac9c684464bb37a02baf26fe87738c2dd44ec0",
 DIR+"/test_v3.py":"dcfd3866287decd964cd6241740958feca70e641e16f0e34c1daa11f8a9346a4",
 DIR+"/v3.py":"a8d00d73970f4680abad642f712d8e85b4e58075493e110492d81423eba724e0",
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
    need(not git("ls-tree",parent,"--",NEW),"new V3 workflow already exists")
    for ref,tree in ((FAILED,FAILED_TREE),(FREEZE,TREE)):
        need(git("rev-parse",ref+"^{tree}").decode().strip()==tree,"exact frozen tree")
        git("merge-base","--is-ancestor",ref,parent)
    need(not git("diff","--name-only","1cede001a6f0767e31b81f4980e47b206ff31c60",parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"),"formal scope drift")
    raw=blob(FAILED,TEMPLATE);need(sha(raw)==TEMPLATE_SHA,"exact actual terminal-failed V2 template")
    t=raw.decode()
    a,body,b=splitblock(t,"          cat > ../inputs <<'INPUTS'","          INPUTS\n")
    pins={};rows=body.strip("\n").splitlines();need(len(rows)==116,"exact old V2 116 pin lines")
    for line in rows:
        m=re.fullmatch(r"          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)",line)
        need(m is not None,"old V2 pin syntax")
        h,p=m.groups();need(p not in pins and sha(blob(FAILED,p))==sha(blob(parent,p))==h,"former V2 input drift "+p);pins[p]=h
    for p,h in PINS.items():
        need((p not in pins or pins[p]==h) and sha(blob(parent,p))==sha(blob(FREEZE,p))==h,"V3 exact new input "+p);pins[p]=h
    need(len(pins)==125,"exact V3 transitive input count")
    need(git("ls-tree","-r",FREEZE,"--",DIR)==git("ls-tree","-r",parent,"--",DIR),"exact V3 package tree")
    t=a+"\n"+"".join(f"          {h}  {p}\n" for p,h in sorted(pins.items()))+b
    a,body,b=splitblock(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY")
    lines=body.strip("\n").splitlines();need(len(lines)%3==0 and len(lines)>=3,"old V2 ancestor block")
    values={}
    for i in range(0,len(lines),3):
        m=re.fullmatch(r"          git cat-file -e ([0-9a-f]{40})\^\{commit\}",lines[i]);need(m is not None,"old ancestor syntax")
        r=m[1];need(r not in values and lines[i+1]==f"          git merge-base --is-ancestor {r} HEAD","old exact ancestry syntax")
        k=re.fullmatch(r'          test "\$\(git rev-list --count '+r+r'\.\.HEAD\)" = "([0-9]+)"',lines[i+2])
        need(k is not None and int(k[1])==int(git("rev-list","--count",r+".."+FAILED)),"actual V2 parent count")
        values[r]=int(git("rev-list","--count",r+".."+parent));git("merge-base","--is-ancestor",r,parent)
    for r in (FAILED,FREEZE):values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=DEPTH,"bounded depth512 insufficient")
    t=a+"\n"+"".join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"\n' for r,n in values.items())+b
    # Prior actual failed workflow path remains itself a pin. Replace only
    # activation references outside the immutable pin block.
    a,body,b=splitblock(t,"          cat > ../inputs <<'INPUTS'","          INPUTS\n")
    need(a.count(TEMPLATE)+b.count(TEMPLATE)==4,"exact previous activation path references")
    t=a.replace(TEMPLATE,NEW)+body+b.replace(TEMPLATE,NEW)
    t=once(t,FAILED_MESSAGE,MESSAGE)
    t=once(t,"name: A06 actual owned TXT appearance and cold persistence V2","name: A06 actual owned TXT appearance and exact slider feedback cold persistence V3")
    t=once(t,f"github.event.before == '{FAILED_PARENT}'",f"github.event.before == '{parent}'")
    t=once(t,"          base="+FAILED_PARENT,"          base="+parent)
    t=once(t,f'          test "$(git show -s --format=%P HEAD)" = "{FAILED_PARENT}"',f'          test "$(git show -s --format=%P HEAD)" = "{parent}"')
    t=once(t,"--depth=256",f"--depth={DEPTH}")
    anchor="          shasum -a 256 -c ../inputs\n"
    t=once(t,anchor,anchor+f'          test "$(git rev-parse {FREEZE}^{{tree}})" = "{TREE}"\n          git ls-tree -r HEAD -- {DIR} | cmp - <(git ls-tree -r {FREEZE} -- {DIR})\n          test -z "$(find {DIR} -type l -print)"\n')
    # V3 source checker exercises exact previous full original/cold gate
    # and new feedback proof. Only explicit static/metadata tests here;
    # optional actual pure Swift runs once in private native log pre-create.
    start=f'          python3 -I -B {OLD}/test_candidate.py . -q 3>&-\n'
    end="          phase=CANDIDATE\n"
    a,body,b=splitblock(t,start,end)
    need(f"{OLD2}/test_v2.py . -q" in body and "A06_V2_SOURCE_REGRESSIONS OK" in body,"exact old V2 preflight source block")
    t=a[:-len(start)]+f'''          python3 -I -B {DIR}/test_v3.py . Tests.test_exact_reconstruct_and_strict_generated_filelist Tests.test_full_feedback_manifest_and_strict_old_gates Tests.test_stall_wrong_direction_infinite_and_false_marker Tests.test_exact_fixture_and_runner_delta -q 3>&-
          printf "A06_V3_SOURCE_REGRESSIONS OK\\n" >&3
'''+b
    t=once(t,f"{OLD}/source.py prepare --ref",f"{DIR}/source_v3.py prepare --ref")
    t=once(t,"A06_SOURCE_PREPARED a06-owned-real-files-cold-v1 966f35890c70c2c0e5177de361b86840515fdb3c03f4b5d63d9857b54f95cff2",
              "A06_SOURCE_PREPARED a06-owned-real-files-cold-v3 c581d8f075d928143babb3bfc99b7b33e2e77fba75e3472b14617bf86ef3256b")
    t=once(t,f"{OLD2}/run.sh \"$GITHUB_SHA\"",f"{DIR}/run.sh \"$GITHUB_SHA\"")
    t=once(t,"A06_REAL_FILES_COLD_APPEARANCE_V2_PASS",MARKER)
    anchor='              test "$(grep -c \'^A06 ORIGINAL SPAN PLAUSIBILITY OK \' citation-proof/run.log)" = 1 || result=fail\n'
    t=once(t,anchor,anchor+'''              test "$(grep -xc 'A06_BRIGHTNESS_FEEDBACK_HOST_OK' citation-proof/run.log)" = 1 || result=fail
              test "$(grep -c '^A06 SLIDER FEEDBACK GATE OK ' citation-proof/run.log)" = 1 || result=fail
''')
    t=t.replace("a06-cold-v2-transfer","a06-cold-v3-transfer").replace("a06-cold-v2-failed","a06-cold-v3-failed").replace("$RUNNER_TEMP/a06-cold-v2.","$RUNNER_TEMP/a06-cold-v3.")
    t=once(t,"name: a06-owned-cold-v2-","name: a06-owned-cold-v3-")
    need(t.count("bash "+DIR+"/run.sh")==1 and t.count("python3 -I -B ci/d09/seal.py")==1 and "test_pure_actual_feedback_swift" not in t and "workflow_dispatch" not in t and "secrets." not in t,"native V3 only")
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
    print("A06 V3 NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"one mode");verify(a.parent,a.verify_head);print("A06_V3_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:need(a.out is not None,"outside output required");build(a.parent,a.out)
