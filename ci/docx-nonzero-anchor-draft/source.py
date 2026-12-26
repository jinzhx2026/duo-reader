"""Review-only source transformations for the distinct long DOCX anchor case."""
import json
from pathlib import Path
import fixture as f
PINS={"DOCXRootTests.swift":"f938effa40a17d603edebe943e67b91206dc1b62baaa42f47fe047063ae6063d",
      "Courier.swift":"da424a065745043921df528354d2a5308dc5a66d4177c802491fe54937c6f035",
      "project.yml":"d01e561cf9f1375f44f77480dd39fc522701aa7a12ea5216452a4938e635bbe1"}
BASE="baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89"
POST="77956f1afeb934220c76ddc456588bddcc3b2fcfa77fd110cc7b2d9ac34e0dc7"
def once(s,a,b):
    if s.count(a)!=1:raise ValueError("source drift")
    return s.replace(a,b)
TAIL=r'''        let expected = __ROWS__
        let scroll = reader.scrollViews.firstMatch
        ready(scroll, "docx-scroll")
        func seen(_ index: Int) -> Bool {
            let ink = reader.staticTexts["owned-ink-\(index)"]
            guard ink.exists else { return false }
            let bounds = ink.frame
            return !bounds.isEmpty && scroll.frame.intersection(bounds).height >= min(20, bounds.height)
        }
        func firstVisible() -> Int? {
            expected.indices.first(where: seen)
        }
        // Require original first paragraph at first entry; later paragraphs
        // must be reached by real scrolling, not a seed or injected position.
        XCTAssertTrue(seen(0))
        XCTAssertEqual(reader.staticTexts["owned-ink-0"].label, expected[0])
        var target: Int?
        for _ in 0..<80 {
            if let i = firstVisible(), (10...25).contains(i), !seen(0) {
                target = i
                break
            }
            scroll.swipeUp(velocity: .slow)
        }
        let anchor = try XCTUnwrap(target, "long document never reached a nonzero semantic anchor")
        XCTAssertEqual(firstVisible(), anchor)
        XCTAssertEqual(reader.staticTexts["owned-ink-\(anchor)"].label, expected[anchor])
        XCTAssertFalse(seen(0))
        mark("docx-anchor-target-\(anchor)")
        tap(reader.buttons["owned-tools"], "docx-tools")
        ready(reader.buttons["listen-now"], "docx-listen")
        tap(reader.buttons["owned-close"], "docx-close")
        // A stale management node must not substitute for the real shelf.
        let deadline = ProcessInfo.processInfo.systemUptime + 60
        func left() -> TimeInterval { max(0, deadline-ProcessInfo.processInfo.systemUptime) }
        XCTAssertTrue(reader.buttons["owned-close"].waitForNonExistence(timeout: left()))
        XCTAssertTrue(reader.staticTexts["owned-ink-\(anchor)"].waitForNonExistence(timeout: left()))
        let recent = reader.buttons.matching(NSPredicate(format:"identifier BEGINSWITH %@ AND label == %@","volume-","HarborAnchor"))
        XCTAssertTrue(recent.firstMatch.waitForExistence(timeout: left()))
        XCTAssertEqual(recent.count,1)
        XCTAssertTrue(recent.firstMatch.wait(for: \.isEnabled, toEqual:true, timeout:left()))
        XCTAssertGreaterThan(left(),0)
        ready(reader.buttons["personal-shelf"], "docx-return-shelf", timeout: left())
        tap(reader.buttons["personal-shelf"], "docx-reopen-inventory")
        ready(owned, "docx-reopen-owned")
        tap(owned, "docx-reopen")
        ready(notice, "docx-reopened-reflow")
        ready(scroll, "docx-reopen-scroll")
        let same = reader.staticTexts["owned-ink-\(anchor)"]
        XCTAssertTrue(same.waitForExistence(timeout:60))
        XCTAssertEqual(same.label, expected[anchor])
        let restoreDeadline = ProcessInfo.processInfo.systemUptime + 60
        while !seen(anchor) && ProcessInfo.processInfo.systemUptime < restoreDeadline {
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        }
        XCTAssertTrue(seen(anchor))
        XCTAssertFalse(seen(0))
        mark("docx-anchor-reopened-\(anchor)")
'''
def sources(root):
    result={}
    for name,want in PINS.items():
        raw=(root/"ci/docx-d09"/name).read_bytes()
        if f.sha(raw)!=want:raise ValueError("original source drift "+name)
        body=raw.decode().replace("Harbor","HarborAnchor")
        if name=="DOCXRootTests.swift":
            start=body.index("        let expected = ")
            end=body.index('        try signal("02-import", "end")',start)
            body=body[:start]+TAIL.replace("__ROWS__",json.dumps(f.EXPECTED,ensure_ascii=False))+body[end:]
        result[name]=body
    return result
def observe(raw):
    if f.sha(raw) not in (BASE,POST):raise ValueError("product/position candidate drift")
    s=raw.decode()
    s=once(s,"        keep(requestedParagraph ?? readingAnchor ?? reading.page)",
        '''        keep(requestedParagraph ?? readingAnchor ?? reading.page)
        if volume.file == "__DIGEST__.docx", let measured = readingAnchor, requestedParagraph == nil,
           (10...25).contains(measured), UserDefaults.standard.integer(forKey: key) == measured {
            try? Data([UInt8(measured)]).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("d09-docx-close-anchor"), options: .atomic)
        }''')
    old="if let i = readingAnchor, !closing, lamp == nil { keep(i) }"
    s=once(s,old,old+'''
                        if volume.file == "__DIGEST__.docx", let i = readingAnchor,
                           !closing, lamp == nil, requestedParagraph == i,
                           (10...25).contains(i),
                           FileManager.default.fileExists(atPath: FileManager.default.temporaryDirectory.appendingPathComponent("d09-docx-close-anchor").path),
                           UserDefaults.standard.integer(forKey: key) == i {
                            try? Data([UInt8(i)]).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("d09-docx-restored-anchor"), options: .atomic)
                        }''')
    return s.replace("__DIGEST__",f.DIGEST)
