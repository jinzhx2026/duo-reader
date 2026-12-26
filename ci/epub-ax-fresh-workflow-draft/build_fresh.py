"""Emit one fresh, first-attempt EPUB AX workflow from exact historical activation.

No pushes, native dispatches, changes to the existing workflow, or product edits.
Run from full repository root with --parent <exact current commit> --out <private directory>.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

OLD = ".github/workflows/duo-epub-return-ax-d09.yml"
NEW = ".github/workflows/duo-epub-return-ax-fresh-d09.yml"
OLD_SHA = "135f575f55b889bb81c064acba7728de39ae30adc53c1b11ebaddcc374cb704b"
OLD_ACT = "52526299bf815b44eb5fd007b5a7dd2469a52738"
OLD_PARENT = "1e80ba4881446cff6761b99a93b7a0b11f23c0d9"
OLD_MESSAGE = "Observe actual EPUB return accessibility without bypass [duo-epub-ax]"
MESSAGE = "Observe actual EPUB return AX after unassigned activation [duo-epub-ax-fresh]"
COMBINED = "de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
PRODUCT = "1cede001a6f0767e31b81f4980e47b206ff31c60"
BASELINES = (COMBINED, PRODUCT, OLD_ACT)
SUPPORT = ("ci/d09","ci/epub-d09","ci/epub-return-controls","ci/format-candidates",
           "ci/start-ab","ci/epub-ax-workflow-draft")
RUNNER = "ci/epub-ax-workflow-draft/return_ax_run.sh"
RUN_SHA = "7383e1a2c507c572345486076eb0de9420d70457ed2296918fc906eeb1decef8"
SHARED = "ci/epub-d09/run.sh"
SHARED_SHA = "d9497e74290ebc9b9c1333a517860d7c74f29485f86437a4b044951692de519b"
CASE = "DuoReaderUITests/EPUBRootTests/testExportEPUBSpineAndReopen"

def git(*args):
    return subprocess.check_output(["git",*args])

def blob(ref,path):
    return git("show",ref+":"+path)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def exactly(s,a,b,n=1):
    if s.count(a)!=n:
        raise RuntimeError("historical workflow drift: "+repr(a[:100]))
    return s.replace(a,b)

def regular_blob(ref,path):
    rows=git("ls-tree",ref,"--",path).decode().splitlines()
    if len(rows)!=1 or not re.fullmatch(r"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(path),rows[0]):
        raise RuntimeError("not exact regular input: "+path)
    return blob(ref,path)

def choose_depth(values):
    if set(values)!=set(BASELINES) or any(type(v) is not int or v<0 for v in values.values()):
        raise RuntimeError("invalid baseline distances")
    for n in (128,256):
        if max(values.values())+2<=n:
            return n
    raise RuntimeError("history exceeds bounded fetch; review")

def ancestry(parent):
    if git("rev-parse","--is-shallow-repository").strip()!=b"false":
        raise RuntimeError("full local history required")
    distances={}
    for ref in BASELINES:
        git("cat-file","-e",ref+"^{commit}")
        git("merge-base","--is-ancestor",ref,parent)
        distances[ref]=int(git("rev-list","--count",ref+".."+parent))
    return distances

def historical_pins(wf):
    match=re.search(r"(?m)^          cat > ../inputs <<'END'\n(.*?)^          END$",wf,re.S|re.M)
    if not match:
        raise RuntimeError("historical input ledger unavailable")
    result={}
    for row in match.group(1).splitlines():
        found=re.fullmatch(r"          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)",row)
        if not found or found[2] in result:
            raise RuntimeError("invalid historical input ledger")
        result[found[2]]=found[1]
    if len(result)!=52 or result.get(RUNNER)!=RUN_SHA or result.get(SHARED)!=SHARED_SHA:
        raise RuntimeError("historical runner/ledger drift")
    return result

def build(parent,out):
    if not re.fullmatch(r"[a-f0-9]{40}",parent) or git("rev-parse",parent).decode().strip()!=parent:
        raise RuntimeError("exact full parent required")
    distances=ancestry(parent)
    depth=choose_depth(distances)
    if git("ls-tree",parent,"--",NEW):
        raise RuntimeError("fresh activation already exists")
    old=regular_blob(parent,OLD)
    if digest(old)!=OLD_SHA or regular_blob(OLD_ACT,OLD)!=old:
        raise RuntimeError("historical workflow not unchanged")
    if git("diff","--name-only",PRODUCT,parent,"--","DuoReader","Config","Share","DuoReaderUITests","project.yml"):
        raise RuntimeError("verified product changed")
    if git("diff","--name-only",OLD_ACT,parent,"--",*SUPPORT):
        raise RuntimeError("historical support tree changed; review before fresh activation")
    template=old.decode()
    pins=historical_pins(template)
    for path,expected in pins.items():
        if digest(regular_blob(parent,path))!=expected:
            raise RuntimeError("historical input drift: "+path)
    wf=exactly(template,"name: D09 actual EPUB return AX diagnostic on iPhone 17",
       "name: D09 fresh EPUB return AX diagnostic on iPhone 17")
    wf=exactly(wf,OLD,NEW,3)
    wf=exactly(wf,OLD_PARENT,parent,3)
    wf=exactly(wf,OLD_MESSAGE,MESSAGE)
    wf=exactly(wf,"--depth=128 ",f"--depth={depth} ")
    start=wf.index("          # BEGIN PINNED BASELINE ANCESTRY")
    end=wf.index("          # END PINNED BASELINE ANCESTRY",start)
    block=["          # BEGIN PINNED BASELINE ANCESTRY"]
    for ref,count in distances.items():
        block.extend([f"          git cat-file -e {ref}^{{commit}}",
                      f"          git merge-base --is-ancestor {ref} HEAD",
                      f'          test "$(git rev-list --count {ref}..HEAD)" = "{count+1}"'])
    wf=wf[:start]+"\n".join(block)+"\n"+wf[end:]
    # Keep all 52 previous hashes byte-for-byte, adding a pin for the
    # historical workflow so it cannot be modified alongside this activation.
    wf=exactly(wf,"          END\n          printf",f"          {OLD_SHA}  {OLD}\n          END\n          printf")
    # Event path is new and message is distinct; verify attempts remain
    # first-only. The trigger must be exactly one new workflow file.
    if wf.count("github.run_attempt == '1'")!=1 or OLD_MESSAGE in wf or CASE not in wf:
        raise RuntimeError("attempt or strict case drift")
    if f"paths: [{NEW}]" not in wf or f"paths: [{OLD}]" in wf:
        raise RuntimeError("fresh path drift")
    if f"bash {RUNNER} --return-ax" not in wf or f"bash {SHARED}" in wf:
        raise RuntimeError("dedicated runner drift")
    if wf.split("phase=TOOLCHAIN",1)[1]!=template.split("phase=TOOLCHAIN",1)[1]:
        raise RuntimeError("native, strict-original, toolchain or seal changed")
    target=out/NEW
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(wf)
    print("parent",parent,"activation",NEW,"message",MESSAGE)
    print("depth",depth,"parent distances",distances,"historical pins",len(pins),"total pins",len(pins)+1)
    print("workflow",digest(wf.encode()))
    return target

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    build(a.parent,a.out)
