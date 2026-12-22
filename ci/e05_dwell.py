"""Build a Foundation-only probe from the actual imported-reader task, without editing the app."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def segment(text, left, right):
    if text.count(left) != 1:
        raise ValueError("missing or ambiguous production anchor: " + left)
    start = text.index(left) + len(left)
    return text[start:text.index(right, start)]

def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("unexpected reader seam: " + old)
    return text.replace(old, new)

def generate(read):
    shelf = read("DuoReader/PersonalShelf.swift")
    reader = shelf.split("struct VolumeText: View {", 1)[1]
    keep = segment(reader, "    private func keep(_ i: Int) {", "\n    }")
    task = segment(reader, "        .task(id: position) {", "\n        }")
    fence = "guard !Task.isCancelled, !closing, position == i else { return }"
    if task.count(fence) != 2:
        raise ValueError("re-audit both cancellation fences")
    before, between, after = task.split(fence)
    if (".milliseconds(1400)" not in before or "Self.subjects(excerpt)" not in between
            or "snapshot?.capture(" not in after):
        raise ValueError("re-audit dwell duration, tokenization and commit order")
    task = once(task, "try? await Task.sleep(for:", "await wait(for:")
    task = once(task, "await Task.detached(priority: .utility) { Self.subjects(excerpt) }.value",
                "await termsForProbe(excerpt)")
    setup = segment(read("DuoReader/CollectionPassages.swift"), "    struct Source: Equatable, Sendable {", "\n    }")
    capture = segment(shelf, "    func capture(_ index: Int,", "\n    func belongs(to key:")
    review = read("DuoReader/CitationReview.swift").split("    // Reopen both sides", 1)[0]
    if "static func eligible(" not in review or "@MainActor" in review:
        raise ValueError("re-audit eligibility boundary")
    harness = read("ci/E05Dwell.swift")
    for tag, body in [
        ("SOURCE", setup), ("CAPTURE", capture), ("REVIEW", review + "\n}"),
        ("KEEP", once(once(keep, "UserDefaults.standard.set", "defaults.set"),
                      "store: .standard", "store: defaults")),
        ("DWELL", once(task, "store: .standard", "store: defaults"))
    ]:
        harness = once(harness, "/*" + tag + "*/", body)
    window = read("DuoReader/ReadingWindow.swift").split("struct PageLanding {", 1)[0]
    return window + "\n" + harness

def check_source(read):
    code = generate(read)
    if "/*" in code or "UserDefaults.standard" in code:
        raise ValueError("unresolved template or unisolated defaults")
    path = "DuoReader/PersonalShelf.swift"
    shelf = read(path)
    start = shelf.index(".task(id: position)")
    fence = "guard !Task.isCancelled, !closing, position == i else { return }"
    for target, second in [(".milliseconds(1400)", False), (fence, False), (fence, True),
                           ("Self.subjects(excerpt)", False), ("snapshot?.capture(", False)]:
        i = shelf.index(target, start)
        if second:
            i = shelf.index(target, i + 1)
        broken = shelf[:i] + "REMOVED" + shelf[i + len(target):]
        try:
            generate(lambda name: broken if name == path else read(name))
        except ValueError:
            continue
        raise AssertionError("unnoticed seam change: " + target)
    return code

def main():
    code = check_source(lambda name: (ROOT / name).read_text(encoding="utf-8"))
    if sys.argv[1:] == ["--check-source"]:
        print("E05 source generation passed, rejected 5 seam mutations (no Swift execution)")
        return
    if sys.argv[1:] not in ([], ["--swift-container"]):
        raise SystemExit("usage: python3 ci/e05_dwell.py [--check-source | --swift-container]")
    with tempfile.TemporaryDirectory() as folder:
        probe = Path(folder) / "Probe.swift"
        probe.write_text(code, encoding="utf-8")
        exe = Path(folder) / "dwell"
        files = ["ReadingRecord", "KnowledgeMap", "LibraryTexts"]
        if sys.argv[1:] == ["--swift-container"]:
            # Official Swift 6.2.3 noble image. Only the four Swift inputs enter the container.
            image = "swift:6.2.3-noble@sha256:6dd90eb2359663a2cde8f03e9951f488b23134b3b8fce20e9dcb6cada75dd803"
            for name in files:
                shutil.copyfile(ROOT / "DuoReader" / (name + ".swift"), Path(folder) / (name + ".swift"))
            subprocess.run(["docker", "run", "--rm", "--network=none", "--cap-drop=ALL",
                            "--security-opt=no-new-privileges", "--user", f"{os.getuid()}:{os.getgid()}",
                            "--env", "HOME=/tmp", "-v", folder + ":/input:ro",
                            image, "sh", "-ec", "swiftc --version && "
                            "swiftc -parse-as-library /input/*.swift -o /tmp/dwell && "
                            "echo 'E05 Swift compilation passed' && timeout 30 /tmp/dwell"], check=True)
            return
        subprocess.run(["swiftc", "-parse-as-library", *[str(ROOT / "DuoReader" / (f + ".swift")) for f in files],
                        str(probe), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True, timeout=30)

if __name__ == "__main__":
    main()
