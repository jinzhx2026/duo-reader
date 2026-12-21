"""Disposable simulator harness. No system voice lookup or sound in this lane."""
from pathlib import Path
import json
import sys

def install(inject):
    lamp = Path("DuoReader/ReadingLamp.swift").read_text()

    def span(start, end):
        a = lamp.index(start, lamp.index("private final class LampSpeaker"))
        return lamp[a:lamp.index(end, a)]

    # Retain the real queue, request validity, cancellation and willSubmit guard.
    # Both app warmup and lamp preparation must stay independent of the host catalog.
    inject("ReadingLamp", span("        // Voice services", "    func read(_ line:"), "    }\n\n")
    inject("ReadingLamp", "        queue.async { [self] in\n            guard request.valid else { return }",
           """        let ticket = SelectionGate.shared.issue(line)
        queue.async { [self] in
            guard request.valid else { return }""")
    inject("ReadingLamp", span("            let list = catalogLock.withLock { choices }",
                               "            guard request.willSubmit()"),
           """            SelectionGate.shared.resolve(ticket)
""")
    inject("ReadingLamp", span('            let tier = ["标准"', '            speaker.speak(item)') + "            speaker.speak(item)",
           '            SelectionGate.shared.event("sink", ticket)')
    inject("PersonalShelf", '                    self.lamp = next\n',
           '                    self.lamp = next\n                    if target == 4 { SelectionGate.shared.release(1) }\n')
    path = Path("DuoReader/ImportedAudioFixture.swift")
    with path.open("a") as out:
        out.write(r"""
// Each ticket captures the original line before the queue can be stalled.
// Only explicit UI actions release the first two resolutions.
final class SelectionGate: @unchecked Sendable {
    static let shared = SelectionGate()
    private let lock = NSLock()
    private var issued = 0
    private let permits = [DispatchSemaphore(value: 0), DispatchSemaphore(value: 0)]
    typealias Ticket = (id: Int, paragraph: Int)
    func event(_ kind: String, _ ticket: Ticket) {
        ListenTrace.shared.stage("\(kind).\(ticket.id).\(ticket.paragraph)", self)
    }
    func issue(_ line: String) -> Ticket {
        let id = lock.withLock { issued += 1; return issued }
        let ticket: Ticket = (id, (ListenPlan.paragraphs.firstIndex(of: line) ?? -1) + 1)
        event("issue", ticket)
        if id == 3 { release(2) }
        return ticket
    }
    func release(_ id: Int) {
        ListenTrace.shared.stage("release.\(id)", self)
        permits[id - 1].signal()
    }
    func resolve(_ ticket: Ticket) {
        precondition(!Thread.isMainThread)
        event("begin", ticket)
        if ticket.id <= 2 {
            precondition(permits[ticket.id - 1].wait(timeout: .now() + 180) == .success)
        }
        event("resolved", ticket)
    }
}
""")
    ui = Path("DuoReaderUITests/ImportedAudioTests.swift")
    body = ui.read_text()
    needle = "        lamp(5, heard: false)\n"
    assert body.count(needle) == 1
    ui.write_text(body.replace(needle, needle + r"""
        // Let the second lookup hit the unmodified production watchdog.
        tap("lamp-play")
        XCTAssertTrue(play.wait(for: \.label, toEqual: "暂停", timeout: 10))
        XCTAssertTrue(position.wait(for: \.label, toEqual: "音色尚未就绪，请稍后重新播放", timeout: 75))
        XCTAssertEqual(play.label, "朗读")
        print("A04 GATE timeout observed, explicit retry next")
        for action in ["retry", "hot"] {
            tap("lamp-play")
            XCTAssertTrue(play.wait(for: \.label, toEqual: "暂停", timeout: 10))
            tap("lamp-play")
            XCTAssertTrue(play.wait(for: \.label, toEqual: "朗读", timeout: 10))
            print("A04 GATE", action, "returned to idle")
        }
"""))

def verify(base):
    events = json.loads((Path(base) / "audio-epub.json").read_text())
    trace = []
    for event in events:
        key = event["name"].split("-ObjectIdentifier")[0].removeprefix("stage-")
        if key in ("ready", "synth"):
            continue
        if key in ("request", "pause", "turn", "return"):
            key += "." + str(event["page"])
        trace.append(key)
        print("A04 GATE", key, round(event["time"] - events[0]["time"], 3), flush=True)
    assert trace == [
        "request.3", "issue.1.3", "begin.1.3", "pause.3", "turn.4", "turn.5",
        "release.1", "resolved.1.3",
        "request.5", "issue.2.5", "begin.2.5", "timeout",
        "request.5", "issue.3.5", "release.2", "resolved.2.5",
        "begin.3.5", "resolved.3.5", "sink.3.5", "pause.5",
        "request.5", "issue.4.5", "begin.4.5", "resolved.4.5", "sink.4.5",
        "pause.5", "return.5"
    ], trace
    print("A04 GATE PASS: controlled selection and spy only")

if __name__ == "__main__":
    verify(sys.argv[1])
