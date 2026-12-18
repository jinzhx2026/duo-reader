"""Offline audition. No app data, downloaded weights or personal voices in artifacts."""
import base64
import hashlib
import os
import re
import subprocess
import json
import time
import wave
from pathlib import Path

import numpy as np
import sherpa_onnx as so

TEXT = "天快亮了，潮水刚刚退去。你听，远处是不是有船靠岸了？我没回答，只把窗子又推开了一点。"
ROOT = Path("kokoro-multi-lang-v1_1")
voices = {3: "zf_001", 14: "zf_021", 58: "zm_009", 68: "zm_029"}
config = so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(
    kokoro=so.OfflineTtsKokoroModelConfig(
        model=str(ROOT / "model.onnx"), voices=str(ROOT / "voices.bin"),
        tokens=str(ROOT / "tokens.txt"), data_dir=str(ROOT / "espeak-ng-data"),
        lexicon=",".join(str(ROOT / x) for x in ("lexicon-us-en.txt", "lexicon-zh.txt"))),
    num_threads=2))
if not config.validate():
    raise ValueError("Invalid model configuration")
tts = so.OfflineTts(config)
out = Path("audition")
out.mkdir(exist_ok=True)
def render_library(sid):
    import imageio_ffmpeg
    src = Path("DuoReader/LibraryTexts.swift").read_text()
    pages = [json.loads(line.strip().rstrip(",")) for line in src.splitlines()
             if line.strip().startswith('"') and "\\n\\n" in line]
    if len(pages) != 48:
        raise ValueError("Review the bundled edition list")
    # A clip is reusable only for the exact text. Never ingest a user's library.
    clips = {}
    for page in [TEXT] + ["\n".join(page.split("\n\n")[1:]) for page in pages]:
        for sentence in re.split(r"(?<=[。！？!?；])|\n", page):
            sentence = sentence.strip()
            if not sentence or sentence in clips:
                continue
            audio = tts.generate(text=sentence, sid=sid, speed=1.0)
            data = np.asarray(audio.samples, dtype=np.float64)
            if not .25 < len(data)/audio.sample_rate < 35 or not np.isfinite(data).all() or np.std(data) < .001:
                raise ValueError((sid, sentence))
            gain = min(.91 / np.max(np.abs(data)), .11 / np.std(data))
            raw = np.rint(data * gain * 32767).astype("<i2").tobytes()
            path = Path("clip.m4a")
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y",
                            "-f", "s16le", "-ar", str(audio.sample_rate), "-ac", "1", "-i", "pipe:0",
                            "-c:a", "aac", "-b:a", "56k", str(path)], input=raw, check=True)
            clips[sentence] = base64.b64encode(path.read_bytes()).decode()
    target = out / ("Studio-" + voices[sid] + ".json")
    target.write_text(json.dumps(clips, ensure_ascii=False, separators=(",", ":")))
    print(target, len(clips), target.stat().st_size, hashlib.sha256(target.read_bytes()).hexdigest())


if os.getenv("STUDIO_SID"):
    render_library(int(os.environ["STUDIO_SID"]))
    raise SystemExit(0)

report = {}
for sid, name in voices.items():
    start = time.monotonic()
    audio = tts.generate(text=TEXT, sid=sid, speed=1.0)
    elapsed = time.monotonic() - start
    data = np.asarray(audio.samples, dtype=np.float64)
    seconds = len(data) / audio.sample_rate
    if not 4 < seconds < 30 or not np.isfinite(data).all() or np.std(data) < .001:
        raise ValueError(name)
    peak = float(np.max(np.abs(data)))
    gain = min(.93 / peak, .115 / np.std(data))
    pcm = np.rint(data * gain * 32767).astype("<i2")
    with wave.open(str(out / (name + ".wav")), "wb") as f:
        f.setparams((1, 2, audio.sample_rate, 0, "NONE", "not compressed"))
        f.writeframes(pcm.tobytes())
    report[name] = dict(sid=sid, seconds=seconds, cpu_wall=elapsed, peak=peak, gain=float(gain))
print(report)
(out / "results.json").write_text(json.dumps(dict(text=TEXT, voices=report), ensure_ascii=False, indent=2))
