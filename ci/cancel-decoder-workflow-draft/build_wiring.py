"""Generate one exact-parent fresh actual Files two-cancel decoder-preflight activation workflow outside the checkout."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

WORKFLOW=".github/workflows/duo-cancel-decoder-preflight-d09.yml"
TEMPLATE=".github/workflows/duo-cancel-deselect-d09.yml"
TEMPLATE_SHA="55f3a13350f5ae8bd5d0016b8099c037acaedaadad6347b37a125e163b4ec92c"
PRODUCT_BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
PRODUCT=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
MESSAGE="Verify fresh double cancellation with precompiled exact HEVC decoder [duo-cancel-decoder-preflight]"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
ARTIFACT="d09-cancel-decoder-preflight-${{ github.run_id }}"
COMBINED_BASE="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
FETCH_DEPTH=256
RUNNER_POST="b55f67c14a4ec0c25a448955682c748d948dcda35ec24b891bcd69c1e1061dc2"
DECODER_POST="8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5"
REVIEWED={
    "ci/cancel-decoder-preflight-draft/README.md":"d576b98e3f422136705e9bd9741ed878969d10b71cfe18e18038edb66053d838",
    "ci/cancel-decoder-preflight-draft/decoder.py":"26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710",
    "ci/cancel-decoder-preflight-draft/run.sh":"6737ed3eec1c104434161303ab8421117ebcb975af55f394128b808aaa2e8b74",
    "ci/cancel-decoder-preflight-draft/test_decoder.py":"fc134f4d622bc4ef718a01ba04f0b1974571cb3cffc50c1119b301ab3b6d843d",

    "ci/cancel-deselect-draft/README.md":"acb24949d01c18b1ec2768061c3a0697eda703cba295a7b361721b7aec750133",
    "ci/cancel-deselect-draft/deselect.patch":"d668a734c893e3c02b24ebe4290ff4e31cbe6e4f92705475bde745ec5a4ed1d3",
    "ci/cancel-deselect-draft/prepare.py":"4a473a18fde5f5e844fc1cbe8857933403241ff2eb0fdf18ff7accf0479ea9da",
    "ci/cancel-deselect-draft/run.sh":"acf517a5ff746d996268baf8889700fe5387155b6fd01b119b077770487391f3",
    "ci/cancel-deselect-draft/test_prepare.py":"4bfab721fdbfff44b669431f537164660f90fdd8f0dbee2fcd1f01fc5eda5256",
    "ci/d09/FilesCancelTests.swift":"89838afd9b2c2aa3f9b7bf560aa0a97ffd6ff98f65cf27e006960f0bb0beefba",
    "ci/d09/d09.py":"af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22",
    "ci/d09/test_cancel.py":"47888c906c13a5e7eea54e5bb23464bdc427d6249fdbd1a62f04afa17b1d1ed7",
    "ci/d09/test_cancel_picker_gate.py":"acc39d4f4c652ef622d0a5edb18eff918cc68a0f0f6f10eafc36315ff7df579c",
    "ci/d09_original_gate.py":"fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
    "ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
    "ci/test_d09_original_gate.py":"b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8",
    "ci/duo-files-d09/test_sample_table.py":"5df8cb824b9989f671f2f22ebb19b9d43274c3bea03a866709af420cbf1475bd",
}
POST={
    "ci/d09/FilesCancelTests.swift":"878bbf28fb7c7730bfe1b0612dbdf0366f57fc6d049f9f4b1a86703a78beec5f",
    "ci/d09/d09.py":"6091e7de514d1c23f93227cf9541bd1c4efac554131da8e3244ce3c0ea0e3755",
    "ci/d09/test_cancel.py":"4185352c41d4cd6d7eb9e9975c33b364d242df1e2374c736c8413e89248daa9e",
    "ci/d09/test_cancel_picker_gate.py":"2e4f78787aedb68d7df64ce9fa4ef2b1a14b8bd6ee02430a04009bf50fcc4b4b",
}
EXTRA=("ci/compile_inner_ticks.py","ci/phone_decode.swift","ci/record_phone_layout.py",
       "ci/record_shelf76.py","ci/start-ab/ab.py","project.yml",
       "DuoReader/LibraryView.swift","DuoReader/PersonalShelf.swift","Config/Inbox.swift",
       "DuoReader/CollectionStore.swift","DuoReader/ImportedBook.swift","DuoReader/PDFVolume.swift",
       "DuoReader/ShelfView.swift","ci/receipt/verify.py",*REVIEWED)
DIRS=("ci/d09","ci/txt-passage-d09","ci/epub-d09","ci/format-candidates",
      "ci/epub-resume","ci/epub-return-controls","ci/pdf-sdk273","ci/docx-sdk273",
      "ci/cancel-deselect-draft","ci/cancel-deselect-workflow-draft","ci/start-ab","ci/duo-files-d09",
      "ci/cancel-decoder-preflight-draft","ci/cancel-decoder-workflow-draft")


def git(*args):
    return subprocess.check_output(["git",*args])

def blob(ref,path):
    return git("show",f"{ref}:{path}")

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def replace(text,old,new):
    if text.count(old)!=1:raise RuntimeError("workflow template drift: "+repr(old[:80]))
    return text.replace(old,new)

def tree_files(ref,paths):
    files={}
    for row in git("ls-tree","-r",ref,"--",*paths).decode().splitlines():
        mode,kind,rest=row.split(" ",2)
        _,path=rest.split("\t",1)
        if mode not in ("100644","100755") or kind!="blob" or re.fullmatch(r"[A-Za-z0-9_/.-]+",path) is None:
            raise RuntimeError("unsafe tracked support path: "+path)
        files[path]=mode
    return files

def build(parent,out):
    if not re.fullmatch(r"[0-9a-f]{40}",parent) or git("rev-parse",parent).decode().strip()!=parent:
        raise RuntimeError("exact full parent SHA required")
    if git("ls-tree",parent,"--",WORKFLOW):
        raise RuntimeError("cancel decoder preflight workflow already exists")
    if git("diff","--name-only",PRODUCT_BASE,parent,"--",*PRODUCT):
        raise RuntimeError("formal product differs from verified combined baseline")
    for path,expected in REVIEWED.items():
        if digest(blob(parent,path))!=expected:
            raise RuntimeError("reviewed cancellation test/runner drift: "+path)
    git("merge-base","--is-ancestor",COMBINED_BASE,parent)
    if int(git("rev-list","--count",COMBINED_BASE+".."+parent)) >= FETCH_DEPTH-2:
        raise RuntimeError("bounded fetch would not include fixed combined base")
    raw=blob(parent,TEMPLATE)
    if digest(raw)!=TEMPLATE_SHA:raise RuntimeError("reviewed workflow template drift")
    known_pins=dict((path,sha) for sha,path in re.findall(
        r"^          ([0-9a-f]{64})  ([A-Za-z0-9_/.-]+)$",raw.decode(),re.MULTILINE))
    if not known_pins or any(digest(blob(parent,path))!=sha for path,sha in known_pins.items()):
        raise RuntimeError("reviewed old workflow support drift")
    files=tree_files(parent,(*DIRS,*EXTRA,*known_pins))
    if not (set(EXTRA) | set(REVIEWED)) <= set(files):
        raise RuntimeError("missing support input")
    # All tracked support blobs, including actual binary/base64 fixtures.
    # Formal product directory trees are also pinned below.
    pins=["          "+digest(blob(parent,p))+"  "+p for p in sorted(files)]
    wf=raw.decode()
    wf=replace(wf,"name: D09 actual Files highlight deselect and double cancellation on iPhone 17",
        "name: D09 fresh double cancellation with exact precompiled HEVC decoder on iPhone 17")
    wf=replace(wf,"paths: ["+TEMPLATE+"]","paths: ["+WORKFLOW+"]")
    previous=re.search(r"github.event.before == '([0-9a-f]{40})'",wf).group(1)
    if wf.count(previous)!=3:raise RuntimeError("exact-parent template bind drift")
    wf=wf.replace(previous,parent)
    wf=replace(wf,"Verify actual Files select deselect and two cancellations [duo-cancel-deselect]",MESSAGE)
    if wf.count(RECIPIENT)!=1:raise RuntimeError("reviewed encryption recipient drift")
    if wf.count("--depth="+str(FETCH_DEPTH)+" https://github.com/jinzhx2026/duo-reader.git")!=1:
        raise RuntimeError("bounded fetch depth drift")
    start=wf.index("          cat > ../inputs <<'END'\n")
    end=wf.index("          shasum -a 256 -c ../inputs",start)
    tree_pins=['          test "$(git rev-parse HEAD:'+p+')" = "'+git("rev-parse",parent+":"+p).decode().strip()+'"' for p in PRODUCT]
    block="\n".join(["          cat > ../inputs <<'END'",*pins,"          END",
        "          printf '%s\\n' "+WORKFLOW+" > ../allow",
        '          git diff --name-only "$base" HEAD | LC_ALL=C sort | cmp - ../allow',
        '          test "$(git diff --name-only --diff-filter=A "$base" HEAD)" = "'+WORKFLOW+'"',
        '          test -z "$(git diff --name-only --diff-filter=DRT "$base" HEAD)"',
        "          git diff --quiet "+PRODUCT_BASE+" HEAD -- "+" ".join(PRODUCT),
        "          git merge-base --is-ancestor "+COMBINED_BASE+" HEAD",
        *tree_pins])+"\n"
    wf=wf[:start]+block+wf[end:]
    wf=replace(wf,'find ci/d09 ci/txt-passage-d09 ci/epub-d09 ci/format-candidates ci/epub-resume ci/epub-return-controls ci/pdf-sdk273 ci/docx-sdk273 ci/cancel-deselect-draft ci/cancel-deselect-workflow-draft ci/start-ab ci/duo-files-d09 -type l -print',
       'find '+" ".join(DIRS)+' -type l -print')
    wf=replace(wf,"          printf 'CANCEL_DESELECT_REGRESSIONS OK\\n' >&3",
        "          python3 -I -B -m unittest discover -s ci/cancel-decoder-preflight-draft -v 3>&-\n"
        "          printf 'CANCEL_DECODER_PREFLIGHT_REGRESSIONS OK\\n' >&3")
    wf=replace(wf,"bash ci/cancel-deselect-draft/run.sh --combined-hevc-disposable 3>&-",
        "bash ci/cancel-decoder-preflight-draft/run.sh --combined-hevc-disposable 3>&-")
    wf=replace(wf,"name: d09-cancel-deselect-${{ github.run_id }}","name: "+ARTIFACT)
    # Only a new file is generated. Never write to the repository itself.
    out=out.resolve()
    repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    if out==repo or repo in out.parents:raise RuntimeError("output must be outside checkout")
    target=out/WORKFLOW
    for component in (out / ".github", out / ".github/workflows"):
        if component.is_symlink(): raise RuntimeError("unsafe output path")
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as stream:stream.write(wf)
    print("parent",parent,"message",MESSAGE,"pins",len(pins),"workflow",digest(wf.encode()))
    return target

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    build(a.parent,a.out)
