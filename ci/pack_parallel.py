"""Build a compact iOS resource from the two unmodified audition artifacts.
Usage: python ci/pack_parallel.py takes world DuoReader/ParallelReadings.plist
"""
import json
import plistlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# Time in the quiet interval before the second sentence, in seconds.
MARKS = [
    ("zh-A", "中文 · A 轻声", 4.68), ("zh-B", "中文 · B 叙述", 5.25),
    ("zh-C", "中文 · C 男声", 6.89), ("en", "英语", 2.44),
    ("ja", "日语", 2.33), ("es", "西班牙语", 2.60), ("ar", "阿拉伯语", 2.50),
    ("fr", "法语", 2.25), ("ko", "韩语", 2.30), ("hi", "印地语", 2.38),
    ("de", "德语", 2.32), ("pt", "葡萄牙语", 2.28), ("ru", "俄语", 2.49),
]


def build(takes, world, target):
    cn = json.loads((takes / "paragraph.json").read_text())
    other = json.loads((world / "texts.json").read_text())
    records = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "track.m4a"
        for i, (key, title, cue) in enumerate(MARKS):
            source = takes / cn["clips"][i]["file"] if i < 3 else world / (key + ".wav")
            paragraph = cn["text"] if i < 3 else other[key]
            lines = [s.strip() for s in re.split(r"(?<=[。।.])", paragraph) if s.strip()]
            if len(lines) != 2:
                raise ValueError(key)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source),
                            "-ac", "1", "-ar", "24000", "-c:a", "aac", "-b:a", "80k",
                            "-map_metadata", "-1", str(path)], check=True)
            pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-xerror", "-i", str(path),
                                           "-f", "s16le", "-"])
            if len(pcm) < (cue + 1) * 48000:
                raise ValueError(key)
            records.append(dict(id=key, title=title, cue=cue, lines=lines, audio=path.read_bytes()))
    target.write_bytes(plistlib.dumps(records, fmt=plistlib.FMT_BINARY))


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
