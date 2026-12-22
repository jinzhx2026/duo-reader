"""Linux only. Generate like the simulator, parse UI sources and run instrumented speaker doubles."""
from pathlib import Path
import json
import os
import subprocess
import tempfile
from voice_stages import report

root = Path.cwd()
image = "swift:6.2.3-noble@sha256:6dd90eb2359663a2cde8f03e9951f488b23134b3b8fce20e9dcb6cada75dd803"
with tempfile.TemporaryDirectory() as folder:
    work = Path(folder)
    (work / "ci").symlink_to(root / "ci")
    (work / "DuoReader").mkdir()
    (work / "DuoReaderUITests").mkdir()
    for name in ("DuoReaderApp", "CollectionStore", "PersonalShelf", "ReadingLamp"):
        f = Path("DuoReader", name + ".swift")
        (work / f).write_bytes(f.read_bytes())
    compile((root / "ci/record_citation.py").read_text(), "record_citation.py", "exec")
    shell = (root / "ci/store_index.sh").read_text()
    subprocess.run(["bash", "-n", "ci/store_index.sh"], check=True)
    generate = shell.split("python3 -B - <<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
    subprocess.run(["python3", "-B", "-c", generate], cwd=work, check=True,
                   env={"PATH":os.environ["PATH"], "READ_CITATION":"true", "LISTEN_PATH":"true", "A04_TRACE":"1"})
    assert "ListenTrace" not in (work / "DuoReader/ImportedAudioFixture.swift").read_text()
    lamp = (work / "DuoReader/ReadingLamp.swift").read_text()
    part = lamp[lamp.index("private final class LampRequest:"):lamp.index("@MainActor\nfinal class LampVoice:")]
    settings = (root / "DuoReader/LampSettings.swift").read_text()
    choice = settings[settings.index("struct LampChoice:"):settings.index("struct LampSettings:")]
    part = part.replace('AVSpeechSynthesisVoice(language: "zh-CN")','AVSpeechSynthesisVoice(discovery: "zh-CN")')
    mock = (root / "ci/A04Lookup.swift").read_text().replace("// PRODUCTION", choice + part)
    marker = "        stalledWarmup(join: true)"
    assert mock.count(marker) == 1
    mock = mock.replace(marker, marker + """
        let tr = A04Trace.shared
        tr.log(.discovery, 900, 0, .begin, tr.serial())
        tr.log(.identifier, 901, 42, .begin, tr.serial())
        tr.log(.cancel, 901, 42)
        tr.log(.didStart, 902, 43)
        tr.log(.pcm, 902, 43)
        print("TRACE_JSON", String(decoding: try! tr.data(), as: UTF8.self))""")
    (work / "Mock.swift").write_text(mock)
    out = subprocess.run(["docker", "run", "--rm", "--network=none", "--cap-drop=ALL",
                          "--security-opt=no-new-privileges", "--user", f"{os.getuid()}:{os.getgid()}",
                          "--env", "HOME=/tmp", "-v", folder + ":/input:ro", image, "sh", "-ec",
                          "swiftc --version && swiftc -frontend -parse /input/DuoReader/*.swift /input/DuoReaderUITests/*.swift && "
                          "swiftc -parse-as-library /input/Mock.swift /input/DuoReader/A04Trace.swift -o /tmp/check && "
                          "timeout 40 /tmp/check"], stdout=subprocess.PIPE, text=True, check=True).stdout
    print(out.splitlines()[0])
    packets = [x[11:] for x in out.splitlines() if x.startswith("TRACE_JSON ")]
    assert len(packets) == 1
    events = json.loads(packets[0])
    text = report(events)
    assert text.count("NOT_RETURNED_AT_CHECKPOINT") == 2
    assert "s900 g0 discovery NOT_RETURNED" in text and "s901 g42 identifier NOT_RETURNED" in text
    assert "didStart mark" in text and "pcm mark" in text and "ACOUSTIC_FIRST_SOUND=UNMEASURED" in text
    assert all(x not in packets[0] for x in ["current", "chosen", "live/basic", "zh-CN", "old", "private"])
    assert {"created","mandarin","otherLanguage","rejected","manual","ranked","fallback","language","enumeration","identifier","submitted","unavailable"} <= {e["stage"] for e in events}
    assert all(e["quality"] in (0,1,2) for e in events if e["stage"] == "submitted")
    assert {e["quality"] for e in events if e["stage"]=="selected"} >= {0,2}
    for invalid in [{"body":"PRIVATE"}, {"title":"PRIVATE"}, {"device":"PRIVATE"}, {"note":"PRIVATE"},
                    {"stage":"PRIVATE"}, {"speaker":"PRIVATE"}, {"ns":-1}, {"quality":"PRIVATE"}]:
        try:
            report([{**events[0], **invalid}])
        except ValueError:
            continue
        raise AssertionError("unexpected metadata accepted")
    print("A04 TRACE PASS generated Swift parsed, speaker doubles ran, 8 unsafe rows rejected, 2 outstanding, acoustic first sound unmeasured")
