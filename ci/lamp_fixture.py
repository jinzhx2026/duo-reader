"""Simulator-only test fixture made from the existing bundled sample clips."""
from pathlib import Path
import json
import plistlib
import re
import subprocess
import tempfile

import imageio_ffmpeg


def main():
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    root = Path("DuoReader")
    src = (root / "LibraryTexts.swift").read_text().split("static let harbor")[1].split("static let river")[0]
    pages = [json.loads(s.strip().rstrip(",")) for s in src.splitlines() if s.strip().startswith('"')]
    clips = plistlib.loads((root / "Studio-zf_001.plist").read_bytes())
    records = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for page in pages:
            lines = [s.strip() for s in re.split(r"(?<=[。！？!?；])|\n", "\n".join(page.split("\n\n")[1:])) if s.strip()]
            pcm = bytearray()
            starts = []
            for line in lines:
                starts.append(len(pcm))
                clip = folder / "clip.m4a"
                clip.write_bytes(clips[line])
                pcm.extend(subprocess.check_output([ffmpeg, "-v", "error", "-i", str(clip),
                                                   "-ac", "1", "-ar", "24000", "-f", "s16le", "-"]))
            output = folder / "page.m4a"
            subprocess.run([ffmpeg, "-v", "error", "-y", "-ac", "1", "-ar", "24000",
                            "-f", "s16le", "-i", "-", "-c:a", "aac", str(output)], input=pcm, check=True)
            records.append(dict(lines=lines, starts=[k/len(pcm) for k in starts], audio=output.read_bytes()))
    assert len(records) == 12
    (root / "LampFixture.plist").write_bytes(plistlib.dumps(records, fmt=plistlib.FMT_BINARY))


if __name__ == "__main__":
    main()
