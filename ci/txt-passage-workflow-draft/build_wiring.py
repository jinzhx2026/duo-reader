"""Generate one exact-parent real TXT literal search/source-note activation workflow outside the checkout."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

WORKFLOW=".github/workflows/duo-txt-passage-d09.yml"
TEMPLATE=".github/workflows/duo-txt-combined-d09.yml"
TEMPLATE_SHA="ebf230ef4adea7ff1fcf182aaf6bb7e5ba6084914c5d6d66200253f87c9392b9"
PRODUCT_BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
# check_combined.py --integrated additionally requires this older commit.
COMBINED_BASE="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
BASELINES=(PRODUCT_BASE,COMBINED_BASE)
DEPTHS=(128,256)
CASE="DuoReaderUITests/FilesRootTests/testExportPickSearchAndRead"
ORIGINAL_GATE=("ci/d09_original_gate.py","ci/original_sample_table.py","ci/test_d09_original_gate.py")
PRODUCT=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
MESSAGE="Verify real TXT literal search source and note [duo-txt-passage]"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
ARTIFACT="d09-txt-passage-${{ github.run_id }}"
REVIEWED={
    "ci/txt-passage-d09/README.md":"da324f05a5675f89cca3337706d22c01c27e2fd8226bb098c59ba772a786e1c0",
    "ci/txt-passage-d09/FilesPassageTests.swift":"93822b946c6419ecfee5a75bee1c1c96ffbca853274b6127eba1011bb46fc9ac",
    "ci/txt-passage-d09/passage.py":"f5c1deb041365cd625f613692745abed25b72287b9018afc84d7a217fb997a82",
    "ci/txt-passage-d09/run.sh":"4cf6a4c7d129c98c53e814a8b93c77c9baae2f044ed892931fb0115792633fbb",
    "ci/txt-passage-d09/test_passage.py":"1ed9d6d3d4bec8429173ecc14048d0c7b243708beeb177e1849d3248d1a6f3a1",
    "ci/d09_original_gate.py":"fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
    "ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
    "ci/test_d09_original_gate.py":"b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8",
}
EXTRA=("ci/compile_inner_ticks.py","ci/phone_decode.swift","ci/record_phone_layout.py",
       "ci/record_shelf76.py","ci/start-ab/ab.py","project.yml",
       "DuoReader/LibraryView.swift","DuoReader/PersonalShelf.swift","Config/Inbox.swift",
       "DuoReader/CollectionStore.swift","DuoReader/ImportedBook.swift","DuoReader/PDFVolume.swift",
       "DuoReader/ShelfView.swift","ci/receipt/verify.py",*ORIGINAL_GATE)
DIRS=("ci/d09","ci/txt-passage-d09","ci/epub-d09","ci/format-candidates",
      "ci/epub-resume","ci/epub-return-controls","ci/pdf-sdk273","ci/docx-sdk273",
      "ci/txt-passage-workflow-draft")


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

def fetch_depth(activation_distances):
    # Git depth counts HEAD itself. A baseline at HEAD~127 is included by
    # depth=128; HEAD~128 is not. Never fetch an unbounded history.
    if not activation_distances or any(type(n) is not int or n<1 for n in activation_distances):
        raise RuntimeError("invalid exact baseline distance")
    for depth in DEPTHS:
        if max(activation_distances)<depth:return depth
    raise RuntimeError("baseline outside bounded 256-commit activation history")

def ancestor_plan(parent):
    # Parent must be a first-parent descendant of both precise reviewed
    # baselines. The generated activation has exactly one additional commit.
    chain=git("rev-list","--first-parent","--max-count=256",parent).decode().splitlines()
    distances={}
    for baseline in BASELINES:
        if baseline not in chain:
            raise RuntimeError("required exact baseline absent or beyond bounded ancestry: "+baseline)
        parent_distance=chain.index(baseline)
        if git("rev-parse","--verify",f"{parent}~{parent_distance}").decode().strip()!=baseline:
            raise RuntimeError("exact first-parent baseline drift")
        git("merge-base","--is-ancestor",baseline,parent)
        distances[baseline]=parent_distance+1
    return fetch_depth(list(distances.values())),distances

def build(parent,out):
    if not re.fullmatch(r"[0-9a-f]{40}",parent) or git("rev-parse",parent).decode().strip()!=parent:
        raise RuntimeError("exact full parent SHA required")
    depth,distances=ancestor_plan(parent)
    if git("ls-tree",parent,"--",WORKFLOW):
        raise RuntimeError("TXT passage workflow already exists")
    if git("diff","--name-only",PRODUCT_BASE,parent,"--",*PRODUCT):
        raise RuntimeError("formal product differs from verified combined baseline")
    for path,expected in REVIEWED.items():
        if digest(blob(parent,path))!=expected:
            raise RuntimeError("reviewed TXT test/runner drift: "+path)
    raw=blob(parent,TEMPLATE)
    if digest(raw)!=TEMPLATE_SHA:raise RuntimeError("reviewed workflow template drift")
    files=tree_files(parent,(*DIRS,*EXTRA))
    if not (set(EXTRA) | set(REVIEWED)) <= set(files):
        raise RuntimeError("missing support input")
    # All tracked support blobs, including actual binary/base64 fixtures.
    # Formal product directory trees are also pinned below.
    pins=["          "+digest(blob(parent,p))+"  "+p for p in sorted(files)]
    wf=raw.decode()
    wf=replace(wf,"name: D09 integrated TXT local Files import and reader on iPhone 17",
        "name: D09 real imported TXT literal search and source note on iPhone 17")
    wf=replace(wf,"paths: ["+TEMPLATE+"]","paths: ["+WORKFLOW+"]")
    previous=re.search(r"github.event.before == '([0-9a-f]{40})'",wf).group(1)
    if wf.count(previous)!=3:raise RuntimeError("exact-parent template bind drift")
    wf=wf.replace(previous,parent)
    wf=replace(wf,"Retry integrated TXT after unassigned free Mac [duo-txt-combined-retry]",MESSAGE)
    wf=replace(wf,"--depth=64",f"--depth={depth}")
    # Explicitly re-check the exact computed first-parent distances in the
    # runner's shallow clone, BEFORE checksums/product/candidate/toolchain.
    ancestry_pins=[]
    for baseline,distance in distances.items():
        ancestry_pins.extend([
            f'          test "$(git rev-parse --verify HEAD~{distance})" = "{baseline}"',
            f"          git merge-base --is-ancestor {baseline} HEAD",
        ])
    if wf.count(RECIPIENT)!=1:raise RuntimeError("reviewed encryption recipient drift")
    start=wf.index("          cat > ../inputs <<'END'\n")
    end=wf.index("          shasum -a 256 -c ../inputs",start)
    tree_pins=['          test "$(git rev-parse HEAD:'+p+')" = "'+git("rev-parse",parent+":"+p).decode().strip()+'"' for p in PRODUCT]
    block="\n".join([*ancestry_pins,"          cat > ../inputs <<'END'",*pins,"          END",
        "          printf '%s\\n' "+WORKFLOW+" > ../allow",
        '          git diff --name-only "$base" HEAD | LC_ALL=C sort | cmp - ../allow',
        '          test "$(git diff --name-only --diff-filter=A "$base" HEAD)" = "'+WORKFLOW+'"',
        '          test -z "$(git diff --name-only --diff-filter=DRT "$base" HEAD)"',
        "          git diff --quiet "+PRODUCT_BASE+" HEAD -- "+" ".join(PRODUCT),
        *tree_pins])+"\n"
    wf=wf[:start]+block+wf[end:]
    wf=replace(wf,'find ci/epub-d09 ci/d09 ci/format-candidates -type l -print',
       'find '+" ".join((*DIRS,*ORIGINAL_GATE))+' -type l -print')
    wf=replace(wf,"          printf 'TXT_REGRESSIONS OK\\n' >&3",
        "          python3 -I -B -m unittest discover -s ci/txt-passage-d09 -v 3>&-\n"
        "          python3 -I -B -m unittest discover -s ci -p test_d09_original_gate.py -v 3>&-\n"
        "          printf 'TXT_PASSAGE_REGRESSIONS OK\\n' >&3")
    wf=replace(wf,"bash ci/d09/run.sh --combined-hevc 3>&-","bash ci/txt-passage-d09/run.sh --combined-hevc 3>&-")
    wf=replace(wf,"          phase=SEAL\n",
        "          phase=ORIGINAL_SAMPLE_GATE\n"
        '          if [[ "$result" == pass ]]; then\n'
        f"            python3 -I -B ci/d09_original_gate.py --case {CASE} "
        ">>citation-proof/run.log 2>&1 3>&- || result=fail\n"
        "          fi\n"
        "          phase=SEAL\n")
    wf=replace(wf,"name: d09-txt-${{ github.run_id }}","name: "+ARTIFACT)
    # Only a new file is generated. Never write to the repository itself.
    out=out.resolve()
    repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    if out==repo or repo in out.parents:raise RuntimeError("output must be outside checkout")
    target=out/WORKFLOW
    for component in (out / ".github", out / ".github/workflows"):
        if component.is_symlink(): raise RuntimeError("unsafe output path")
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as stream:stream.write(wf)
    print("parent",parent,"message",MESSAGE,"depth",depth,"activation_distances",distances,"pins",len(pins),"workflow",digest(wf.encode()))
    return target

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    build(a.parent,a.out)
