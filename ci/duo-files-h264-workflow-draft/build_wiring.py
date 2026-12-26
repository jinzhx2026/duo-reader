"""Generate one exact-parent native Duo picker H264 original-capture experiment outside the checkout."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

WORKFLOW=".github/workflows/duo-files-picker-h264-d09.yml"
TEMPLATE=".github/workflows/duo-files-picker-d09.yml"
TEMPLATE_SHA="24b10868e505efd2dd25da11b479e31d11cd5d692457a01b430220b6a49a6e39"
PRODUCT_BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
# check_combined.py --integrated additionally requires this older commit.
COMBINED_BASE="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
BASELINES=(PRODUCT_BASE,COMBINED_BASE)
DEPTHS=(128,256)
CASE="DuoReaderUITests/FilesRootTests/testExportPickAndRead"
ORIGINALS=("01-export.mp4","02-import.mp4")
PREPARED_TEST_SHA="b3f2812768cfa3505967bb05243ff6577dfd31ccaa326255f36f8f8166940edb"
RECEIPT_KIND="d09"
CAPTURE_CODEC="h264"
EXPERIMENT="duo-picker-h264-v1"
PRODUCT=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
MESSAGE="Verify original native Duo TXT picker with H264 capture [duo-files-picker-h264]"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
ARTIFACT="d09-duo-picker-h264-${{ github.run_id }}"
REVIEWED={
    "ci/duo-files-h264-draft/README.md":"7a8b257bb113cf2ac8a0b539ad6cdf716323b7c8a101ad8b9fd2169f1ec0e320",
    "ci/duo-files-h264-draft/h264_prepare.py":"e70922edd0035ebcb0e66d5db57500005b12d6494b5bf1efa52101df4858cede",
    "ci/duo-files-h264-draft/run.sh":"05258e81baf5a0c92a35cba796fe4121d92af22f49c9dab5dbe2c5254d20e0f8",
    "ci/duo-files-h264-draft/test_h264_prepare.py":"1bb4efae45d3d8059959cecb76ec4c500ab51ae0e5f7efec1f876c64e57e8d8d",
    "ci/duo-files-picker-draft/README.md":"13aa4e6dcfc95fc7eb0d53644911f71a5d6f61dd4f07ad3ee8cd827028de564f",
    "ci/duo-files-picker-draft/picker_prepare.py":"05e46975542b09d95505939fd88239ca1673d0bae415344f173a39bd461df7ec",
    "ci/duo-files-picker-draft/run.sh":"d958634175f74b08d28a9577d6c17139c9f881045b191f33f0b328faff1802c1",
    "ci/duo-files-picker-draft/test_picker_prepare.py":"69067c0927521867b1b6fab50bc0279abd68da595091e45a6157400e7a66ee6b",
    "ci/duo-files-d09/duo_files.py":"ba9685885ca35c44145c333340dc1b848b2f76770d4f91394e70abd5db0ab114",
    "ci/duo-files-d09/run.sh":"7c064d1f0b97292787e3a8627f6ccdb6b058a9e4db5458e62ce26fce9638b527",
    "ci/duo-files-d09/test_duo_files.py":"7d677825994689293e4a66e0471791eb54eb1682a6d1d8d11e68caa6f9cc43bf",
    "ci/duo-files-d09/test_sample_table.py":"5df8cb824b9989f671f2f22ebb19b9d43274c3bea03a866709af420cbf1475bd",
    "ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
    "ci/record_shelf76.py":"ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c",
    "ci/record_phone_layout.py":"66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9",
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
       "ci/record_shelf76.py","ci/original_sample_table.py","project.yml",
       "DuoReader/LibraryView.swift","DuoReader/PersonalShelf.swift","Config/Inbox.swift",
       "DuoReader/CollectionStore.swift","DuoReader/ImportedBook.swift","DuoReader/PDFVolume.swift",
       "DuoReader/ShelfView.swift","ci/receipt/verify.py")
DIRS=("ci/d09","ci/duo-files-d09","ci/duo-files-picker-draft","ci/duo-files-h264-draft","ci/epub-d09","ci/format-candidates",
      "ci/start-ab","ci/receipt","ci/duo-files-picker-workflow-draft","ci/duo-files-h264-workflow-draft")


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
        raise RuntimeError("Duo H264 experiment workflow already exists")
    if git("diff","--name-only",PRODUCT_BASE,parent,"--",*PRODUCT):
        raise RuntimeError("formal product differs from verified combined baseline")
    for path,expected in REVIEWED.items():
        if digest(blob(parent,path))!=expected:
            raise RuntimeError("reviewed native picker/H264 capture source drift: "+path)
    raw=blob(parent,TEMPLATE)
    if digest(raw)!=TEMPLATE_SHA:raise RuntimeError("reviewed workflow template drift")
    files=tree_files(parent,(*DIRS,*EXTRA))
    if not (set(EXTRA) | set(REVIEWED)) <= set(files):
        raise RuntimeError("missing support input")
    # All tracked support blobs, including actual binary/base64 fixtures.
    # Formal product directory trees are also pinned below.
    pins=["          "+digest(blob(parent,p))+"  "+p for p in sorted(files)]
    wf=raw.decode()
    wf=replace(wf,"name: D09 actual native Duo closed-cover TXT reader Files readiness on 27.3",
        "name: D09 actual native Duo closed-cover TXT picker original H264 capture on 27.3")
    wf=replace(wf,"paths: ["+TEMPLATE+"]","paths: ["+WORKFLOW+"]")
    previous=re.search(r"github.event.before == '([0-9a-f]{40})'",wf).group(1)
    if wf.count(previous)!=3:raise RuntimeError("exact-parent template bind drift")
    wf=wf.replace(previous,parent)
    wf=replace(wf,"Verify actual native Duo TXT reader picker readiness [duo-files-picker]",MESSAGE)
    wf=replace(wf,"--depth=128",f"--depth={depth}")
    # Explicitly re-check the exact computed first-parent distances in the
    # runner's shallow clone, BEFORE checksums/product/candidate/toolchain.
    ancestry_pins=[]
    for baseline,distance in distances.items():
        ancestry_pins.extend([
            f'          test "$(git rev-parse --verify HEAD~{distance})" = "{baseline}"',
            f"          git merge-base --is-ancestor {baseline} HEAD",
        ])
    if wf.count(RECIPIENT)!=1:raise RuntimeError("reviewed encryption recipient drift")
    # The picker template already carries its prior exact ancestor guard.
    old_ancestor_lines=list(re.finditer(r'(?m)^          test "\$\(git rev-parse --verify HEAD~[0-9]+\)" = "[0-9a-f]{40}"$',wf))
    if len(old_ancestor_lines)!=len(BASELINES):raise RuntimeError("reviewed picker ancestry template drift")
    start=old_ancestor_lines[0].start()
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
    checked_dirs=tuple(path for path in DIRS if any(f.startswith(path+"/") for f in files))
    if set(DIRS[:-1])-set(checked_dirs):
        raise RuntimeError("required H264 source directory absent")
    wf=replace(wf,
       'find ci/d09 ci/duo-files-d09 ci/duo-files-picker-draft ci/epub-d09 ci/format-candidates ci/start-ab ci/receipt ci/duo-files-picker-workflow-draft ci/original_sample_table.py ci/record_shelf76.py ci/record_phone_layout.py ci/phone_decode.swift -type l -print',
       'find '+" ".join((*checked_dirs,"ci/original_sample_table.py","ci/record_shelf76.py","ci/record_phone_layout.py","ci/phone_decode.swift"))+' -type l -print')
    wf=replace(wf,"          printf 'DUO_PICKER_REGRESSIONS_OK\\n' >&3",
        "          DUO_HEVC_RECEIPT= python3 -I -B -m unittest discover -s ci/duo-files-h264-draft -v 3>&-\n"
        "          printf 'DUO_PICKER_H264_REGRESSIONS_OK\\n' >&3")
    wf=replace(wf,"bash ci/duo-files-picker-draft/run.sh 3>&-","bash ci/duo-files-h264-draft/run.sh 3>&-")
    # Preserve all reviewed picker readiness markers and final closed.validate.
    # Require the distinct native codec experiment identity and exact three
    # prepared CI output hashes before this post-native strict pass.
    old="          closed.validate()\n          PICKER_ORIGINALS\n"
    wf=replace(wf,old,
        "          import hashlib\n"
        "          from pathlib import Path\n"
        "          prepared={\n"
        "            'ci/record_shelf76.py':'8fabceac00a456dd7ad259d786c1e001e10f842a6123c02168c24217be5ea4d0',\n"
        "            'ci/phone_decode.swift':'81c7ead8faed6acddbc8ebebff1a4a7a98735d8c1dec6cfea3942bb8b39fc8cf',\n"
        "            'ci/duo-files-d09/duo_files.py':'0fb031c48a20ca5e85c6a3a47433189d7f712781919442539f6120b7486c1518',\n"
        f"            'DuoReaderUITests/FilesRootTests.swift':{PREPARED_TEST_SHA!r},\n"
        "          }\n"
        "          closed.d09.require(all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==sha for p,sha in prepared.items()),'exact H264 prepared source drift')\n"
        "          phone=closed.d09.read_json(closed.OUT/'phone.json')\n"
        f"          closed.d09.require(phone.get('captureCodec')=={CAPTURE_CODEC!r} and phone.get('captureExperiment')=={EXPERIMENT!r},'wrong original H264 experiment')\n"
        "          closed.validate()\n          PICKER_ORIGINALS\n")
    wf=replace(wf,"name: d09-duo-picker-${{ github.run_id }}","name: "+ARTIFACT)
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
