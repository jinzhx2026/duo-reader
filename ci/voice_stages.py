"""Opt-in A04 event probes. Never change selection, watchdogs, or queue placement."""
from pathlib import Path
import json
import sys

def patch(src):
    def sub(old, new):
        nonlocal src
        if src.count(old) != 1:
            raise ValueError("re-audit production seam " + old[:55])
        src = src.replace(old, new)

    def before(old, mark):
        sub(old, mark + "\n" + old)

    def after(old, mark):
        sub(old, old + "\n" + mark)

    t = "A04Trace.shared"
    after("private final class LampRequest: @unchecked Sendable {", "    let generation = A04Trace.shared.serial()")
    before("    private let catalogLock = NSLock()", "    let traceSpeaker = A04Trace.shared.speaker()")
    after("        waiting = voice", "        A04Trace.shared.log(.warm, voice.speaker.traceSpeaker)")
    before("            if !StudioEdition.isStudio(playbackProfile.identifier) { voice.prepare() }",
           "            voice.traceEntry()")
    before("    static func warmImport() {", "    func traceEntry() { A04Trace.shared.log(.entry, speaker.traceSpeaker) }")
    after("func prepare(loaded: @escaping ([LampChoice]) -> Void, ready: @escaping () -> Void) {",
          "        A04Trace.shared.log(.prepare, traceSpeaker)")
    sub("if synth == nil { synth = AVSpeechSynthesizer() }",
        "if synth == nil { synth = A04Trace.shared.measure(.synth, traceSpeaker, 0, { AVSpeechSynthesizer() }) }")
    before("            ready()", "            A04Trace.shared.log(.ready, traceSpeaker)")
    sub('AVSpeechSynthesisVoice(language: "zh-CN")',
        'A04Trace.shared.measure(.discovery, traceSpeaker, 0, { AVSpeechSynthesisVoice(language: "zh-CN") })')
    sub("AVSpeechSynthesisVoice.speechVoices().filter",
        "A04Trace.shared.measure(.enumeration, traceSpeaker, 0, { AVSpeechSynthesisVoice.speechVoices() })!.filter")
    before("            loaded(list)", "            A04Trace.shared.log(.catalog, traceSpeaker)")
    after("        active = request", "        A04Trace.shared.log(.request, speaker.traceSpeaker, request.generation)")
    before("        active?.cancel()", "        if let active { A04Trace.shared.log(.cancel, speaker.traceSpeaker, active.generation) }")
    sub("            self.stop()\n            if request.didSubmit",
        "            A04Trace.shared.log(.timeout, self.speaker.traceSpeaker, request.generation)\n"
        "            self.stop()\n            if request.didSubmit")
    for old, stage in [('notice = "准备整页叙述"', "narrated"), ('notice = "准备离线朗读"', "studio")]:
        before("            " + old, f"            {t}.log(.{stage}, speaker.traceSpeaker, request.generation)")
    after("              update: @escaping (NSRange?, String?) -> Void) {",
          "        let g = request.generation\n        A04Trace.shared.log(.read, traceSpeaker, g)")
    before("            let speaker = synth ?? AVSpeechSynthesizer()",
           """            let span = A04Trace.shared.serial()
            A04Trace.shared.log(.work, traceSpeaker, g, .begin, span)
            defer { A04Trace.shared.log(.work, traceSpeaker, g, .end, span) }""")
    sub("synth ?? AVSpeechSynthesizer()", "synth ?? A04Trace.shared.measure(.synth, traceSpeaker, g, { AVSpeechSynthesizer() })!")
    before("            let saved = selected?.voice",
           "            if selected != nil { A04Trace.shared.log(.saved, traceSpeaker, g) }")
    sub("AVSpeechSynthesisVoice(identifier: profile.identifier)",
        "A04Trace.shared.measure(.identifier, traceSpeaker, g, { AVSpeechSynthesisVoice(identifier: profile.identifier) })")
    before("            detector.processString(context)", "            A04Trace.shared.log(.detector, traceSpeaker, g)")
    after("            let manual = chinese && forcedLanguage == nil ? saved : nil",
          "            A04Trace.shared.log(manual == nil ? .automatic : .manual, traceSpeaker, g)")
    before("        let key = Self.code(tag)",
           '        A04Trace.shared.log(Self.code(tag) == "zh-cn" ? .mandarin : .otherLanguage, traceSpeaker, g)')
    sub("preferredVoice(_ tag: String)", "preferredVoice(_ tag: String, generation g: Int)")
    sub("preferredVoice(language)", "preferredVoice(language, generation: g)")
    sub("if let best { return best }", "if let best { A04Trace.shared.log(.ranked, traceSpeaker, g); return best }")
    sub("AVSpeechSynthesisVoice(language: tag)",
        "A04Trace.shared.measure(.language, traceSpeaker, g, { AVSpeechSynthesisVoice(language: tag) })")
    before("            return system", "            A04Trace.shared.log(.fallback, traceSpeaker, g)")
    before("        return candidates.first", "        if !candidates.isEmpty { A04Trace.shared.log(.regional, traceSpeaker, g) }")
    before('                update(nil, "未找到匹配的系统语音，仍可逐句阅读")',
           "                A04Trace.shared.log(.unavailable, traceSpeaker, g)")
    before("            let item = profile.utterance(line, voice: voice)",
           "            A04Trace.shared.log(.selected, traceSpeaker, g, quality: Self.grade(voice))")
    sub("guard request.willSubmit() else { return }",
        "guard request.willSubmit() else { A04Trace.shared.log(.rejected, traceSpeaker, g); return }")
    before("            speaker.speak(item)",
           "            A04Trace.shared.bind(item, g)\n            A04Trace.shared.log(.submitted, traceSpeaker, g, quality: Self.grade(voice))")
    before("    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish",
           """    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didStart utterance: AVSpeechUtterance) {
        A04Trace.shared.callback(.didStart, utterance, traceSpeaker)
    }
""")
    before("            self.reply?(range, nil)", "            A04Trace.shared.callback(.range, utterance, self.traceSpeaker)")
    after("    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didCancel utterance: AVSpeechUtterance) {", "        A04Trace.shared.callback(.didCancel, utterance, traceSpeaker)")
    before("            action(nil, error)", "            A04Trace.shared.callback(error == nil ? .finished : .reset, utterance, self.traceSpeaker)")

    after('            let item = profile.utterance(line, voice: voice)', """
            A04Trace.shared.log(item.speechString == "清晨的小船沿着河岸慢慢前行，船上的孩子看着一群白鹭飞过石桥，远处的灯塔还亮着微弱的灯光。" ? .firstText : (item.speechString == "傍晚的渔船回到安静的港湾，岸上的人们收起缆绳，沿着铺满落叶的小路走回温暖的家。" ? .lastText : .mismatch), traceSpeaker, g)""")
    after('                        self.notice = "本页已读完"', '                        A04Trace.shared.log(.completedPage, 0)')
    before('        active?.cancel()', '        if notice.isEmpty { A04Trace.shared.log(.clearedPage, 0) }')
    sub('        .onDisappear { voice.stop() }','        .onDisappear { A04Trace.shared.log(.disappeared, 0); voice.stop() }')
    button = next(x for x in src.splitlines() if "Button { voice.stop(" in x and "; settings = true" in x)
    sub(button,button.replace("Button { ", "Button { A04Trace.shared.log(.openSettings, 0); "))
    before("    private let catalogLock = NSLock()", "    private var interruptedOnce = false")
    after("            self.reply?(range, nil)", """
            if !self.interruptedOnce {
                self.interruptedOnce = true
                let accepted = synthesizer.stopSpeaking(at: .immediate)
                A04Trace.shared.callback(accepted ? .stopAccepted : .stopRejected, utterance, self.traceSpeaker)
            }""")
    sub("                Button { voice.toggle(text.lines, profile: playbackProfile, imported: localImport) } label: {",
        "                Button { A04Trace.shared.log(.retryTap, 0); voice.toggle(text.lines, profile: playbackProfile, imported: localImport) } label: {")
    return src

def install(inject):
    lamp = Path("DuoReader/ReadingLamp.swift")
    lamp.write_text(patch(lamp.read_text()))
    for folder, name in [("DuoReader", "A04Trace"), ("DuoReaderUITests", "A04TraceTests")]:
        with (Path(folder) / (name + ".swift")).open("x") as dest:
            dest.write(Path("ci", name + ".swift").read_text())
    inject("DuoReaderApp", "init() { LampVoice.warmImport() }",
           "init() { A04Trace.shared.start(); LampVoice.warmImport() }")
    inject("PersonalShelf", "                                    let next = LampText(paragraphs[i])",
           "                                    A04Trace.shared.log(.tap, 0)\n                                    let next = LampText(paragraphs[i])")
    inject("PersonalShelf", "                }) { self.lamp = nil }",
           "                }) { A04Trace.shared.log(.close, 0); self.lamp = nil }")

STAGES = set("""created mandarin otherLanguage rejected warm prepare ready synth discovery enumeration catalog tap entry request
read work identifier saved automatic language manual ranked fallback regional
detector unavailable selected submitted didStart range finished cancel timeout
firstText lastText mismatch completedPage openSettings disappeared clearedPage studio narrated close pcm stopAccepted stopRejected didCancel retryTap stuck reset""".split())
FIELDS = set("ns speaker generation span quality stage edge".split())
SPANS = {"synth", "discovery", "enumeration", "identifier", "language", "work"}

def require(ok):
    if not ok:
        raise ValueError("invalid A04 metadata")

def report(events):
    require(type(events) is list and 0 < len(events) <= 10000)
    opened, used, lines = {}, set(), []
    last = -1
    for e in events:
        require(type(e) is dict and e.keys() == FIELDS)
        n, s, g, span, q = [e[k] for k in ("ns", "speaker", "generation", "span", "quality")]
        require(all(type(v) is int for v in (n, s, g, span, q)))
        require(last <= n <= 3600 * 10**9 and n >= 0 and all(0 <= v <= 100000 for v in (s,g,span)))
        last = n
        kind, edge = e["stage"], e["edge"]
        require(kind in STAGES and edge in ("begin", "end", "empty", "mark"))
        require(q in (0,1,2) if kind in ("selected","submitted") else q == -1)
        require((kind in SPANS and span > 0 and edge != "mark") or
                (kind not in SPANS and not span and edge == "mark"))
        label = f"s{s} g{g} {kind}"
        suffix = "" if q < 0 else " quality=" + ["standard","enhanced","premium"][q]
        if edge == "begin":
            require(span not in used)
            used.add(span)
            opened[span] = (label, n)
        elif edge in ("end", "empty"):
            require(span in opened and opened[span][0] == label)
            suffix = f" duration_ms={(n-opened.pop(span)[1])/1e6:.3f}"
        lines.append(f"{n/1e6:.3f}ms {label} {edge}{suffix}")
    for label, start in opened.values():
        lines.append(f"{label} NOT_RETURNED_AT_CHECKPOINT since_ms={start/1e6:.3f}")
    for e in events:
        if e["stage"] == "read" and not any(x["stage"] == "work" and x["speaker"] == e["speaker"]
                and x["generation"] == e["generation"] for x in events):
            lines.append(f's{e["speaker"]} g{e["generation"]} read NO_WORK_OBSERVED')
    lines.append("ACOUSTIC_FIRST_SOUND=UNMEASURED")
    return "\n".join(lines) + "\n"

def warm_pair(events):
    """Check two separately attributable entries in one process-local trace."""
    bounds = [(i, e["stage"]) for i, e in enumerate(events) if e["stage"] in ("tap", "close")]
    require([stage for _, stage in bounds] == ["tap", "close", "tap", "close"])
    seen = set()
    results = []
    for n, ((start, _), (end, _)) in enumerate(zip(bounds[::2], bounds[1::2]), 1):
        stages = events[start + 1:end]
        entries = [e for e in stages if e["stage"] == "entry"]
        requests = [e for e in stages if e["stage"] == "request"]
        require(len(entries) == 1 and requests)
        entry, request = entries[0], requests[0]
        g, s = request["generation"], request["speaker"]
        require(g > 0 and s > 0 and entry["speaker"] == s and stages.index(entry) < stages.index(request))
        generations = {e["generation"] for e in requests}
        require(0 not in generations and not (generations & seen))
        seen.update(generations)
        require(not any(e["generation"] in generations and e["stage"] == "submitted" for e in events[end + 1:]))
        phases = []
        for kind in ("submitted", "didStart", "range"):
            matches = [e for e in stages if e["generation"] == g and e["speaker"] == s and e["stage"] == kind]
            require(len(matches) == 1)
            phases.append(matches[0])
        require(stages.index(request) < stages.index(phases[0]) < stages.index(phases[1]) < stages.index(phases[2]))
        values = [(e["ns"] - events[start]["ns"]) / 1e6 for e in phases]
        quality = ["standard", "enhanced", "premium"][phases[0]["quality"]]
        results.append(f"A04 entry={n} generation={g} quality={quality} tap_to_submit_ms={values[0]:.3f} "
                       f"tap_to_didStart_ms={values[1]:.3f} tap_to_first_range_ms={values[2]:.3f}")
    return "\n".join(results) + "\n"


def cancel_pair(events):
    kinds = [e["stage"] for e in events]
    def ids(stage):
        return [e["generation"] for e in events if e["stage"] == stage]
    submitted = ids("submitted")
    require(len(submitted) == 2 and len(set(submitted)) == 2)
    first, second = submitted
    for stage in ["request", "didStart", "range"]:
        require(ids(stage) == submitted)
    require(ids("stopAccepted") == [first] and ids("reset") == [first])
    require(first in ids("didCancel") and first not in ids("finished"))
    require(kinds.count("retryTap") == 1 and kinds.index("reset") < kinds.index("retryTap"))
    require([e["generation"] for e in events[kinds.index("retryTap"):] if e["stage"] == "request"] == [second])
    require(kinds.count("close") == 1 and not ids("stopRejected") and not ids("timeout"))
    # The delegate records raw callbacks even after stopForExit has
    # invalidated the active generation. Never consume that as a reset.
    require(first > 0 and second > 0 and not ids("finished"))
    require(ids("cancel") == [first, second])
    close = kinds.index("close")
    end = events[close]
    tail = events[close+1:]
    require(len(tail) <= 1)
    if tail:
        late = tail[0]
        require(late["stage"] == "didCancel" and late["generation"] == second)
        require(0 < late["ns"] - end["ns"] <= 1_000_000_000)
    require([e["generation"] for e in events[:close] if e["stage"] == "didCancel"] == [first])
    for gen in submitted:
        speaker = next(e["speaker"] for e in events if e["generation"] == gen and e["stage"] == "request")
        require(speaker > 0 and all(e["speaker"] == speaker for e in events if e["generation"] == gen))
    require(all(e["generation"] in (0, first, second) for e in events
                if e["stage"] in {"cancel","didCancel","reset","range","didStart","request","submitted"}))
    require(ids("selected") == submitted)
    picks = [e["quality"] for e in events if e["stage"] in ("selected", "submitted")]
    require(len(set(picks)) == 1)
    order = ["tap", "entry", "request", "selected", "submitted", "didStart", "range",
             "didCancel", "reset", "cancel", "retryTap", "request", "selected", "submitted",
             "didStart", "range", "cancel", "close"]
    require([k for k in kinds[:close+1] if k in order] == order)
    require(kinds.index("range") < kinds.index("stopAccepted") < kinds.index("retryTap"))
    require(not any(e["generation"] == first and e["stage"] in ("finished","range","didStart","submitted")
                    for e in events[kinds.index("reset")+1:]))

if __name__ == "__main__":
    try:
        events = json.loads(Path(sys.argv[1]).read_bytes())
        summary = report(events)
    except (OSError, ValueError, TypeError, KeyError):
        raise SystemExit("A04 missing or invalid metadata; no result")
    path = Path(sys.argv[2])
    path.write_text(summary)
    print(summary, end="")
    if sys.argv[3:4] == ["1"]:
        try:
            pair = warm_pair(events)
        except ValueError:
            raise SystemExit("A04 pair missing separate request/submit/start/range/close evidence")
        path.write_text(summary + pair)
        print(pair, end="")
    else:
        kinds = [e["stage"] for e in events]
        if kinds.count("tap") != 1 or not {"entry", "request", "close"} <= set(kinds):
            raise SystemExit("A04 incomplete entry/close observation")

    if sys.argv[3:4] == ["0"]:
        def seq(stage):
            return [e["generation"] for e in events if e["stage"] == stage]
        gens = seq("submitted")
        require(len(gens)==4 and len(set(gens))==4 and seq("request")==gens)
        a,b,c,d=gens
        require(seq("firstText")==[a,b,d] and seq("lastText")==[c])
        require(seq("finished")==[b,c] and seq("range")==gens and seq("didStart")==gens)
        require(seq("stopAccepted")==[a] and seq("reset")==[a] and seq("cancel")==[a,d] and seq("didCancel")==[a,d])
        require(not any(seq(x) for x in ("timeout","stopRejected","mismatch","stuck")))
        order = "tap submitted didStart range stopAccepted didCancel reset cancel retryTap submitted didStart range finished submitted didStart range finished completedPage openSettings retryTap submitted didStart range openSettings cancel didCancel close".split()
        require([k for k in kinds if k in order]==order)
        print("CANCEL_UI PASS joint cancellation recovery completion replay and active stop")
