"""Execute the atlas excerpt row composition with value sinks instead of SwiftUI."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

def source(name):
    return Path("DuoReader", name + ".swift").read_text()

atlas = source("StarAtlas")
rows = atlas.split("    private var excerpts: some View {", 1)[1].split("\n    }\n}", 1)[0]
assert 'ForEach(graph.takeaways)' in rows and 'Text(item.quote)' in rows
assert 'actions(item.source, item.quote)' in rows and 'sourceTitle(item.source)' in rows
assert 'case .excerpts: excerpts' in atlas and 'citationStore: collection' in source("LibraryView")
assert 'AtlasTopicCheck(store: citationStore' in atlas and 'else if accepted {\n                content()' in source("AtlasTopicCheck")
assert 'Button(busy ? "取消归纳" : "用 Apple 智能归纳")' in source("AtlasCard")
for forbidden in ["AtlasCard(", "LanguageModelSession", "URLSession", ".save(", ".visit("]:
    assert forbidden not in rows + source("KnowledgeMap")
# Strip only paint and geometry. Keep the order, bounds, labels, actions and any row gates.
for style in [".font(.caption).foregroundStyle(palette.silver)",
              ".font(.system(.body, design: .serif)).lineSpacing(5)",
              ".padding(16).background(palette.ice.opacity(0.07), in: RoundedRectangle(cornerRadius: 18))",
              ".padding(18)"]:
    assert rows.count(style) == 1
    rows = rows.replace(style, "")
topic = source("AtlasTopicCheck")
request = topic[topic.index("    private struct Request:"):topic.index("    @State private var checked")]
assert ".task(id: request)" in topic and "checked != request" in topic
identity = topic[topic.index("let request = Request("):topic.index("\n        Group {")].replace("phase == .active", "true")
matches = topic[topic.index("    @MainActor private func matches"):]
loader = source("AtlasBookDirectory").split("enum AtlasSourceCheck {", 1)[1].split("struct AtlasBookDirectory:", 1)[0]
review = source("CitationReview").split("    // Reopen both sides", 1)[0] + "\n}\n"
window = source("ReadingWindow").split("struct PageLanding {", 1)[0]
code = Path("ci/E06Excerpts.swift").read_text()
for token, value in [("ROWS", rows), ("REQUEST", request), ("IDENTITY", identity), ("MATCHES", matches),
                     ("LOADER", "enum AtlasSourceCheck {" + loader), ("REVIEW", review), ("WINDOW", window)]:
    assert code.count("/*" + token + "*/") == 1
    code = code.replace("/*" + token + "*/", value)
reader = source("PersonalShelf").split("struct VolumeText: View {", 1)[1]
keep = reader.split("    private func keep(_ i: Int) {", 1)[1].split("\n    }", 1)[0]
restore = reader.split("                guard !paragraphs.isEmpty else { failed = true; return }", 1)[1].split("#if targetEnvironment", 1)[0]
dwell = reader.split("        .task(id: position) {", 1)[1].split("\n        }", 1)[0]
assert dwell.count("guard !Task.isCancelled, !closing, position == i else { return }") == 2
assert ".milliseconds(1400)" in dwell and "Self.subjects(excerpt)" in dwell
dwell = dwell.replace("try? await Task.sleep(for:", "await wait(for:").replace(
    "await Task.detached(priority: .utility) { Self.subjects(excerpt) }.value", "await termsForProbe(excerpt)")
assert "Task.sleep" not in dwell and "Self.subjects" not in dwell
capture = source("PersonalShelf").split("    func capture(_ index: Int,", 1)[1].split("\n    func belongs(to key:", 1)[0]
extra = Path("ci/DwellSources.swift").read_text()
for token, value in [("KEEP", keep), ("DWELL", dwell), ("RESTORE", restore), ("CAPTURE", capture)]:
    assert extra.count("/*" + token + "*/") == 1
    extra = extra.replace("/*" + token + "*/", value)
code += "\n" + extra
# The joint lane uses the real E06 loader, not the E07 row double.
import sys
import runpy
if sys.argv[1:] == ["--joint"]:
    model = runpy.run_path("ci/e07_consent.py", run_name="atlas_joint")["code"]
    assert "await AtlasSourceCheck.load" in model
    cross = Path("ci/AtlasJoint.swift").read_text()
    fields, checks = cross.split("// PROBE\n")
    model = model[:model.index("    let a = ")] + fields + model[model.index("    var enabled = true"):]
    for old, new in [
        ('let id = String(repeating: "a"', 'var id = String(repeating: "a"'),
        ('let title = "自编航记"', 'var title = "自编航记"'),
        ('return Self(paragraphs: lines)', '''var pages = lines
        if source.digest.hasPrefix("d") { pages[2] = "港口边的灯塔照亮北岸渔船。" }
        return Self(paragraphs: pages)'''),
        ('print("E06 PASS current sources only")', 'print("E06 PASS current sources only")\n        await joint()')
    ]:
        assert code.count(old) == 1
        code = code.replace(old, new)
    code += "\n" + model + "\n" + checks
elif sys.argv[1:]:
    raise SystemExit("unknown lane")
image = "swift:6.2.3-noble@sha256:6dd90eb2359663a2cde8f03e9951f488b23134b3b8fce20e9dcb6cada75dd803"
with tempfile.TemporaryDirectory() as folder:
    for name in ("KnowledgeMap", "LibraryTexts", "ReadingRecord"):
        shutil.copyfile(Path("DuoReader", name + ".swift"), Path(folder, name + ".swift"))
    Path(folder, "Probe.swift").write_text(code)
    Path(folder, "Atlas.input.swift").write_text(atlas)
    subprocess.run(["docker","run","--rm","--network=none","--cap-drop=ALL",
                    "--security-opt=no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
                    "--env","HOME=/tmp","-v",folder + ":/input:ro",image,"sh","-ec",
                    "swiftc --version && swiftc -frontend -parse /input/Atlas.input.swift && "
                    "swiftc -parse-as-library /input/Probe.swift /input/KnowledgeMap.swift /input/ReadingRecord.swift "
                    "/input/LibraryTexts.swift -o /tmp/test && echo E06 compiled && timeout 30 /tmp/test"], check=True)
