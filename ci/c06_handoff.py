"""Same retained listener across synthetic viewports. No motion or audio hardware."""
from pathlib import Path
import os
import sys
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
assert ".onDisappear { stopForExit() }" in lamp
stop_body = span("    private func stopForExit() {", "\n    }").split("{", 1)[1]
assert stop_body.index("transfer?.resume = false") < stop_body.index("voice.stop()")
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
if sys.argv[1:] == ["--ownership"]:
    settings = Path("DuoReader/LampSettings.swift").read_text()
    file = Path("DuoReader/ImportListening.swift").read_text()
    assert "LampVoice(sharing: reader)" in settings and "LampVoice.takeImportVoice()" in settings
    assert 'Button {\n            silence()\n            voice.prepare()' in file
    assert '.disabled(loading)\n        .accessibilityIdentifier("listen-file")' in file
    assert '.onAppear { startWhenVisible(book) }' in file
    assert ('let parsed = await Task.detached(priority: .userInitiated) { try ImportedBook.open(url) }.result\n'
            '                guard !lifetime.ended else { return }\n'
            '                let result = try parsed.get()') in file
    assert 'Button { toggle(book) }' in file and '.onDisappear { sample.stop() }' in settings
    code = code.split("struct Viewport {")[0]
    code = code.replace("    var active = false", "    var changes = [Bool]()\n    var active = false")
    code = code.replace("{ active = value }", """{
        precondition(value || options == .notifyOthersOnDeactivation)
        changes.append(value)
        active = value
    }""")
    assert "changes.append(value)" in code
    code = code.replace("precondition(context.hasSuffix(line))", "precondition(context.contains(line))")
    code += Path("ci/C06Ownership.swift").read_text()
    for key, body in [
        ("SILENCE",settings.split("ImportListening(profile: profile, voice: fileReader")[1].split(") {",1)[1].split("\n                    }")[0]),
        ("PREVIEW",settings.split('Button(sample.playing ? "停止试听" : "试听这两句") {')[1].split("\n                    }")[0]),
        ("OPEN",file.split("let result = try parsed.get()\n")[1].split("\n            } catch")[0]),
        ("METHODS",file.split("    private func startWhenVisible")[1].split("    private func load(")[0]),
    ]:
        assert code.count("/*"+key+"*/") == 1
        code = code.replace("/*"+key+"*/",body)
elif sys.argv[1:] == ["--parse-exit"]:
    settings = Path("DuoReader/LampSettings.swift").read_text()
    file = Path("DuoReader/ImportListening.swift").read_text()
    assert 'ReaderServiceDesk(start: .voice, voice: voice' in lamp
    assert '"listen-return"' in settings
    assert "}) { self.lamp = nil }" in Path("DuoReader/PersonalShelf.swift").read_text()
    assert '"lamp-done"' in settings and 'case .voice: LampSettings(' in settings
    assert '.disabled(loading)' in file and '.onAppear { startWhenVisible(book) }' in file
    assert 'Binding(get: { book != nil }' in file
    code = code.split("struct Viewport {")[0] + Path("ci/ImportExit.swift").read_text()
    # The combined parent owns a deferred turn. Keep the real stop helper
    # and both button bodies, including the order of revocation and dismissal.
    assert 'Button("结束听书，返回阅读") { importLifetime.ended = true; dismiss(); returnToBook() }' in settings
    assert "returnToBook: { stopForExit(); close() }" in lamp
    assert code.count("/*PARENT*/") == 1
    code = code.replace("/*PARENT*/", """
        var transfer: (backward: Bool, resume: Bool)? = (false, true)
        func stopForExit() {
""" + stop_body + """
        }
        /*PARENT*/
        precondition(transfer?.resume == false && transfer?.backward == false)
""")
    methods = file[file.index("    private func startWhenVisible"):file.rindex("\n}")]
    assert methods.count("try ImportedBook.open(url)") == methods.count("        Task {\n") == 1
    methods = methods.replace("try ImportedBook.open(url)", "try await parser.open(url)")
    methods = methods.replace("        Task {\n", "        let parser = self.parser\n        task = Task {\n")
    lifetime = ""
    if "final class ImportLifetime" in file:
        lifetime = file[file.index("final class ImportLifetime"):file.index("struct ImportListening: View")]
        assert "@State private var importLifetime = ImportLifetime()" in settings
        assert "importLifetime: importLifetime" in settings
        assert "importLifetime: importLifetime" in settings.split("case .voice: LampSettings(")[1].splitlines()[0]
        assert "importLifetime: importLifetime" in settings.split("ImportListening(profile:")[1].splitlines()[0]
    for key, body in [
        ("LIFETIME", lifetime),
        ("OWNER", "let importLifetime = ImportLifetime()" if lifetime else ""),
        ("RETURN", settings.split('Button("结束听书，返回阅读") { ')[1].split(" }")[0]),
        ("PARENT", lamp.split("ReaderServiceDesk(start: .voice, voice: voice, returnToBook: { ")[1].split(" })")[0]),
        ("DONE", settings.split('Button("完成") { ')[1].split(" }")[0]),
        ("PICK", file.split(".fileImporter(")[1].split("]) {")[1].split("\n        }\n")[0].replace("$0", "result")),
        ("METHODS", methods),
    ]:
        assert code.count("/*"+key+"*/") == 1
        code = code.replace("/*"+key+"*/",body)
elif sys.argv[1:]:
    raise SystemExit("unknown probe")
image = "swift:6.2.3-noble@sha256:6dd90eb2359663a2cde8f03e9951f488b23134b3b8fce20e9dcb6cada75dd803"
with tempfile.TemporaryDirectory() as folder:
    for name in ("ReaderLayout.swift", "LampText.swift"):
        shutil.copyfile(Path("DuoReader", name), Path(folder, name))
    Path(folder,"Probe.swift").write_text(code)
    Path(folder,"Lamp.swift").write_text(lamp)
    for name in ("ImportListening.swift", "LampSettings.swift"):
        shutil.copyfile(Path("DuoReader", name), Path(folder, name))
    subprocess.run(["docker","run","--rm","--network=none","--cap-drop=ALL",
                    "--security-opt=no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
                    "--env","HOME=/tmp","-v",folder + ":/input:ro",image,"sh","-ec",
                    "swiftc --version && swiftc -frontend -parse /input/Lamp.swift /input/ImportListening.swift /input/LampSettings.swift && "
                    "swiftc -parse-as-library /input/Probe.swift /input/ReaderLayout.swift /input/LampText.swift "
                    "-o /tmp/test && echo C06 compiled && timeout 30 /tmp/test"], check=True)
