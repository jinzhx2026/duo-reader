"""Compile the actual speaker and request against test-only, controlled Linux dependencies."""
from pathlib import Path
import os
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
lamp = (root / "DuoReader/ReadingLamp.swift").read_text()
settings = (root / "DuoReader/LampSettings.swift").read_text()
speaker = lamp[lamp.index("private final class LampRequest:"):lamp.index("@MainActor\nfinal class LampVoice:")]
choice = settings[settings.index("struct LampChoice:"):settings.index("struct LampSettings:")]
for anchor in ('AVSpeechSynthesisVoice(language: "zh-CN")', 'AVSpeechSynthesisVoice(language: tag)',
               'AVSpeechSynthesisVoice.speechVoices()', 'guard request.willSubmit()'):
    if speaker.count(anchor) != 1:
        raise ValueError("review updated speaker path: " + anchor)
# Label only the discovery call, so a playback miss can never join it.
speaker = speaker.replace('AVSpeechSynthesisVoice(language: "zh-CN")',
                          'AVSpeechSynthesisVoice(discovery: "zh-CN")')
template = (root / "ci/A04Lookup.swift").read_text()
image = "swift:6.2.3-noble@sha256:6dd90eb2359663a2cde8f03e9951f488b23134b3b8fce20e9dcb6cada75dd803"
with tempfile.TemporaryDirectory() as folder:
    (Path(folder) / "Lookup.swift").write_text(template.replace("// PRODUCTION", choice + speaker))
    subprocess.run(["docker", "run", "--rm", "--network=none", "--cap-drop=ALL",
                    "--security-opt=no-new-privileges", "--user", f"{os.getuid()}:{os.getgid()}",
                    "--env", "HOME=/tmp", "-v", folder + ":/input:ro", image, "sh", "-ec",
                    "swiftc --version && swiftc -parse-as-library /input/Lookup.swift -o /tmp/check && "
                    "echo 'A04 compiled' && timeout 40 /tmp/check"], check=True)
