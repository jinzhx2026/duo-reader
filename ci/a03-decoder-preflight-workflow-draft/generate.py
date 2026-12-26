"""Minimal distinct A03 phone-only workflow with exact precompiled HEVC decoder."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
OLD_GENERATOR="ci/a03-geometry-workflow-draft/generate_a03_phone_workflow.py"
OLD_SHA="bcfda4ba24b5391473462462fd00f36d11195a7cae5a099b859ca2acffe07979"
OLD_WORKFLOW=".github/workflows/duo-a03-geometry-phone-native.yml"
NEW=".github/workflows/duo-a03-geometry-phone-decoder-preflight.yml"
TITLE="A03 actual RTL phone geometry with exact precompiled HEVC decoder"
MESSAGE="Verify actual A03 unscaled RTL phone geometry with precompiled HEVC decoder [duo-a03-phone-decoder-preflight]"
PRE_DIR="ci/a03-decoder-preflight-draft"
TEST_PARENT="b3ad938dc1978f110277209fa1833790e3e6681b"
PINS={
OLD_GENERATOR:OLD_SHA,
"ci/cancel-decoder-preflight-draft/decoder.py":"26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710",
PRE_DIR+"/README.md":"2a209740472b01823785195f134b18b7605869ea5bb6f9f6c24082203269c67e",
PRE_DIR+"/preflight.py":"72f7bdad499a59a96c95babebfa70552351215a5ff6896a98980713dc67bd0fb",
PRE_DIR+"/test_preflight.py":"cc6e4776fc30561e6c78ccabe7fde4438f06847787fdd4af945cc4c9a8878f3d",
}
def need(ok,why):
    if not ok:raise ValueError(why)
def git(repo,*args):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(repo,ref,path):
    row=git(repo,"ls-tree","-z",ref,"--",path)
    need(re.fullmatch(rb"100644 blob [a-f0-9]{40}\t"+re.escape(path.encode())+rb"\0",row) is not None,"unsafe or missing exact path "+path)
    return git(repo,"show",ref+":"+path)
def replace(text,a,b):
    need(text.count(a)==1,"exact original A03 workflow anchor drift "+a[:60]);return text.replace(a,b)
def render(repo,parent):
    need(re.fullmatch(r"[0-9a-f]{40}",parent) is not None,"exact full SHA required")
    git(repo,"merge-base","--is-ancestor",TEST_PARENT,parent)
    need(not git(repo,"ls-tree",parent,"--",OLD_WORKFLOW,NEW),"prior or new A03 activation already exists")
    for path,want in PINS.items():need(sha(blob(repo,parent,path))==want,"reviewed preflight path drift "+path)
    paths=git(repo,"ls-tree","-r","--name-only",parent,"--",PRE_DIR).decode().splitlines()
    need(set(paths)=={x for x in PINS if x.startswith(PRE_DIR+"/")},"unexpected preflight tree member")
    raw=blob(repo,parent,OLD_GENERATOR)
    original=types.ModuleType("reviewed_a03_generator")
    exec(compile(raw,OLD_GENERATOR,"exec"),original.__dict__)
    original.WORKFLOW=NEW;original.TITLE=TITLE;original.MESSAGE=MESSAGE
    # Keep all old validation/ancestry/depth/route logic, adding only the
    # exact test fixture ancestor used by the preflight regression.
    original.ANCESTORS+=(TEST_PARENT,)
    text=original.render(repo,parent)
    old_path='          shasum -a 256 -c ../inputs\n'
    extra=['          cat > ../preflight-inputs <<\'PREFLIGHT_INPUTS\'']
    extra.extend("          "+h+"  "+p for p,h in sorted(PINS.items()))
    extra.extend(["          PREFLIGHT_INPUTS","          shasum -a 256 -c ../preflight-inputs",
                  "          cat > ../preflight-tree <<'PREFLIGHT_TREE'"])
    exact=git(repo,"ls-tree","-r",parent,"--",PRE_DIR).decode().splitlines()
    extra.extend("          "+x for x in exact)
    extra.extend(["          PREFLIGHT_TREE",f"          git ls-tree -r HEAD -- {PRE_DIR} | cmp - ../preflight-tree",
                  "          test -z \"$(find "+PRE_DIR+" -type l -print)\"",
                  "          test ! -L "+OLD_GENERATOR,
                  "          test ! -L ci/cancel-decoder-preflight-draft/decoder.py"])
    text=replace(text,old_path,old_path+"\n".join(extra)+"\n")
    marker="          printf 'A03_REGRESSIONS OK\\n' >&3\n"
    text=replace(text,marker,f"          python3 -I -B {PRE_DIR}/test_preflight.py . -q 3>&-\n"+marker)
    text=replace(text,"bash ci/a03-geometry-host-draft/run.sh phone 3>&- || result=fail",
                 f"python3 -I -B {PRE_DIR}/preflight.py run-disposable 3>&- || result=fail")
    text=replace(text,"name: a03-geo-phone-"+"$"+"{{ github.run_id }}","name: a03-geo-phone-preflight-"+"$"+"{{ github.run_id }}")
    need(text.count("preflight.py run-disposable")==1 and "run.sh phone" not in text and "run.sh fold" not in text and text.count("ci/a03-geometry-receipt-draft/seal.sh phone")==1,"A03 exact native/receipt route drift")
    return text
def verify(repo,parent,head):
    need(re.fullmatch(r"[0-9a-f]{40}",head) is not None,"exact head required")
    expected=render(repo,parent).encode()
    need(git(repo,"show","-s","--format=%P",head).decode().strip()==parent,"wrong direct parent")
    need(git(repo,"show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"wrong exact trigger")
    need(git(repo,"diff","--no-renames","--name-status",parent,head,"--").decode().strip()=="A\t"+NEW,"wrong exact activation scope")
    need(blob(repo,head,NEW)==expected,"wrong workflow bytes")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",type=Path,required=True);p.add_argument("--parent",required=True);p.add_argument("--verify-head");a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print("A03_PHONE_PREFLIGHT_WORKFLOW_SCOPE_ONLY_OK")
    else:sys.stdout.write(render(a.repo,a.parent))
