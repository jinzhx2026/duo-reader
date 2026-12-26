"""Build an exact-parent, dormant EPUB diagnostic workflow + runner outside checkout.

Run from repository root: python3 -B /path/build_wiring.py --parent <full-sha> --out <dir>
Add --handoff only if the trigger commit WILL also modify HANDOFF_TAKEOVER_273.md.
No push, dispatch, or repository writes.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import os

WORKFLOW = ".github/workflows/duo-epub-return-ax-d09.yml"
TEMPLATE = ".github/workflows/duo-epub-d09.yml"
RUNNER = "ci/epub-d09/run.sh"
PRODUCT_BASE = "1cede001a6f0767e31b81f4980e47b206ff31c60"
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

def build(parent, out, handoff):
    if not re.fullmatch(r"[a-f0-9]{40}", parent) or git("rev-parse", parent).decode().strip() != parent:
        raise RuntimeError("exact full parent SHA required")
    if git("ls-tree", parent, "--", WORKFLOW):
        raise RuntimeError("workflow already exists; re-review trigger scope")
    if git("diff", "--name-only", PRODUCT_BASE, parent, "--", "DuoReader", "Config", "Share", "DuoReaderUITests", "project.yml"):
        raise RuntimeError("product changed since verified combined baseline")
    for p, h in OBS_PINS.items():
        if digest(blob(parent, p)) != h:
            raise RuntimeError("observer drift: " + p)
    run = blob(parent, RUNNER)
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
    # Parent files and all discovered test modules are pinned. No checkout is edited.
    files=set(EXTRA)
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
        raw = run.encode() if path == RUNNER else blob(parent, path)
        pins.append("          "+digest(raw)+"  "+path)
    wf = blob(parent, TEMPLATE).decode()
    wf = replace(wf, "name: D09 EPUB return console and restored paragraph on iPhone 17",
                 "name: D09 actual EPUB return AX diagnostic on iPhone 17")
    wf = replace(wf, "paths: [.github/workflows/duo-epub-d09.yml]", "paths: ["+WORKFLOW+"]")
    prev = re.search(r"github.event.before == '([a-f0-9]{40})'",wf).group(1)
    if wf.count(prev) != 3:
        raise RuntimeError("parent bind drift")
    wf = wf.replace(prev, parent)
    wf = replace(wf, "Verify independent return console and EPUB restoration [duo-epub-controls]", MESSAGE)
    start = wf.index("          cat > ../inputs <<'END'\n")
    end = wf.index("          shasum -a 256 -c ../inputs",start)
    changes = sorted([RUNNER, WORKFLOW]+(["HANDOFF_TAKEOVER_273.md"] if handoff else []))
    gating = "\n".join([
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
       "          test -z \"$(find ci/epub-d09 ci/epub-return-controls ci/d09 ci/format-candidates -type l -print)\"")
    wf=replace(wf,"EPUB_REGRESSIONS OK","EPUB_AX_REGRESSIONS OK")
    wf=replace(wf,"bash ci/epub-d09/run.sh --return-controls","bash ci/epub-d09/run.sh --return-ax")
    # Keep compatible encrypted artifact naming; the unique workflow identifies this run.
    output(out,RUNNER,run); output(out,WORKFLOW,wf)
    print("parent",parent,"message",MESSAGE)
    print("allowed",*changes)
    print("runner",digest(run.encode()),"workflow",digest(wf.encode()),"pins",len(pins))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--handoff",action="store_true")
    args=parser.parse_args()
    build(args.parent,args.out,args.handoff)
