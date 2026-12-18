"""Paragraph audition on CPU. No user data, reference audio or voice cloning."""
import json
import os
from pathlib import Path
import time

import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

MODEL = "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice"
TEXT = "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。"
DIRECTION = ("像在安静的房间里，给身边一个熟人讲一件往事。用自然的普通话，声音放松，"
             "开头轻一点，顺着意思往下说。说到迟到了三年时才流露一点意外，最后轻轻收住。"
             "不要用新闻播音腔，不要逐字用力。")
SPEAKERS = ["Serena", "Serena", "Uncle_Fu"]
PROMPTS = ["", DIRECTION, DIRECTION]


def main():
    out = Path("audition")
    out.mkdir(exist_ok=True)
    torch.set_num_threads(min(4, len(os.sched_getaffinity(0))))
    torch.manual_seed(225)
    root = snapshot_download(MODEL, max_workers=3, ignore_patterns=["*.bin", "*.pt", "*.onnx"])
    print("Model", root, flush=True)
    model = Qwen3TTSModel.from_pretrained(root, device_map="cpu", dtype=torch.float32,
                                          attn_implementation="sdpa")
    start = time.monotonic()
    with torch.inference_mode():
        wavs, rate = model.generate_custom_voice(
            text=[TEXT] * len(SPEAKERS), language=["Chinese"] * len(SPEAKERS),
            speaker=SPEAKERS, instruct=PROMPTS, non_streaming_mode=True, max_new_tokens=310)
    report = []
    for n, (voice, prompt, wav) in enumerate(zip(SPEAKERS, PROMPTS, wavs, strict=True)):
        data = np.asarray(wav).reshape(-1)
        duration = len(data) / rate
        if not 5 < duration < 24 or not np.isfinite(data).all() or data.std() < .001:
            raise ValueError((voice, duration))
        name = f"take-{n}-{voice}.wav"
        sf.write(out / name, data, rate, subtype="FLOAT")
        report.append(dict(file=name, seconds=duration, instruction=prompt))
    info = dict(model=MODEL, revision=Path(root).name, text=TEXT, clips=report,
                inference_seconds=time.monotonic() - start)
    (out / "paragraph.json").write_text(json.dumps(info, ensure_ascii=False, indent=2))
    print(info)


if __name__ == "__main__":
    main()
