"""Same retained listener across synthetic viewports. No motion or audio hardware."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

lamp = Path("DuoReader/ReadingLamp.swift").read_text()

def span(start, end):
    a = lamp.index(start)
    return lamp[a:lamp.index(end, a)]

request = span("private final class LampRequest", "private final class LampSpeaker")
voice = span("@MainActor\nfinal class LampVoice", "    // The first import")
voice += span("    init() { speaker = LampSpeaker()", "    func prepare()")
voice += "    func prepare() {}\n"
voice += span("    private var volumeObservation:", "        if profile.identifier == StudioEdition.harborID")
voice += "        do {\n" + span("            let context = imported ?", "\n}\n") + "\n}\n"
voice = voice.replace(": ObservableObject", "").replace("@Published ", "")
voice = voice.replace("DispatchQueue.main.", "Clock.")
assert voice.count("Task { @MainActor [weak self] in") == 1
voice = voice.replace("Task { @MainActor [weak self] in", "Clock.enqueue { [weak self] in")

window = Path("DuoReader/HingeBookWindow.swift").read_text()
layout = span("    private var lampLayout: ReaderLayout {", "\n    }\n")
layout = layout.split("#endif\n")[1]
change = "        .onChange(of: viewport, initial: true) {\n"
assert lamp.count(change) == 1
assert "    @StateObject private var voice = LampVoice()" in lamp
assert "    @State private var requestedStart = false" in lamp
assert "    @State private var innerLayout: ReaderLayout?" in lamp
assert "    let line = text.lines[voice.index]" in lamp
assert 'Button { voice.toggle(text.lines, profile: playbackProfile, imported: localImport) }' in lamp
assert ".onDisappear { voice.stop() }" in lamp
assert "guard request.willSubmit() else { return }" in lamp
code = Path("ci/C06Handoff.swift").read_text()
for key, value in [
    ("VOICE", request + voice),
    ("GATE", "guard request.willSubmit() else { return }"),
    ("LAYOUT", layout),
    ("VIEWPORT", span(change,"\n        }\n")[len(change):]),
    ("APPEAR", span("        .onAppear {\n","\n        }\n").split("\n",1)[1]),
    ("LABEL", span("    private var chapterLabel: String {","\n    }\n").split("{",1)[1]),
    ("SOURCE", next(x.strip() for x in window.splitlines() if "let source = hinge.status" in x)),
]:
    assert code.count("/*"+key+"*/") == 1
    code = code.replace("/*"+key+"*/", value)
image = "swift:6.2.3-noble@sha256:6dd90eb2359663a2cde8f03e9951f488b23134b3b8fce20e9dcb6cada75dd803"
with tempfile.TemporaryDirectory() as folder:
    for name in ("ReaderLayout.swift", "LampText.swift"):
        shutil.copyfile(Path("DuoReader", name), Path(folder, name))
    Path(folder,"Probe.swift").write_text(code)
    Path(folder,"Lamp.swift").write_text(lamp)
    subprocess.run(["docker","run","--rm","--network=none","--cap-drop=ALL",
                    "--security-opt=no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
                    "--env","HOME=/tmp","-v",folder + ":/input:ro",image,"sh","-ec",
                    "swiftc --version && swiftc -frontend -parse /input/Lamp.swift && "
                    "swiftc -parse-as-library /input/Probe.swift /input/ReaderLayout.swift /input/LampText.swift "
                    "-o /tmp/test && echo C06 compiled && timeout 30 /tmp/test"], check=True)
