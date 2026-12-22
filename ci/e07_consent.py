"""Compile the production comparison logic with a suspended local session double."""
from pathlib import Path
import os
import sys
import subprocess
import tempfile

card = Path("DuoReader/AtlasCard.swift").read_text()
atlas = Path("DuoReader/StarAtlas.swift").read_text()
desk = Path("DuoReader/LampSettings.swift").read_text()
assert 'deskSwitch("允许设备端归纳", $localInsights, "desk-insights")' in desk
assert '@AppStorage("desk.localInsights")' in desk and '@AppStorage("desk.localInsights")' in card
assert "AtlasCard(topic: topic.name, left: topic.sources[first], right: topic.sources[second]" in atlas
assert ".id([topic.name, topic.sources[first].id, topic.sources[second].id" in atlas
assert 'excerpt("甲", left, a)' in card and 'excerpt("乙", right, b)' in card
assert 'if !result.isEmpty { Text(result)' in card
assert not any(key in card for key in ["URLSession", "URLRequest", "https://"])

def span(start, end):
    assert card.count(start) == 1, start
    return card.split(start)[1].split(end, 1)[0]

# Keep the SDK-present branch. The mock controls availability and completion.
def portable(s):
    return s.replace("#if canImport(FoundationModels)", "").replace("#endif", "")

hook = ".onChange(of: enabled) {\n"
change = span(hook, "\n        }") if hook in card else ""
if ".onChange(of: enabled)" in card:
    assert change
code = Path("ci/E07Consent.swift").read_text()
joint = __name__ == "atlas_joint"
pair = sys.argv[1:] == ["--pair"] and not joint
if pair:
    code = code.split("@main @MainActor struct Probe")[0]
    support = Path("ci/E07Pair.swift").read_text()
    fields = support.split("// CARD\n")[1].split("// END\n")[0]
    code = code.replace("    var enabled = true", fields + "    var enabled = true")
    code += support.split("// CARD\n")[0] + support.split("// END\n")[1]
elif joint:
    code = code.split("@main @MainActor struct Probe")[0]
elif sys.argv[1:]:
    raise SystemExit("unknown option")
gate = ""
if "func validPair()" in card:
    gate = "    func validPair()" + span("func validPair()", "\n    }\n") + "\n    }\n"
    assert "sources: sources, store: citationStore" in atlas
    if not pair and not joint:
        gate = "    func validPair() async -> Bool { true }\n"
code = code.replace("    /*STATE*/", gate + "    /*STATE*/")
for key, body in [
    ("STATE", span("private var enabled = true\n", "    @Environment").replace("@State private ", "")),
    ("BLOCK", portable(span("private var blocked: String? {", "\n    }"))),
    ("CLICK", span('Button(busy ? "取消归纳" : "用 Apple 智能归纳") {', "\n                        }.buttonStyle")),
    ("CHANGE", change),
    ("TASK", portable(span(".task(id: request) {", "\n        }\n    }"))),
]:
    marker = "/*" + key + "*/"
    assert code.count(marker) == 1
    code = code.replace(marker, body)

image = "swift:6.2.3-noble@sha256:6dd90eb2359663a2cde8f03e9951f488b23134b3b8fce20e9dcb6cada75dd803"
if not joint:
  with tempfile.TemporaryDirectory() as folder:
    Path(folder,"Probe.swift").write_text(code)
    Path(folder,"Card.swift").write_text(card)
    subprocess.run(["docker","run","--rm","--network=none","--cap-drop=ALL",
                    "--security-opt=no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
                    "--env","HOME=/tmp","-v",folder + ":/input:ro",image,"sh","-ec",
                    "swiftc --version && swiftc -frontend -parse /input/Card.swift && "
                    "swiftc -parse-as-library /input/Probe.swift -o /tmp/test && echo E07 compiled && timeout 30 /tmp/test"], check=True)
