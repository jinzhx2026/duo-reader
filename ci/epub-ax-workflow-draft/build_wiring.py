"""Build an exact-parent, dormant EPUB diagnostic workflow outside checkout.

Run from repository root: python3 -B /path/build_wiring.py --parent <full-sha> --out <dir>
Add --handoff only if the trigger commit WILL also modify HANDOFF_TAKEOVER_273.md.
No push, dispatch, or repository writes.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

WORKFLOW = ".github/workflows/duo-epub-return-ax-d09.yml"
TEMPLATE = ".github/workflows/duo-epub-d09.yml"
ORIGINAL_RUNNER = "ci/epub-d09/run.sh"
RUNNER = "ci/epub-ax-workflow-draft/return_ax_run.sh"
AX_RUN_SHA = "7383e1a2c507c572345486076eb0de9420d70457ed2296918fc906eeb1decef8"
PRODUCT_BASE = "1cede001a6f0767e31b81f4980e47b206ff31c60"
COMBINED_BASE = "de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
TEMPLATE_SHA = "c2de4015874996eff23fcbc8495c67f8862c5132bc2d13e9284b600daccb13bf"
BASELINES = (COMBINED_BASE, PRODUCT_BASE)
STRICT_CASE = "DuoReaderUITests/EPUBRootTests/testExportEPUBSpineAndReopen"
STRICT_PINS = {
    "ci/d09_original_gate.py": "fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
    "ci/original_sample_table.py": "85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
    "ci/test_d09_original_gate.py": "b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8",
}
BOOT_TEST = "ci/start-ab/test_boot.py"
MESSAGE = "Observe actual EPUB return accessibility without bypass [duo-epub-ax]"
OBS_PINS = {
    "ci/epub-return-controls/observe.py": "9d0c015b7e1c55a51615cd0d07e79f92884230db016744f6c9ba1544d2a01274",
    "ci/epub-return-controls/test_observe.py": "02a8230102d1ce53921adbed10155fe203d23fccd457471ea1f626c2f53a465a",
    "ci/epub-return-controls/README-observe.md": "110c40b66965209c4c19e470f6fb81ca18f59dd0dae9d8c020084c61efc6fddd",
}
RUN_PRE = "d9497e74290ebc9b9c1333a517860d7c74f29485f86437a4b044951692de519b"
EXTRA = [
    "ci/compile_inner_ticks.py", "ci/phone_decode.swift", "ci/record_phone_layout.py",
    "ci/record_shelf76.py", "ci/start-ab/ab.py",
    "DuoReader/LibraryView.swift", "DuoReader/PersonalShelf.swift", "DuoReader/CollectionStore.swift",
    "DuoReader/ImportedBook.swift", "DuoReader/PDFVolume.swift", "DuoReader/ShelfView.swift",
    "Config/Inbox.swift", "project.yml", "ci/epub-resume/position.patch",
]
DIRS = ["ci/d09", "ci/epub-d09", "ci/epub-return-controls", "ci/format-candidates"]

def git(*args):
    return subprocess.check_output(["git", *args])

def blob(parent, path):
    return git("show", f"{parent}:{path}")

def replace(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError("workflow/runner preimage drift: " + repr(old[:80]))
    return text.replace(old, new)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def output(out, path, data):
    target = out / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data.encode() if isinstance(data, str) else data)

def choose_depth(parent_distances):
    # Trigger is exactly one new commit. Depth includes HEAD itself and
    # the oldest baseline; +2 is necessary, not a cosmetic margin.
    if set(parent_distances) != set(BASELINES) or any(type(n) is not int or n < 0 for n in parent_distances.values()):
        raise RuntimeError("invalid baseline distance")
    minimum = max(parent_distances.values()) + 2
    for depth in (128, 256):
        if minimum <= depth:
            return depth
    raise RuntimeError("baseline exceeds bounded 256-commit fetch; review ancestry")

def baseline_distances(parent):
    # A shallow source could report a short rev-list even if a needed
    # branch is missing; require complete ancestry in the generator.
    if git("rev-parse", "--is-shallow-repository").strip() != b"false":
        raise RuntimeError("generator needs complete parent ancestry")
    values = {}
    for base in BASELINES:
        git("cat-file", "-e", base+"^{commit}")
        git("merge-base", "--is-ancestor", base, parent)
        values[base] = int(git("rev-list", "--count", base+".."+parent))
    return values

def derive_runner(run):
    if digest(run) != RUN_PRE:
        raise RuntimeError("runner drift")
    run = run.decode()
    run = replace(run, "capture=original\n", "capture=original\nobserve=none\n")
    run = replace(run, '  --return-controls) test "$#" = 1; prepare=prepare-return-controls; suffix="-resume"; capture=hevc ;;',
       '  --return-controls) test "$#" = 1; prepare=prepare-return-controls; suffix="-resume"; capture=hevc ;;\n'
       '  --return-ax) test "$#" = 1; prepare=prepare-resume; suffix="-resume"; capture=hevc; observe=return-ax ;;')
    run = replace(run, 'fi\nxcodebuild -version', 'fi\nif [[ "$observe" = return-ax ]]; then\n'
       '  python3 -I -B ci/epub-return-controls/observe.py prepare\nfi\nxcodebuild -version')
    run = replace(run, 'ab.boot_device(os.environ["PHONE_UDID"],r,ph)',
       'ab.boot_device(os.environ["PHONE_UDID"],r,ph,retry_list=True)')
    run = replace(run, 'python3 -I -B ci/epub-d09/epub_d09.py record "$1" || rc=1\n',
       'python3 -I -B ci/epub-d09/epub_d09.py record "$1" || rc=1\n'
       'if [[ "$observe" = return-ax ]]; then\n'
       '  python3 -I -B ci/epub-return-controls/observe.py collect || rc=1\nfi\n')
    return run.encode()

def build(parent, out, handoff, strict_original=False):
    if not re.fullmatch(r"[a-f0-9]{40}", parent) or git("rev-parse", parent).decode().strip() != parent:
        raise RuntimeError("exact full parent SHA required")
    distances = baseline_distances(parent)
    depth = choose_depth(distances)
    if git("ls-tree", parent, "--", WORKFLOW):
        raise RuntimeError("workflow already exists; re-review trigger scope")
    if git("diff", "--name-only", PRODUCT_BASE, parent, "--", "DuoReader", "Config", "Share", "DuoReaderUITests", "project.yml"):
        raise RuntimeError("product changed since verified combined baseline")
    for p, h in dict(OBS_PINS, **(STRICT_PINS if strict_original else {})).items():
        if digest(blob(parent, p)) != h:
            raise RuntimeError("observer drift: " + p)
    original = blob(parent, ORIGINAL_RUNNER)
    reviewed = derive_runner(original)
    if digest(reviewed) != AX_RUN_SHA or blob(parent, RUNNER) != reviewed:
        raise RuntimeError("dedicated AX runner no longer equals exact reviewed derivation")
    # Parent files and all discovered test modules are pinned. No checkout is edited.
    files=set(EXTRA)|{BOOT_TEST,RUNNER,ORIGINAL_RUNNER}
    if strict_original:
        files.update(STRICT_PINS)
    for row in git("ls-tree", "-r", parent, "--", *DIRS).decode().splitlines():
        mode, obj, rest = row.split(" ", 2)
        sha, path = rest.split("\t", 1)
        if mode not in ("100644", "100755") or obj != "blob":
            raise RuntimeError("unsafe parent file: " + path)
        if path.endswith((".py", ".swift", ".sh", ".patch", ".yml", ".md")):
            files.add(path)
    pins = []
    for path in sorted(files):
        if re.search(r"[^A-Za-z0-9_/.-]",path):
            raise RuntimeError("invalid pinned path: "+path)
        entry = git("ls-tree", parent, "--", path).decode().splitlines()
        if len(entry) != 1 or not re.fullmatch(r"100(?:644|755) blob [a-f0-9]{40}\t"+re.escape(path), entry[0]):
            raise RuntimeError("pinned input is not an exact regular blob: " + path)
        raw = blob(parent, path)
        pins.append("          "+digest(raw)+"  "+path)
    template = blob(parent, TEMPLATE)
    if digest(template) != TEMPLATE_SHA:
        raise RuntimeError("reviewed workflow template drift")
    wf = template.decode()
    wf = replace(wf, "--depth=64 ", f"--depth={depth} ")
    wf = replace(wf, "name: D09 EPUB return console and restored paragraph on iPhone 17",
                 "name: D09 actual EPUB return AX diagnostic on iPhone 17")
    wf = replace(wf, "paths: [.github/workflows/duo-epub-d09.yml]", "paths: ["+WORKFLOW+"]")
    prev = re.search(r"github.event.before == '([a-f0-9]{40})'",wf).group(1)
    if wf.count(prev) != 3:
        raise RuntimeError("parent bind drift")
    wf = wf.replace(prev, parent)
    wf = replace(wf, "Verify independent return console and EPUB restoration [duo-epub-controls]", MESSAGE)
    # Fail in INPUTS before native toolchain work if a required object
    # or exact distance is absent. The exact parent guard above stays.
    ancestor_gate = ["          # BEGIN PINNED BASELINE ANCESTRY"]
    for base, n in distances.items():
        ancestor_gate.extend([
            f"          git cat-file -e {base}^{{commit}}",
            f"          git merge-base --is-ancestor {base} HEAD",
            f'          test "$(git rev-list --count {base}..HEAD)" = "{n+1}"',
        ])
    ancestor_gate.append("          # END PINNED BASELINE ANCESTRY")
    start = wf.index("          cat > ../inputs <<'END'\n")
    end = wf.index("          shasum -a 256 -c ../inputs",start)
    changes = sorted([WORKFLOW]+(["HANDOFF_TAKEOVER_273.md"] if handoff else []))
    gating = "\n".join([
        *ancestor_gate,
        "          cat > ../inputs <<'END'",
        *pins,
        "          END",
        "          printf '%s\\n' "+" ".join(changes)+" | LC_ALL=C sort > ../allow",
        '          git diff --name-only "$base" HEAD | LC_ALL=C sort | cmp - ../allow',
        '          test "$(git diff --name-only --diff-filter=A "$base" HEAD)" = "'+WORKFLOW+'"',
        '          test -z "$(git diff --name-only --diff-filter=DRT "$base" HEAD)"',
        "          git diff --quiet "+PRODUCT_BASE+" HEAD -- DuoReader Config Share DuoReaderUITests project.yml",
    ])+"\n"
    wf=wf[:start]+gating+wf[end:]
    wf=replace(wf,"          test -z \"$(find ci/epub-d09 ci/d09 ci/format-candidates -type l -print)\"",
       "          python3 -I -B -m unittest discover -s ci/epub-return-controls -v 3>&-\n"
       "          test -z \"$(find ci/epub-d09 ci/epub-return-controls ci/d09 ci/format-candidates ci/start-ab "+RUNNER
       + (" "+" ".join(sorted(STRICT_PINS)) if strict_original else "")
       + " -type l -print)\"")
    wf=replace(wf,"EPUB_REGRESSIONS OK","EPUB_AX_REGRESSIONS OK")
    wf=replace(wf, "          printf 'EPUB_AX_REGRESSIONS OK\\n' >&3",
        "          python3 -I -B -m unittest discover -s ci/start-ab -p test_boot.py -v 3>&-\n"
        + ("          python3 -I -B ci/test_d09_original_gate.py -v 3>&-\n" if strict_original else "")
        + "          printf 'EPUB_AX_REGRESSIONS OK\\n' >&3")
    # Additional original-ledger gate only on successful native acceptance.
    # Keep the native result, unchanged seal, and protected run.log.
    if strict_original:
        wf=replace(wf, "          phase=SEAL",
            '          if [[ "$result" == pass ]]; then\n'
            '            python3 -I -B ci/d09_original_gate.py --case '+STRICT_CASE+' >> citation-proof/run.log 2>&1 3>&- || result=fail\n'
            '          fi\n'
            "          phase=SEAL")
    wf=replace(wf,"bash ci/epub-d09/run.sh --return-controls","bash "+RUNNER+" --return-ax")
    # Keep compatible encrypted artifact naming; the unique workflow identifies this run.
    output(out,WORKFLOW,wf)
    print("parent",parent,"message",MESSAGE)
    print("allowed",*changes)
    print("bounded fetch depth",depth,"parent baseline distances",distances,"strict original",strict_original)
    print("original runner",digest(original),"dedicated runner",digest(reviewed),"workflow",digest(wf.encode()),"pins",len(pins))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--handoff",action="store_true")
    parser.add_argument("--strict-original",action="store_true",help="require exactly the EPUB original sample ledger before seal")
    args=parser.parse_args()
    build(args.parent,args.out,args.handoff,args.strict_original)
