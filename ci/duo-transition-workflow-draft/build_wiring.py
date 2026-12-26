"""Generate one exact-parent paired native Duo TXT transition workflow outside the checkout."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

WORKFLOW=".github/workflows/duo-transition-d09.yml"
TEMPLATE=".github/workflows/duo-txt-combined-d09.yml"
TEMPLATE_SHA="ebf230ef4adea7ff1fcf182aaf6bb7e5ba6084914c5d6d66200253f87c9392b9"
PRODUCT_BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
# check_combined.py --integrated additionally requires this older commit.
COMBINED_BASE="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
BASELINES=(PRODUCT_BASE,COMBINED_BASE)
DEPTHS=(128,256)
CASE="DuoReaderUITests/FilesRootTests/testDuoTXTTransition"
ORIGINALS=("01-export.mp4","02-import.mp4","03-transition-inner.mp4","03-transition-cover.mp4")
RECEIPT_KIND="duo-transition"
PRODUCT=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
MESSAGE="Verify actual native Duo TXT outer-inner-outer transition [duo-transition]"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
ARTIFACT="d09-duo-transition-${{ github.run_id }}"
REVIEWED={
    "ci/duo-transition-d09/README.md":"e7ca8627d3599b77563c00b7eea4f08ef1f37e754de6b5717b7f523292f630d0",
    "ci/duo-transition-d09/decode.swift":"1be270d5f3870b7acd0d47b4bfe1bb4d76f088b451d3bfd17b3587a744d11281",
    "ci/duo-transition-d09/run.sh":"9e4de3dd1d6d38defe25aedda3e67cc999de45b96e275f5ac5cd71dd988de387",
    "ci/duo-transition-d09/test_transition_host.py":"4b311690026691f1210d128217945e7cee12f352d31b3c315234bd9e8116d2d1",
    "ci/duo-transition-d09/transition_host.py":"3483da847ac4ec4febc1c82e379b1a7c954fcfa2337e760841215606878c0d30",
    "ci/duo-files-d09/duo_files.py":"ba9685885ca35c44145c333340dc1b848b2f76770d4f91394e70abd5db0ab114",
    "ci/duo-files-d09/transition_prepare.py":"5b7d018eead6e00865dac90aafdfd4927d33ce88154092e7b68c55dc12cbe6b3",
    "ci/duo-files-d09/transition_validate.py":"3abf558c62328d17666d4184b8bbc0dd83ed1a23e575b8cdf47b1775daf371c2",
    "ci/duo-files-d09/test_duo_files.py":"7d677825994689293e4a66e0471791eb54eb1682a6d1d8d11e68caa6f9cc43bf",
    "ci/duo-files-d09/test_sample_table.py":"5df8cb824b9989f671f2f22ebb19b9d43274c3bea03a866709af420cbf1475bd",
    "ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
    "ci/record_shelf76.py":"ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c",
    "ci/record_duo.py":"e5b2170bcf048caae51a89f405840357a90edc687105fa42638866af6d258cd9",
    "ci/phone_decode.swift":"b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5",
    "ci/d09/d09.py":"af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22",
    "ci/d09/seal.py":"906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f",
    "ci/epub-d09/epub_d09.py":"ca12651d0c0934c5a1f2e2f677968c140d72cfc31134e41212ea06212e7de62a",
    "ci/start-ab/ab.py":"9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2",
    "ci/receipt/verify.py":"3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1",
    "ci/d09/Donor/Courier.swift":"e19ed3bee49633996e1e7336b91c725b6a6360ea4f271096a087dee42ff2d2d0",
    "ci/d09/Donor/project.yml":"eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157",
    "ci/d09/FilesRootTests.swift":"e8ec9338c4c210fe47fe383afc921001230d986f7a991cbebb0354e1de0449f0",
    "ci/format-candidates/check_combined.py":"d99b8939eccd57960058f03ce30ddbe133c64469d6353fff12be27cde22fb3ce",
}
EXTRA=("ci/compile_inner_ticks.py","ci/phone_decode.swift","ci/record_phone_layout.py",
       "ci/record_shelf76.py","ci/record_duo.py","ci/original_sample_table.py","project.yml",
       "DuoReader/LibraryView.swift","DuoReader/PersonalShelf.swift","Config/Inbox.swift",
       "DuoReader/CollectionStore.swift","DuoReader/ImportedBook.swift","DuoReader/PDFVolume.swift",
       "DuoReader/ShelfView.swift","ci/receipt/verify.py")
DIRS=("ci/d09","ci/duo-files-d09","ci/duo-transition-d09","ci/epub-d09","ci/format-candidates",
      "ci/start-ab","ci/receipt","ci/duo-transition-workflow-draft")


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
        raise RuntimeError("Duo transition workflow already exists")
    if git("diff","--name-only",PRODUCT_BASE,parent,"--",*PRODUCT):
        raise RuntimeError("formal product differs from verified combined baseline")
    for path,expected in REVIEWED.items():
        if digest(blob(parent,path))!=expected:
            raise RuntimeError("reviewed paired native test/runner drift: "+path)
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
        "name: D09 actual native Duo TXT outer-inner-outer paired transition on 27.3")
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
       'find '+" ".join((*DIRS,"ci/original_sample_table.py","ci/record_shelf76.py","ci/record_duo.py","ci/phone_decode.swift"))+' -type l -print')
    wf=replace(wf,"          printf 'TXT_REGRESSIONS OK\\n' >&3",
        "          DUO_AUTHENTIC_RECEIPT= python3 -I -B -m unittest discover -s ci/duo-files-d09 -v 3>&-\n"
        "          python3 -I -B -m unittest discover -s ci/duo-transition-d09 -v 3>&-\n"
        "          python3 -I -B -m unittest discover -s ci/start-ab -v 3>&-\n"
        "          python3 -I -B -m unittest discover -s ci/receipt -v 3>&-\n"
        "          printf 'DUO_TRANSITION_REGRESSIONS OK\\n' >&3")
    wf=replace(wf,"bash ci/d09/run.sh --combined-hevc 3>&-",
        "bash ci/duo-transition-d09/run.sh 3>&-")
    # Native runner already validates each original before successful cleanup.
    # Revalidate the immutable exact four files after success, before seal,
    # never replacing a failed result or expanding the allowed receipt.
    wf=replace(wf,"          phase=SEAL\n",
        "          phase=PAIR_ORIGINAL_GATE\n"
        '          if [[ "$result" == pass ]]; then\n'
        "            python3 -I -B - >>citation-proof/run.log 2>&1 3>&- <<'PAIR_ORIGINALS' || result=fail\n"
        "          import sys\n"
        '          sys.path.insert(0,"ci/duo-transition-d09")\n'
        "          import transition_host as paired\n"
        '          sys.path.insert(0,"ci/receipt")\n'
        "          import verify as receipt\n"
        f"          paired.require(paired.CASE=={CASE!r},'wrong native paired case')\n"
        f"          paired.require(tuple(paired.ALL)=={tuple(x.removesuffix('.mp4') for x in ORIGINALS)!r},'wrong named originals')\n"
        f"          paired.require({{p.name for p in paired.OUT.iterdir() if p.suffix.lower()=='.mp4'}}=={'set('+repr(ORIGINALS)+')'},'exact four originals required')\n"
        "          paired.require(set(paired.EVIDENCE)==receipt.DUO_TRANSITION,'wrong paired receipt allowlist')\n"
        "          paired.validate()\n"
        "          PAIR_ORIGINALS\n"
        "          fi\n"
        "          phase=SEAL\n")
    wf=replace(wf,'ci/d09/seal.py "$result" "$GITHUB_RUN_ID" "$GITHUB_SHA"',
        'ci/duo-transition-d09/transition_host.py seal "$result" "$GITHUB_RUN_ID" "$GITHUB_SHA"')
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
