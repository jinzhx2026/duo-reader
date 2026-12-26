"""One exact-parent, uninstrumented EPUB return-stage/decoder preflight activation.

Outputs only a newly named workflow, never the worktree. No push or dispatch.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

OLD=".github/workflows/duo-epub-return-ax-fresh-d09.yml"
NEW=".github/workflows/duo-epub-return-preflight-d09.yml"
OLD_SHA="e00cc91d892d801ca7f3c14fc5061f842a952e8d7574e451f8eb5b5a115e01d3"
OLD_ACT="138e749cc43a80818e361800340445b9682680fb"
FIRST_AX="52526299bf815b44eb5fd007b5a7dd2469a52738"
OLD_PARENT="60a8091632d1e1614215ce5a29a60e14fd4cd062"
OLD_MESSAGE="Observe actual EPUB return AX after unassigned activation [duo-epub-ax-fresh]"
MESSAGE="Verify actual EPUB return stage with exact precompiled HEVC decoder [duo-epub-return-preflight]"
COMBINED="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
PRODUCT="1cede001a6f0767e31b81f4980e47b206ff31c60"
CANDIDATE="466f14c8b6797588f83234f1830b2b4a3c2efa52"
CANDIDATE_COMMIT_TREE="04cc1f5ca2364ea63a14598c8cc43fe86820c34c"
BASELINES=(COMBINED,PRODUCT,FIRST_AX,OLD_ACT,CANDIDATE)
PRODUCT_PATHS=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
PRE_DIR="ci/epub-return-preflight-draft"
HELPER_DIR="ci/cancel-decoder-preflight-draft"
TREES={
    PRE_DIR:"3e574ef434ae2d8ddd3a0a6c194fdc7dba918cd3",
    HELPER_DIR:"a4302cd1996e3a2383f3882c2b88c0d7544a8ac9",
}
ADDED={
    PRE_DIR+"/README.md":"320b8b9130e35b6052821db00db14b511b522bfe2e3e0063fadcbf0d5cb4857e",
    PRE_DIR+"/preflight.py":"15668e9ac1dabdac5454c1d64cbb0e67aefc8de3383a4bf0d1598955bb548662",
    PRE_DIR+"/test_preflight.py":"7f1b1f2f01283bb2dbbc2fc9568e91fd54089d5bffae592a8d294cdc2cb3882e",
    HELPER_DIR+"/README.md":"d576b98e3f422136705e9bd9741ed878969d10b71cfe18e18038edb66053d838",
    HELPER_DIR+"/decoder.py":"26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710",
    HELPER_DIR+"/run.sh":"6737ed3eec1c104434161303ab8421117ebcb975af55f394128b808aaa2e8b74",
    HELPER_DIR+"/test_decoder.py":"fc134f4d622bc4ef718a01ba04f0b1974571cb3cffc50c1119b301ab3b6d843d",
    OLD:OLD_SHA,
}
SUPPORT=("ci/d09","ci/epub-d09","ci/epub-return-controls","ci/format-candidates",
         "ci/start-ab","ci/epub-ax-workflow-draft")
SHARED="ci/epub-d09/run.sh"
TEST="ci/epub-d09/EPUBRootTests.swift"
SHARED_SHA="d9497e74290ebc9b9c1333a517860d7c74f29485f86437a4b044951692de519b"
TEST_SHA="08974b677712118207f285e2422f404f49163a6e60657a7f94d8cfc3346ce3ed"
CASE="DuoReaderUITests/EPUBRootTests/testExportEPUBSpineAndReopen"

def git(*args): return subprocess.check_output(["git",*args])
def blob(ref,path): return git("show",ref+":"+path)
def digest(raw): return hashlib.sha256(raw).hexdigest()
def exactly(s,a,b,n=1):
    if s.count(a)!=n: raise RuntimeError("reviewed template drift: "+repr(a[:90]))
    return s.replace(a,b)
def regular(ref,path):
    row=git("ls-tree",ref,"--",path).decode().splitlines()
    if len(row)!=1 or not re.fullmatch(r"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(path),row[0]):
        raise RuntimeError("not a regular pinned blob: "+path)
    return blob(ref,path)
def tree(ref,path):
    return git("rev-parse",ref+":"+path).decode().strip()

def ancestry(parent):
    if git("rev-parse","--is-shallow-repository").strip()!=b"false":
        raise RuntimeError("full local history required")
    values={}
    for ref in BASELINES:
        git("cat-file","-e",ref+"^{commit}")
        git("merge-base","--is-ancestor",ref,parent)
        values[ref]=int(git("rev-list","--count",ref+".."+parent))
    return values
def choose_depth(values):
    if set(values)!=set(BASELINES) or any(type(n) is not int or n<0 for n in values.values()):
        raise RuntimeError("invalid baseline distances")
    for n in (128,256):
        if max(values.values())+2<=n:return n
    raise RuntimeError("required ancestry exceeds bounded fetch")

def pins(wf):
    match=re.search(r"(?m)^          cat > ../inputs <<'END'\n(.*?)^          END$",wf,re.S|re.M)
    if not match: raise RuntimeError("missing historical ledger")
    rows={}
    for line in match.group(1).splitlines():
        m=re.fullmatch(r"          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)",line)
        if not m or m[2] in rows:raise RuntimeError("malformed ledger")
        rows[m[2]]=m[1]
    return rows

OLD_NATIVE='''            GIT_TERMINAL_PROMPT=0 bash ci/epub-ax-workflow-draft/return_ax_run.sh --return-ax 3>&- || result=fail
          if [[ "$result" == pass ]]; then
            python3 -I -B ci/d09_original_gate.py --case '''+CASE+''' >> citation-proof/run.log 2>&1 3>&- || result=fail
          fi
'''
NEW_NATIVE='''            GIT_TERMINAL_PROMPT=0 python3 -I -B ci/epub-return-preflight-draft/preflight.py run-disposable 3>&- || result=fail
          if [[ "$result" == pass ]]; then
            # Wrapper already ran the exact strict original gate once.
            # Check only its successful log markers, before unchanged seal.
            python3 -I -B - 3>&- <<'PY_RETURN_PROOF' || result=fail
          import re, sys
          from pathlib import Path
          sys.path.insert(0, "ci/d09")
          import d09
          log = d09.evidence_file(Path("citation-proof/run.log"), 8 << 20).decode(errors="replace")
          d09.require(len(re.findall(r"^D09 epub-return-stage-ready [0-9.]+$", log, re.M)) == 1, "missing/duplicate return stage")
          d09.require(log.splitlines().count("D09 EPUB DECODER_PREFLIGHT_ORDER_AND_BINDING_OK") == 1, "missing/duplicate decoder binding")
          d09.require(len(re.findall(r"^D09 ORIGINAL SAMPLE GATE OK ", log, re.M)) == 1, "missing/duplicate strict original gate")
          PY_RETURN_PROOF
          fi
'''
def build(parent,out):
    if not re.fullmatch(r"[a-f0-9]{40}",parent) or git("rev-parse",parent).decode().strip()!=parent:
        raise RuntimeError("exact full parent required")
    values=ancestry(parent); depth=choose_depth(values)
    if git("ls-tree",parent,"--",NEW):raise RuntimeError("activation already exists")
    if git("show","-s","--format=%T",CANDIDATE).decode().strip()!=CANDIDATE_COMMIT_TREE:
        raise RuntimeError("candidate commit tree drift")
    template=regular(parent,OLD)
    if digest(template)!=OLD_SHA or template!=regular(OLD_ACT,OLD):
        raise RuntimeError("historical fresh activation drift")
    if git("diff","--name-only",PRODUCT,parent,"--",*PRODUCT_PATHS):
        raise RuntimeError("formal product drift")
    if git("diff","--name-only",OLD_ACT,parent,"--",*SUPPORT):
        raise RuntimeError("historical support tree drift")
    for path,want in TREES.items():
        if tree(parent,path)!=want:raise RuntimeError("candidate/helper tree drift: "+path)
    old=pins(template.decode())
    if len(old)!=53 or old.get(SHARED)!=SHARED_SHA or old.get(TEST)!=TEST_SHA or set(old)&set(ADDED):
        raise RuntimeError("historical runner/test/ledger drift")
    inputs=dict(old,**ADDED)
    for path,want in inputs.items():
        if digest(regular(parent,path))!=want:raise RuntimeError("pinned input drift: "+path)
    wf=exactly(template.decode(),"name: D09 fresh EPUB return AX diagnostic on iPhone 17",
               "name: D09 actual EPUB return stage and precompiled decoder on iPhone 17")
    # Old path is used only in trigger and exact scope, not the old ledger.
    wf=exactly(wf,OLD,NEW,3)
    wf=exactly(wf,OLD_PARENT,parent,3)
    wf=exactly(wf,OLD_MESSAGE,MESSAGE)
    wf=exactly(wf,"--depth=128 ",f"--depth={depth} ")
    start=wf.index("          # BEGIN PINNED BASELINE ANCESTRY")
    end=wf.index("          # END PINNED BASELINE ANCESTRY",start)
    block=["          # BEGIN PINNED BASELINE ANCESTRY"]
    for ref,count in values.items():
        block.extend([f"          git cat-file -e {ref}^{{commit}}",
                      f"          git merge-base --is-ancestor {ref} HEAD",
                      f'          test "$(git rev-list --count {ref}..HEAD)" = "{count+1}"'])
    wf=wf[:start]+"\n".join(block)+"\n"+wf[end:]
    additions="".join(f"          {h}  {p}\n" for p,h in sorted(ADDED.items()))
    wf=exactly(wf,"          END\n          printf",additions+"          END\n          printf")
    # Preserve exact formal product tree identities and two dormant support
    # tree identities, independently of all per-file hash checks.
    trees=dict((p,tree(PRODUCT,p)) for p in PRODUCT_PATHS);trees.update(TREES)
    checks="".join(f'          test "$(git rev-parse HEAD:{p})" = "{h}"\n' for p,h in trees.items())
    wf=exactly(wf,"          shasum -a 256 -c ../inputs\n",checks+"          shasum -a 256 -c ../inputs\n")
    wf=exactly(wf,"ci/test_d09_original_gate.py -type l -print)",f"ci/test_d09_original_gate.py {PRE_DIR} {HELPER_DIR} -type l -print)")
    wf=exactly(wf,"          printf 'EPUB_AX_REGRESSIONS OK\\n' >&3",
       f"          python3 -I -B -m unittest discover -s {HELPER_DIR} -v 3>&-\n"
       f"          python3 -I -B -m unittest discover -s {PRE_DIR} -v 3>&-\n"
       "          printf 'EPUB_RETURN_PREFLIGHT_REGRESSIONS OK\\n' >&3")
    wf=exactly(wf,OLD_NATIVE,NEW_NATIVE)
    if wf.count("github.run_attempt == '1'")!=1 or OLD_MESSAGE in wf or f"paths: [{NEW}]" not in wf:
        raise RuntimeError("fresh event fence drift")
    if "bash ci/epub-ax-workflow-draft/return_ax_run.sh" in wf or "ci/d09_original_gate.py --case" in wf:
        raise RuntimeError("old observer or duplicate strict gate")
    # The wrapper owns the sole strict gate; historical seal and host setup are
    # byte-for-byte unmodified.
    oldtext=template.decode()
    if wf.split("phase=TOOLCHAIN",1)[1].split("phase=NATIVE",1)[0]!=oldtext.split("phase=TOOLCHAIN",1)[1].split("phase=NATIVE",1)[0] or wf.split("phase=SEAL",1)[1]!=oldtext.split("phase=SEAL",1)[1]:
        raise RuntimeError("toolchain or seal drift")
    out=out.resolve()
    repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    if out==repo or repo in out.parents:raise RuntimeError("output must be outside checkout")
    target=out/NEW
    for component in (out/".github",out/".github/workflows"):
        if component.is_symlink():raise RuntimeError("unsafe output path")
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(wf)
    print("parent",parent,"path",NEW,"message",MESSAGE)
    print("depth",depth,"parent distances",values,"pins",len(inputs),"workflow",digest(wf.encode()))
    return target

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();build(a.parent,a.out)
