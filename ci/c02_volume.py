"""Run the real LampVoice volume/stop/request path with deterministic delivery."""
from pathlib import Path
import os
import sys
import subprocess
import tempfile

lamp = Path("DuoReader/ReadingLamp.swift").read_text()

def span(start, end):
    a = lamp.index(start)
    return lamp[a:lamp.index(end, a)]

request = span("private final class LampRequest", "private final class LampSpeaker")
voice = span("@MainActor\nfinal class LampVoice", "    // The first import")
voice += span("    init() { speaker = LampSpeaker()", "    func prepare()")
voice += "    func prepare() { fatalError() }\n"
voice += span("    private var volumeObservation:", "        if profile.identifier == StudioEdition.harborID")
voice += "        do {\n" + span("            let context = imported ?", "\n}\n") + "\n}\n"
voice = voice.replace(": ObservableObject", "").replace("@Published ", "")
voice = voice.replace("DispatchQueue.main.", "Clock.")
assert voice.count("Task { @MainActor [weak self] in") == 1
voice = voice.replace("Task { @MainActor [weak self] in", "Clock.enqueue { [weak self] in")
assert "voice.toggle(text.lines, profile: playbackProfile, imported: localImport)" in lamp
assert ".onDisappear {" in lamp
assert "}) { self.lamp = nil }" in Path("DuoReader/PersonalShelf.swift").read_text()
button = span("            Button(action: ", '                Image(systemName: "xmark").frame(width: 44, height: 44)').splitlines()[-1].strip()
assert button.startswith("Button(action: ") and button.endswith(") {"), button
action = button[len("Button(action: "):-3]
guard = "guard request.willSubmit() else { return }"
assert guard in span("    func read(_ line:", "            speaker.speak(item)")
code = Path("ci/C02Volume.swift").read_text()
lifecycle = sys.argv[1:] == ["--lifecycle"]
if lifecycle or sys.argv[1:] == ["--interruption"]:
    # Reuse the C02 session, clock and request sink, not its zero-volume cases.
    code = code.split("@main @MainActor struct Probe")[0] + Path("ci/C03Transfer.swift").read_text()

    def handler(notification):
        marker = ".onReceive(NotificationCenter.default.publisher(for: AVAudioSession." + notification + ")) { event in\n"
        return span(marker, "\n        }\n")[len(marker):]

    page = "        .onChange(of: page) {\n"
    button_play = span("                Button { voice.toggle(", " } label: {").split("Button { ")[1]
    for k,v in [
        ("CLOSE_BODY",action[1:-1]),
        ("DISAPPEAR",span("        .onDisappear { ", " }").split("{ ")[1]),
        ("PHASE",span("        .onChange(of: phase) {\n", "\n        }\n").split("\n",1)[1]),
        ("SETTINGS",span("            Button { voice.stop(); settings = true", " } label: {").split("{ ")[1]),
        ("RETURN",span("returnToBook: { ", " })").split("{ ")[1]),
        ("CHANGE",span("    private func changePage", "    private var heading:")),
        ("PAGE",span(page, "\n        }\n")[len(page):]),
        ("PLAY",button_play),
        ("NEXT",span("                    if voice.index + 1 < text.lines.count", "\n                } label: {")),
        ("INTERRUPT",handler("interruptionNotification")),
        ("ROUTE",handler("routeChangeNotification")),
    ]:
        assert code.count("/*"+k+"*/") == 1
        code = code.replace("/*"+k+"*/",v)
    assert action.startswith("{") and action.endswith("}")
elif sys.argv[1:]:
    raise SystemExit("unexpected probe")
for k,v in [("VOICE",request+voice), ("GATE",guard)]:
    assert code.count("/*"+k+"*/") == 1
    code = code.replace("/*"+k+"*/",v)
if not sys.argv[1:]:
    assert code.count("/*CLOSE*/") == 1
    if "stopForExit()" in action:
        helper = span("    private func stopForExit() {", "\n    }").split("{",1)[1]
        action = action.replace("stopForExit()", helper.strip())
        code = code.replace("let action: () -> Void", "var transfer: (backward: Bool, resume: Bool)? = nil\n        let action: () -> Void")
    code = code.replace("/*CLOSE*/",action)
image = "swift:6.2.3-noble@sha256:6dd90eb2359663a2cde8f03e9951f488b23134b3b8fce20e9dcb6cada75dd803"
with tempfile.TemporaryDirectory() as folder:
    Path(folder,"Probe.swift").write_text(code)
    Path(folder,"Lamp.swift").write_text(lamp)
    subprocess.run(["docker","run","--rm","--network=none","--cap-drop=ALL",
                    "--security-opt=no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
                    "--env","HOME=/tmp","-v",folder + ":/input:ro",image,"sh","-ec",
                    "swiftc --version && swiftc -frontend -parse /input/Lamp.swift && "
                    "swiftc -parse-as-library " + ("-D LIFECYCLE " if lifecycle else "") + "/input/Probe.swift -o /tmp/test && echo LampVoice compiled && timeout 30 /tmp/test"], check=True)
