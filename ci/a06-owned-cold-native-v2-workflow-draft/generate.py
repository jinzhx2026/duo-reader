"""Distinct exact A06 V2 native workflow; dormant generator, no activation."""
import argparse,hashlib,re,subprocess as sp,types
from pathlib import Path
DIR="ci/a06-owned-cold-native-v2-draft"
OLD="ci/a06-owned-cold-native-draft"
OLDGEN="ci/a06-owned-cold-workflow-draft/generate.py"
OLDGEN_SHA="590c5c864f4abd4321cf87b8434332d5eb2b040eb2e2a5e061e8196f3e9d935f"
FREEZE="92a5cc2257dfb3f961ef26aa3b45509b243d1e57";TREE="679d4f1fc31b8c6e65b81a1942c2cec4ad814385"
ACTUAL_TEMPLATE=".github/workflows/duo-a03-geometry-phone-rtl-logical-offset-rebind.yml"
ACTUAL_REF="26a01e2faa2836e9228d44a634b0fdc85d7fb3b9"
ACTUAL_SHA="ab241d574fd18a923c7363f2a54e7c97e0a9c18bbf83dd870ad019da4e7827a6"
NEW=".github/workflows/duo-a06-owned-real-files-cold-v2.yml"
MESSAGE="Verify actual A06 owned TXT appearance and cold persistence V2 [duo-a06-owned-real-files-cold-v2]"
MARKER="A06_REAL_FILES_COLD_APPEARANCE_V2_PASS"
CASE="DuoReaderUITests/OwnedReadingAppearanceTests/testRealFilesTXTSharedAppearanceCold"
PINS={
 OLDGEN:OLDGEN_SHA,ACTUAL_TEMPLATE:ACTUAL_SHA,
 DIR+"/README.md":"d9d76761a047370172e321391e255b90853b7f70d8fdfb47ec2665c30e2e3c07",
 DIR+"/run.sh":"b87df612f206840dbbb0722a49c2ac92612252750f56c9ad76f4b32c3ca8ff07",
 DIR+"/test_v2.py":"a0d6226502258f8dcc7794c5127b8fa8907c5c9d6b5e396b9b9f5d8b1afc7e47",
 DIR+"/v2.py":"62ad8c09d08d40b73a285568ecb9488710589ee6955c8d4d64761604bbb5d170",
 "ci/strict-swift-filelist-draft/filelist.py":"920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d",
 "ci/test_d09_original_gate.py":"b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8",
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(["git","--no-replace-objects",*a],timeout=60)
def blob(ref,p):
    row=git("ls-tree","-z",ref,"--",p)
    need(re.fullmatch(rb"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",row) is not None,"unsafe input "+p)
    return git("show",ref+":"+p)
def once(s,a,b):
    need(s.count(a)==1,"exact old workflow drift "+a[:60]);return s.replace(a,b)
def block(s,a,b,body):
    need(s.count(a)==s.count(b)==1,"exact old block");i=s.index(a)+len(a);j=s.index(b,i);return s[:i]+body+s[j:]
def render(parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) and git("rev-parse",parent).decode().strip()==parent,"exact parent")
    need(git("rev-parse","--is-shallow-repository").strip()==b"false","complete generator history")
    need(not git("ls-tree",parent,"--",NEW),"new workflow already exists")
    need(git("rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"V2 frozen tree")
    for r in (FREEZE,ACTUAL_REF):git("merge-base","--is-ancestor",r,parent)
    for p,h in PINS.items():need(sha(blob(parent,p))==sha(blob(FREEZE,p))==h,"frozen V2 input "+p)
    need(git("ls-tree","-r",parent,"--",DIR)==git("ls-tree","-r",FREEZE,"--",DIR),"exact V2 package tree")
    old=types.ModuleType("reviewed_a06_v1_generator");old.__file__=OLDGEN;exec(compile(blob(parent,OLDGEN),OLDGEN,"exec"),old.__dict__)
    old.NEW=NEW;old.MESSAGE=MESSAGE;old.TITLE="A06 actual owned TXT appearance and cold persistence V2"
    need(old.CASE==CASE,"unchanged actual import and cold XCTest")
    t,pins,values=old.render(parent);need(len(pins)==108,"exact former transitive pins")
    for p,h in PINS.items():
        need(p not in pins or pins[p]==h,"V2 transitive pin conflict "+p);pins[p]=h
    for r in (FREEZE,ACTUAL_REF):values[r]=int(git("rev-list","--count",r+".."+parent))
    need(max(values.values())+2<=256,"bounded depth256 insufficient")
    ancestry="\n"+"".join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n+1}"\n' for r,n in values.items())
    t=block(t,"          # BEGIN PINNED BASELINE ANCESTRY","          # END PINNED BASELINE ANCESTRY",ancestry)
    t=block(t,"          cat > ../inputs <<'INPUTS'","          INPUTS\n","\n"+"".join(f"          {h}  {p}\n" for p,h in sorted(pins.items())))
    anchor="          shasum -a 256 -c ../inputs\n"
    t=once(t,anchor,anchor+f'          test "$(git rev-parse {FREEZE}^{{tree}})" = "{TREE}"\n          git ls-tree -r HEAD -- {DIR} | cmp - <(git ls-tree -r {FREEZE} -- {DIR})\n          test -z "$(find {DIR} -type l -print)"\n')
    anchor=f"          python3 -I -B {OLD}/test_candidate.py . -q 3>&-\n"
    t=once(t,anchor,anchor+f'          python3 -I -B {DIR}/test_v2.py . -q 3>&-\n          printf "A06_V2_SOURCE_REGRESSIONS OK\\n" >&3\n')
    actual=blob(ACTUAL_REF,ACTUAL_TEMPLATE).decode();need(sha(actual.encode())==ACTUAL_SHA,"actual A03 fallback source")
    export="          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n";phase="          phase=TOOLCHAIN\n"
    fallback=actual.split(export,1)[1].split(phase,1)[0]
    need(fallback=='          if [[ ! -d "$DEVELOPER_DIR" ]]; then\n            export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer\n          fi\n',"actual Xcode fallback drift")
    t=once(t,export+phase,export+fallback+phase)
    t=t.replace("a06-cold-transfer","a06-cold-v2-transfer").replace("a06-cold-failed","a06-cold-v2-failed").replace("$RUNNER_TEMP/a06-cold.","$RUNNER_TEMP/a06-cold-v2.")
    t=once(t,"name: a06-owned-cold-","name: a06-owned-cold-v2-")
    t=once(t,f'bash {OLD}/run.sh "$GITHUB_SHA"',f'bash {DIR}/run.sh "$GITHUB_SHA"')
    t=once(t,"A06_REAL_FILES_COLD_APPEARANCE_PASS",MARKER)
    sample='              test "$(grep -c \'^D09 ORIGINAL SAMPLE GATE OK \' citation-proof/run.log)" = 1 || result=fail\n'
    t=once(t,sample,sample+'              test "$(grep -c \'^A06 ORIGINAL SPAN PLAUSIBILITY OK \' citation-proof/run.log)" = 1 || result=fail\n')
    need(t.count("bash "+DIR+"/run.sh")==1 and t.count("python3 -I -B ci/d09/seal.py")==1 and "workflow_dispatch" not in t and "secrets." not in t and "run.py compile" not in t,"native only")
    return t,pins,values
def verify(parent,head):
    text,_,_=render(parent)
    need(re.fullmatch(r"[0-9a-f]{40}",head) and git("show","-s","--format=%P",head).decode().strip()==parent,"exact child parent")
    need(git("show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"exact trigger")
    need(git("diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"exact child path")
    need(git("ls-tree",head,"--",NEW).startswith(b"100644 blob ") and blob(head,NEW)==text.encode(),"exact child mode/bytes")
def build(parent,out):
    t,pins,values=render(parent);out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    need(out!=repo and repo not in out.parents,"output outside checkout")
    target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(t)
    print("A06 V2 NATIVE",parent,len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--out",type=Path);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:
        need(a.out is None,"choose verify or output");verify(a.parent,a.verify_head);print("A06_V2_NATIVE_WORKFLOW_SCOPE_ONLY_OK")
    else:
        need(a.out is not None,"outside output required");build(a.parent,a.out)
