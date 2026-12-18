"""Check bundled narration without a model or network. Run from the repository root."""
import array
import sys
import json
import plistlib
import re
import subprocess
from pathlib import Path

ROOT = Path("DuoReader")
VOICES = ("zf_001", "zf_021", "zm_009", "zm_029")
SAMPLE = "天快亮了，潮水刚刚退去。你听，远处是不是有船靠岸了？我没回答，只把窗子又推开了一点。"


def expected_lines():
    source = (ROOT / "LibraryTexts.swift").read_text(encoding="utf-8")
    pages = [json.loads(line.strip().rstrip(",")) for line in source.splitlines()
             if line.strip().startswith('"') and "\\n\\n" in line]
    if len(pages) != 48:
        raise ValueError("Review the bundled edition list and page parser")
    bodies = ["\n".join(page.split("\n\n")[1:]) for page in pages]
    return {s.strip() for text in [SAMPLE, *bodies]
            for s in re.split(r"(?<=[。！？!?；])|\n", text) if s.strip()}


def check(voice, expected):
    clips = plistlib.loads((ROOT / f"Studio-{voice}.plist").read_bytes())
    if set(clips) != expected:
        raise ValueError((voice, "missing", expected - clips.keys(), "extra", clips.keys() - expected))
    if len(set(clips.values())) != len(expected):
        raise ValueError(f"{voice}: repeated audio for different lines")
    for line, data in clips.items():
        result = subprocess.run(
            ["ffmpeg", "-v", "error", "-xerror", "-threads", "1", "-i", "pipe:0",
             "-ac", "1", "-ar", "24000", "-f", "s16le", "pipe:1"],
            input=data, capture_output=True)
        pcm = result.stdout
        if result.returncode or result.stderr or not 12000 < len(pcm) < 1680000:
            raise ValueError((voice, line, len(pcm), result.stderr))
        # Reject near-silence. This cannot establish pronunciation or naturalness.
        samples = array.array("h", pcm)
        if sys.byteorder != "little":
            samples.byteswap()
        if max(map(abs, samples)) < 512:
            raise ValueError((voice, line, "near silence"))
    print(voice, len(clips), "decoded", flush=True)


if __name__ == "__main__":
    expected = expected_lines()
    for voice in VOICES:
        check(voice, expected)
