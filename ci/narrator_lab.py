"""Offline audition. No app data, downloaded weights or personal voices in artifacts."""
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
