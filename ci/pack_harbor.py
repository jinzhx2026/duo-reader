"""Pack the fixed Harbor edition. Requires ffmpeg; no model or user input.
Unzip the four [harbor-book] artifacts into one directory, then run:
python ci/pack_harbor.py directory DuoReader/HarborNarration.plist
Do not reuse marks for a new take. They are tied to the SHA-256 of each WAV.
"""
from pathlib import Path
import hashlib
import json
import math
import plistlib
import re
import subprocess
import sys
import tempfile

# Review marks in seconds at the natural gaps between complete sentences.
MARKS = {
    1: ("9600a506c692266ba9537bd1b517cc8967e94dbc90c21a3d849d840665420369", [5.5,12.68,16.02]),
    2: ("40d8d8c12d19155fe5cd27ba6eed07697a026f9105efe51bd443ad6667cdea5b", [7.55,10.32]),
    3: ("d23dc8d0d82af2cb22a243da7bdbdfc3099272f6d4ad4880d78835a5687d09dc", [3.33,10.83,13.5]),
    4: ("871c3eb1480c63b2b5efa67523147523f13be04726fe7bc940640892aebb56b9", [2.45,6.38]),
    5: ("9819b1b52e85dde93a888199e1208f31321d3cb7987807950a343f2c6173816f", [2.79,9.06]),
    6: ("4cf70e29c49b77bd7df25fa172641715d32b4e2026cf6f737340345261217716", [4.46,8.66,12.35]),
    7: ("dc2b3ae4b56dc65ec321f9a94d814f7021891d7e375ff7dbd4959ba835a3bb1b", [2.62,8.94,13.41]),
    8: ("e33775027886249aa43b8f64a19290439d8590f7f75cb6c464a1cf5f3594b3c9", [1.84,9.65]),
    9: ("9b5dfbc7bd380701e1731b29c99dda75e00e8b40dee6ac624a1df7d3d5324e6b", [7.14,9.45]),
    10: ("49250c3afd28e5929a24b125f530b7afe71a8e66b65faf0dd9d325d90db3c66d", [2.45,7.37,9.12]),
    11: ("a2e00d263e5152419ec7b79e68bf520f2ea76250d71984c67adf392bbd45eada", [1.08,4.26,7.66]),
    12: ("65e6b737ff9b22577cc3493afc0f23f3566b1b22ee60dd5b3a15b347e43eda41", [3.31,9.82,14.49]),
}


def pack(folder, target):
    src = Path("DuoReader/LibraryTexts.swift").read_text(encoding="utf-8")
    src = src.split("static let harbor")[1].split("static let river")[0]
    pages = [json.loads(s.strip().rstrip(",")) for s in src.splitlines() if s.strip().startswith('"')]
    if len(pages) != len(MARKS) or len(pages) != 12:
        raise ValueError("Check the edition and audio inventory")
    result = []
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "page.m4a"
        for n, page in enumerate(pages, 1):
            lines = [s.strip() for s in re.split(r"(?<=[。！？!?；])|\n", "\n".join(page.split("\n\n")[1:])) if s.strip()]
            wav = folder / f"page{n}.wav"
            digest, cues = MARKS[n]
            if hashlib.sha256(wav.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Page {n}: changed audio, check boundaries")
            if json.loads(wav.with_suffix(".json").read_text())["text"] != "".join(lines):
                raise ValueError(f"Page {n}: changed text")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-map_metadata", "-1",
                            "-ar", "24000", "-ac", "1", "-c:a", "aac", "-b:a", "80k",
                            "-movflags", "+faststart", str(out)], check=True)
            pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-xerror", "-i", str(out),
                                            "-f", "s16le", "-"])
            duration = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                            "stream=duration", "-of", "csv=p=0", str(out)]).strip())
            starts = [0.0] + cues
            if len(starts) != len(lines) or not math.isfinite(duration):
                raise ValueError(f"Page {n}: mismatched cue count")
            for a, b in zip(starts, starts[1:] + [duration]):
                samples = memoryview(pcm)[round(a*24000)*2:round(b*24000)*2].cast("h")
                if b - a < .35 or max(map(abs, samples)) < 512:
                    raise ValueError(f"Page {n}: empty or invalid interval")
            result.append(dict(lines=lines, starts=[t/duration for t in starts], audio=out.read_bytes()))
            print(n, len(lines), round(duration, 2))
    target.write_bytes(plistlib.dumps(result, fmt=plistlib.FMT_BINARY))


if __name__ == "__main__":
    pack(*map(Path, sys.argv[1:]))
