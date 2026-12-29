#!/usr/bin/env python3
"""Exact dormant EPUB8 alternate XCTest derivation. No external execution."""
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_bytes())


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(s):
    return hashlib.sha256(s.encode("utf-8", "strict")).hexdigest()


def blob(s):
    b = s.encode("utf-8", "strict")
    return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()


def once(s, a, b):
    need(a and s.count(a) == 1, "exact anchor " + a[:80])
    return s.replace(a, b, 1)


def edit(s, edits, reverse=False):
    for e in reversed(edits) if reverse else edits:
        a, b = (e["before"], e["after"]) if isinstance(e, dict) else e
        s = once(s, b if reverse else a, a if reverse else b)
    return s


def const(source, name):
    rows = [n.value for n in ast.parse(source).body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    need(len(rows) == 1, "exact literal " + name)
    return ast.literal_eval(rows[0])


def warm_test(raw):
    s = raw["ci/epub-d09/EPUBRootTests.swift"]
    need(sha(s) == R["source_hashes"]["stock_test_sha256"], "stock test")
    stage = const(raw["ci/epub-return-preflight-draft/preflight.py"], "STAGE")
    first = const(raw["ci/epub8-first-readable-draft/check.py"], "FIRST")
    s = once(s, "    func testExportEPUBSpineAndReopen() throws {\n",
             stage + "    func testExportEPUBSpineAndReopen() throws {\n")
    s = once(s, '        ready(reader.buttons["personal-shelf"], "epub-return-shelf", timeout: 60)',
             '        let returnRemaining = returnStage(reader)\n        ready(reader.buttons["personal-shelf"], "epub-return-shelf", timeout: returnRemaining)')
    need(sha(s) == R["source_hashes"]["preflight_test_sha256"], "preflight source")
    s = once(s, "testExportEPUBSpineAndReopen", "testExportEPUBFirstReadable8AndReopen")
    s = once(s, 'let ink = app.staticTexts["owned-ink-15"]', 'let ink = app.staticTexts["owned-ink-7"]')
    for l in ('        try signal("01-export", "start")\n', '        try signal("01-export", "end")\n',
              '        try signal("02-import", "start")\n'):
        s = once(s, l, "")
    a = s.index("        paragraph(0, mayScroll: false)")
    z = s.index('        tap(reader.buttons["owned-tools"]', a)
    s = s[:a] + first + '''        paragraph(0, mayScroll: false)
        for _ in 0..<24 {
            if firstReadable8() { break }
            scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.75))
                .press(forDuration: 0.1, thenDragTo: scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.44)))
        }
        ready(reader.staticTexts["owned-ink-7"], "epub8-target")
        XCTAssertTrue(firstReadable8(), "First-readable #8 geometry before close")
        XCTAssertFalse(reader.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", "SKIP-NAV-D09")).firstMatch.exists)
        XCTAssertFalse(reader.staticTexts["owned-ink-16"].exists)
        mark("epub8-first-readable-before")
        RunLoop.current.run(until: Date().addingTimeInterval(3))
        try signal("01-epub8-return", "start")
        XCTAssertTrue(firstReadable8(), "Exact first-readable #8 at recording start")
        mark("epub8-record-before")
''' + s[z:]
    s = once(s, '        tap(reader.buttons["owned-close"], "epub-close")',
             '        XCTAssertTrue(firstReadable8(), "Same exact first-readable #8 immediately before close")\n        mark("epub8-at-close")\n        tap(reader.buttons["owned-close"], "epub-close")')
    a = s.index("        // No scrolling after reopen:")
    z = s.index("        RunLoop.current.run(until: Date().addingTimeInterval(3))", a)
    s = s[:a] + '''        // No scrolling after reopen: same exact target and geometry.
        ready(reader.staticTexts["owned-ink-7"], "epub8-reopened-target")
        XCTAssertTrue(firstReadable8(), "Same exact first-readable #8 after no-scroll reopen")
        mark("epub8-first-readable-reopened")
''' + s[z:]
    s = once(s, '        try signal("02-import", "end")', '        try signal("01-epub8-return", "end")')
    a = s.index("        func paragraph(_ i: Int, mayScroll: Bool) {")
    z = s.index("            ready(ink,", a)
    s = s[:a] + r'''        func paragraph(_ i: Int, mayScroll: Bool) {
            let ink = reader.staticTexts["owned-ink-\(i)"]
            XCTAssertFalse(mayScroll)
''' + s[z:]
    need(sha(s) == R["warm_sha256"] and blob(s) == R["warm_git_blob"], "exact generated warm post")
    return s


def selected(raw):
    m = json.loads(raw[R["selected_manifest"]])
    out = {}
    for p, expected in R["selected_posts"].items():
        s = raw[p]
        history = []
        for op in m["plans"][p]["ops"]:
            es = json.loads(raw[op["recipe"]])
            for k in op["ptr"]:
                es = es[k]
            if "slice" in op:
                es = es[slice(*op["slice"])]
            if op.get("rebindText"):
                es = copy.deepcopy(es)
                for k in ("before", "after"):
                    a = "        pdfOpenings.removeValue(forKey: key)\n"
                    es[0][k] = once(es[0][k], a, a + "        textOpenings.removeValue(forKey: key)\n")
            nxt = edit(s, es)
            need(blob(nxt) == op["sha"] and edit(nxt, es, True) == s, "selected stage " + p)
            s = nxt
            history += es
        if p == "DuoReader/PersonalShelf.swift":
            repair = json.loads(raw["ci/lamp-turn-ack-draft/recipe.json"])
            f = next(f for f in repair["files"] if f["path"] == p)
            need(blob(s) == f["input_sha"], "selected reader repair input")
            nxt = edit(s, f["edits"])
            need(blob(nxt) == f["output_sha"] and edit(nxt, f["edits"], True) == s, "reader repair")
            s = nxt
            history += f["edits"]
        need(blob(s) == expected and edit(s, history, True) == raw[p], "selected full inverse " + p)
        out[p] = s
    return out


def main(root, destination):
    root = root.resolve()
    raw = {}
    for p, h in R["context_pins"].items():
        path = root / p
        need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root), "unsafe public input " + p)
        s = path.read_bytes().decode("utf-8", "strict")
        need(blob(s) == h, "raw source pin " + p)
        raw[p] = s
    warm = warm_test(raw)
    cold = edit(warm, R["edits"])
    need(sha(cold) == R["cold_sha256"] and blob(cold) == R["cold_git_blob"] and
         edit(cold, R["edits"], True) == warm, "exact reversible alternate")
    tail = cold.split('        try signal("01-epub8-return", "end")', 1)[1]
    need(cold.count("reader.launch()") == 2 and cold.count("reader.terminate()") == 1 and
         cold.count("reader.launchArguments.isEmpty") == 3 and "reader.launchArguments =" not in cold,
         "two normal launches only")
    need(cold.count(".press(forDuration: 0.1, thenDragTo:") == 1 and "reader.coordinate(" not in cold,
         "one existing fixed scroll generator, no coordinate tap")
    need(not any(x in tail for x in ("coordinate(", ".press(", "swipe", "scrollTo(", '["collection-local"]',
                                    "pick(", "donor.launch", "UserDefaults", "launchArguments =")),
         "no corrective cold action")
    need([part.split('"', 1)[0] for part in tail.split('try signal("02-epub8-cold", "')[1:]] == R["cold_phases"],
         "exact cold handshakes")
    need(all(mark in tail for mark in R["cold_stages"]), "cold stages")
    need(const(raw["ci/epub8-first-readable-draft/check.py"], "FIRST") in cold, "unchanged warm geometry")
    need('clipped == inkFrame' in tail and "firstReadable8()" in tail, "additional strict cold AX check")
    need(tail.count("let beforeColdAppFrame = reader.frame") == 1 and
         tail.count("let beforeColdScrollFrame = scroll.frame") == 1 and
         tail.index("let beforeColdScrollFrame = scroll.frame") < tail.index('try signal("02-epub8-cold", "start")') < tail.index("reader.terminate()") and
         tail.count("XCTAssertEqual(reader.frame, beforeColdAppFrame)") == 4 and
         tail.count("XCTAssertEqual(scroll.frame, beforeColdScrollFrame)") == 2 and
         tail.count("XCTAssertEqual(coldScroll.frame, beforeColdScrollFrame)") == 2 and
         "XCTAssertEqual(coldScroll.frame, scroll.frame)" not in tail,
         "immutable before-cold frame comparison, never dynamic proxy equality")
    need('try signal("01-epub8-return", "start")' in cold and
         cold.count('try signal("01-epub8-return"') == 2, "old clip retained")
    need('reader.wait(for: .notRunning, timeout: 30)' in tail and
         'reader.wait(for: .runningForeground, timeout: 75)' in tail, "actual XCTest process state gates")
    need('XCTAssertEqual(coldOwned.label, warmCatalogLabel)' in tail and
         'identifier: "owned-潮汐回声"' in tail and 'identifier BEGINSWITH %@ AND label == %@' in tail,
         "same actual normal catalog route")
    sources = selected(raw)
    store = sources["DuoReader/CollectionStore.swift"]
    shelf = sources["DuoReader/PersonalShelf.swift"]
    library = sources["DuoReader/LibraryView.swift"]
    startup = sources["DuoReader/ShelfView.swift"]
    threshold = raw["DuoReader/LibraryThreshold.swift"]
    controls = [
        (threshold, "Button(action: requestEntry)"),
        (threshold, '.accessibilityIdentifier("enter-library")'),
        (startup, '@State private var splash = !ProcessInfo.processInfo.arguments.contains("-nosplash")'),
        (startup, "LibraryThreshold(started: entranceStarted, ready: hallReady != nil"),
        (library, '.accessibilityIdentifier("personal-shelf")'),
        (library, '.accessibilityIdentifier("volume-\\(index)")'),
        (shelf, '.accessibilityIdentifier("owned-" + book.title)'),
        (shelf, '.accessibilityIdentifier("owned-ink-\\(i)")'),
        (shelf, '.accessibilityIdentifier("owned-close")'),
        (shelf, 'let target = citedParagraph ?? bound.paragraph'),
        (shelf, "store.selectTextParagraph(lease, expected: bound.progress, paragraph: target)"),
        (store, "source.belongs(to: lease.book.storageKey)"),
        (store, "source.matchesFile(file)"),
        (store, 'UserDefaults.standard.object(forKey: key + ".paragraph")'),
        (store, 'UserDefaults.standard.set(paragraph, forKey: key + ".paragraph")'),
        (store, 'return URL.applicationSupportDirectory.appendingPathComponent("Collection", isDirectory: true)'),
        (store, 'ProcessInfo.processInfo.arguments.contains("-passageUI")'),
        (store, 'UserDefaults.standard.set(7, forKey: key + ".paragraph")'),
        (raw["ci/epub8-first-readable-native-draft/target.py"], "same-session-first-readable-epub8-only"),
        (raw["ci/epub8-full-ax-review/COMPLETE_AX_FRAME.review.diff"], "clipped == inkFrame"),
        (raw["ci/a06-owned-cold-native-v4-draft/OwnedReadingAppearanceColdTests.swift"], "reader.wait(for: .notRunning, timeout: 30)"),
        (raw["ci/epub-d09/build_fixture.py"], 'NAME = "PocketOrbit.epub"'),
    ]
    for s, needle in controls:
        need(needle in s, "source control " + needle)
    if destination is not None:
        dst = destination.absolute()
        need(not dst.exists() and not dst.is_symlink() and dst.parent.is_dir() and
             dst.parent.resolve(strict=True) == dst.parent and
             not dst.resolve().is_relative_to(root) and not dst.resolve().is_relative_to(HERE),
             "fresh external test-only output with physical non-symlink parent")
        with dst.open("xb") as w:
            w.write(cold.encode("utf-8"))
        need(hashlib.sha256(dst.read_bytes()).hexdigest() == R["cold_sha256"], "emitted exact test")
    print("EPUB8 cold alternate: exact warm reconstruction, reversible test-only edits, selected reader source controls.")
    print("No Swift, app/source writes, native, runner, owner activation, receipt or actual cold proof.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    main(a.root, a.out)
