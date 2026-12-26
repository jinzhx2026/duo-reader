"""Generate one exact-parent PDF dual return-AX activation workflow outside the checkout."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

WORKFLOW=".github/workflows/duo-pdf-dual-return-ax-d09.yml"
TEMPLATE=".github/workflows/duo-pdf-dual-combined-d09.yml"
TEMPLATE_SHA="957435dfad5ba74ab1960a8f4daa57b6c5dbbe9f5e30778ec5ceee4b04c051e4"
PRODUCT_BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
COMBINED_BASE="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
FETCH_DEPTH=128
PDF_CASE="DuoReaderUITests/PDFDualRootTests/testTwoBooksRemainIndependent"
ORIGINAL_PINS={
    "ci/d09_original_gate.py":"fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
    "ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
    "ci/test_d09_original_gate.py":"b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8",
}
PRODUCT=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
MESSAGE="Observe actual dual PDF return accessibility without bypass [duo-pdf-dual-ax]"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
ARTIFACT="d09-pdf-dual-ax-${{ github.run_id }}"
REVIEWED={
    "ci/pdf-dual-d09/README-observe.md":"31e66e12a9d81f63a71fa2cfac3396926a78bae7a45c68c922077df224493181",
    "ci/pdf-dual-d09/observe_return.py":"a165f1d0b7a49fb422aefe29c16f3d5b4bb7181b00a36eb6a689779decdbb13e",
    "ci/pdf-dual-d09/test_observe_return.py":"5bf2af94a5ac288e9e6613d61dbcad07c78c62df5c0aa269308a33e549df43db",
    "ci/pdf-dual-d09/run.sh":"2dcbf0d06e6ce2fd1d11e35e607748f728ccfded4a5a25367033d42b70ad3add",
    "ci/pdf-dual-d09/PDFDualRootTests.swift":"97c8c11e9c8cc817938dd3921778eac5626c84d0ea8d5d28ababcad7aa5bf77c",
    "ci/epub-return-controls/observe.py":"9d0c015b7e1c55a51615cd0d07e79f92884230db016744f6c9ba1544d2a01274",
}
EXTRA=("ci/compile_inner_ticks.py","ci/phone_decode.swift","ci/record_phone_layout.py",
       "ci/record_shelf76.py","ci/start-ab/ab.py","project.yml",
       "DuoReader/LibraryView.swift","DuoReader/PersonalShelf.swift","Config/Inbox.swift",
       "DuoReader/CollectionStore.swift","DuoReader/ImportedBook.swift","DuoReader/PDFVolume.swift",
       "DuoReader/ShelfView.swift","ci/receipt/verify.py")
DIRS=("ci/d09","ci/pdf-d09","ci/pdf-dual-d09","ci/epub-d09","ci/epub-return-controls",
      "ci/format-candidates","ci/pdf-sdk273")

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

def ancestor_lengths(parent,depth=FETCH_DEPTH):
    """One future trigger commit plus base itself must fit the bounded fetch."""
    if git("rev-parse","--is-shallow-repository").decode().strip()!="false":
        raise RuntimeError("generation requires complete local ancestry")
    lengths={}
    for base in (PRODUCT_BASE,COMBINED_BASE):
        git("cat-file","-e",base+"^{commit}")
        git("merge-base","--is-ancestor",base,parent)
        n=int(git("rev-list","--count",base+".."+parent))
        if n+2>depth:
            raise RuntimeError("pinned ancestor outside bounded activation fetch: "+base)
        lengths[base]=n
    return lengths


def build(parent,out,strict_original=False):
    if not re.fullmatch(r"[0-9a-f]{40}",parent) or git("rev-parse",parent).decode().strip()!=parent:
        raise RuntimeError("exact full parent SHA required")
    lengths=ancestor_lengths(parent)
    if git("ls-tree",parent,"--",WORKFLOW):
        raise RuntimeError("diagnostic workflow already exists")
    if git("diff","--name-only",PRODUCT_BASE,parent,"--",*PRODUCT):
        raise RuntimeError("formal product differs from verified combined baseline")
    pins_expected=dict(REVIEWED,**(ORIGINAL_PINS if strict_original else {}))
    for path,expected in pins_expected.items():
        if digest(blob(parent,path))!=expected:
            raise RuntimeError("reviewed observer/test/runner drift: "+path)
    raw=blob(parent,TEMPLATE)
    if digest(raw)!=TEMPLATE_SHA:raise RuntimeError("reviewed workflow template drift")
    extra=(*EXTRA,*(ORIGINAL_PINS if strict_original else ()))
    files=tree_files(parent,(*DIRS,*extra))
    if not (set(extra)|set(pins_expected))<=set(files):
        raise RuntimeError("missing support input")
    # All tracked support blobs, including actual binary/base64 fixtures.
    # Formal product directory trees are also pinned below.
    pins=["          "+digest(blob(parent,p))+"  "+p for p in sorted(files)]
    wf=raw.decode()
    wf=replace(wf,"name: D09 integrated dual PDF independent state on iPhone 17",
        "name: D09 actual dual PDF return AX diagnostic on iPhone 17")
    wf=replace(wf,"paths: ["+TEMPLATE+"]","paths: ["+WORKFLOW+"]")
    previous=re.search(r"github.event.before == '([0-9a-f]{40})'",wf).group(1)
    if wf.count(previous)!=3:raise RuntimeError("exact-parent template bind drift")
    wf=wf.replace(previous,parent)
    wf=replace(wf,"--depth=64 https://github.com/jinzhx2026/duo-reader.git",
        f"--depth={FETCH_DEPTH} https://github.com/jinzhx2026/duo-reader.git")
    marker='          test "$(git show -s --format=%P HEAD)" = "'+parent+'"'
    checks=[marker]
    for base in lengths:
        checks+=['          git cat-file -e '+base+'^{commit}',
            '          git merge-base --is-ancestor '+base+' HEAD']
    wf=replace(wf,marker,"\n".join(checks))
    wf=replace(wf,"Verify integrated dual PDF independent state with HEVC [duo-pdf-dual]",MESSAGE)
    if wf.count(RECIPIENT)!=1:raise RuntimeError("reviewed encryption recipient drift")
    start=wf.index("          cat > ../inputs <<'END'\n")
    end=wf.index("          shasum -a 256 -c ../inputs",start)
    tree_pins=['          test "$(git rev-parse HEAD:'+p+')" = "'+git("rev-parse",parent+":"+p).decode().strip()+'"' for p in PRODUCT]
    block="\n".join(["          cat > ../inputs <<'END'",*pins,"          END",
        "          printf '%s\\n' "+WORKFLOW+" > ../allow",
        '          git diff --name-only "$base" HEAD | LC_ALL=C sort | cmp - ../allow',
        '          test "$(git diff --name-only --diff-filter=A "$base" HEAD)" = "'+WORKFLOW+'"',
        '          test -z "$(git diff --name-only --diff-filter=DRT "$base" HEAD)"',
        "          git diff --quiet "+PRODUCT_BASE+" HEAD -- "+" ".join(PRODUCT),
        *tree_pins])+"\n"
    wf=wf[:start]+block+wf[end:]
    wf=replace(wf,'find ci/pdf-d09 ci/pdf-dual-d09 ci/epub-d09 ci/d09 ci/format-candidates -type l -print',
       'find '+" ".join(DIRS)+' -type l -print')
    wf=replace(wf,"PDF_DUAL_REGRESSIONS OK","PDF_DUAL_AX_REGRESSIONS OK")
    wf=replace(wf,"bash ci/pdf-dual-d09/run.sh --hevc 3>&-","bash ci/pdf-dual-d09/run.sh --hevc-return-ax 3>&-")
    if strict_original:
        wf=replace(wf,"          python3 -I -B -m unittest discover -s ci/format-candidates -v 3>&-",
            "          python3 -I -B -m unittest discover -s ci/format-candidates -v 3>&-\n"
            "          python3 -I -B ci/test_d09_original_gate.py -v 3>&-")
        wf=replace(wf,"          phase=SEAL",
            "          if [[ \"$result\" == pass ]]; then\n"
            "            python3 -I -B ci/d09_original_gate.py --case "+PDF_CASE+
            " >> citation-proof/run.log 2>&1 3>&- || result=fail\n"
            "          fi\n          phase=SEAL")
    wf=replace(wf,"name: d09-pdf-dual-${{ github.run_id }}","name: "+ARTIFACT)
    # Only a new file is generated. Never write to the repository itself.
    out=out.resolve()
    repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    if out==repo or repo in out.parents:raise RuntimeError("output must be outside checkout")
    target=out/WORKFLOW
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as stream:stream.write(wf)
    print("parent",parent,"message",MESSAGE,"pins",len(pins),"depth",FETCH_DEPTH,
          "ancestry",lengths,"strict_original",strict_original,"workflow",digest(wf.encode()))
    return target

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--strict-original",action="store_true")
    a=p.parse_args()
    build(a.parent,a.out,a.strict_original)
