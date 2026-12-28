import hashlib,sys,json,pathlib,re
fixture = pathlib.Path(__file__).resolve().parents[1] / "docx-unique-sentence-review-draft" / "fixture_review.py"
if hashlib.sha256(fixture.read_bytes()).hexdigest() != "4491ec35c90418242bc5dda74363df3b3e324ec2b127b91d67765b04bbdc8d8d":
    raise ValueError("exact data definition mismatch")
import runpy
EXPECTED = runpy.run_path(str(fixture))["EXPECTED"]
def need(ok):
    if not ok:raise ValueError("exact test delta scope mismatch")
def sha(x):return hashlib.sha256(x).hexdigest()
def once(x,a,b):
    need(x.count(a)==1)
    return x.replace(a,b,1)
old=pathlib.Path(sys.argv[1]).read_bytes()
need(sha(old)=="419fe20bf1651dc3f2d8ff022109ba6f9f516a1b41c9c73a6534078376ac79d1")
s=old.decode()
s=once(s,"final class DOCXFormalBaselineRestoreTests:","final class DOCXDistinctSentenceRestoreTests:")
s=s.replace("HarborAnchor","HarborAnchorSentence")
s=once(s,"    func testExportDOCXAndReopen() throws {",'''    func testDistinctSentenceA() throws { try exportAndReopen("A", 0.27...0.43) }
    func testDistinctSentenceB() throws { try exportAndReopen("B", 0.55...0.71) }

    private func exportAndReopen(_ anchorCase: String, _ clippedBand: ClosedRange<CGFloat>) throws {''')
s=once(s,"phone-layout-","docx-distinct-sentence-")
match=re.search(r"        let expected = (\[.*\])\n",s)
need(match is not None and len(json.loads(match[1]))==29)
s=once(s,match[1],json.dumps(EXPECTED,ensure_ascii=False))
a=s.index("        var target: Int?");b=s.index("        tap(reader.buttons[\"owned-tools\"]",a)
s=s[:a]+'''        let anchor = 10
        func preCloseViewport() -> Bool {
            let row = reader.staticTexts["owned-ink-10"]
            guard row.exists, row.label == expected[anchor], firstVisible() == anchor else { return false }
            let frame = row.frame
            let view = scroll.frame.intersection(reader.frame)
            guard !frame.isEmpty, !view.isEmpty, frame.height.isFinite, view.minY.isFinite else { return false }
            let clipped = (view.minY - frame.minY) / frame.height
            return clippedBand.contains(clipped) && view.intersection(frame).height >= min(20, frame.height)
        }
        for _ in 0..<80 {
            if preCloseViewport() { break }
            if let first = firstVisible(), first > anchor { break }
            scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.64))
                .press(forDuration: 0.1, thenDragTo: scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.53)))
        }
        XCTAssertTrue(preCloseViewport(), "Distinct structural pre-close viewport; optical sentence separately pending")
        mark("docx-distinct-\\(anchorCase)-preclose-structural")
'''+s[b:]
s=once(s,'        tap(owned, "docx-reopen")\n        ready(notice, "docx-reopened-reflow")\n        ready(scroll, "docx-reopen-scroll")\n        let same = reader.staticTexts["owned-ink-\\(anchor)"]\n        XCTAssertTrue(same.waitForExistence(timeout:60))\n        XCTAssertEqual(same.label, expected[anchor])\n        let restoreDeadline = ProcessInfo.processInfo.systemUptime + 60','''        tap(owned, "docx-reopen")
        let restoreDeadline = ProcessInfo.processInfo.systemUptime + 60
        func restoreLeft() -> TimeInterval { max(0, restoreDeadline - ProcessInfo.processInfo.systemUptime) }
        ready(notice, "docx-reopened-reflow", timeout: restoreLeft())
        ready(scroll, "docx-reopen-scroll", timeout: restoreLeft())
        let same = reader.staticTexts["owned-ink-\\(anchor)"]
        XCTAssertTrue(same.waitForExistence(timeout: restoreLeft()))
        XCTAssertEqual(same.label, expected[anchor])''')
s=once(s,'        mark("docx-anchor-reopened-\\(anchor)")','        XCTAssertEqual(firstVisible(), anchor)\n        mark("docx-distinct-\\(anchorCase)-reopened-structural")')
tail=s.split('tap(owned, "docx-reopen")')[1]
need(not any(x in tail for x in ('.swipe','.press(','.coordinate(', 'scrollTo(')) and tail.count('systemUptime + 60')==1)
need(s.count('try signal(')==old.count(b'try signal(') and s.count('pick(reader, "reader", returned: owned)')==1)
out=pathlib.Path(sys.argv[2]);out.open('xb').write(s.encode());print(sha(out.read_bytes()))
