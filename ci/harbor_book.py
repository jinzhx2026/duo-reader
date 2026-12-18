"""Render three full, fixed pages at a time and independently transcribe them."""
import gc
import json
import os
from pathlib import Path

from expressive_lab import MODEL, Qwen3TTSModel, snapshot_download, torch, sf, np


def main():
    start = int(os.environ["STUDIO_SID"])
    assert start in (1, 4, 7, 10)
    out = Path("audition")
    out.mkdir(exist_ok=True)
    src = Path("DuoReader/LibraryTexts.swift").read_text().split("static let harbor")[1].split("static let river")[0]
    pages = [json.loads(s.strip().rstrip(",")) for s in src.splitlines() if s.strip().startswith('"')]
    assert len(pages) == 12
    passages = ["".join(p.split("\n\n")[1:]) for p in pages[start-1:start+2]]
    torch.set_num_threads(min(4, len(os.sched_getaffinity(0))))
    torch.manual_seed(230 + start)
    root = snapshot_download(MODEL, revision="0c0e3051f131929182e2c023b9537f8b1c68adfe",
                             max_workers=3, ignore_patterns=["*.bin", "*.pt", "*.onnx"])
    model = Qwen3TTSModel.from_pretrained(root, device_map="cpu", dtype=torch.float32,
                                         attn_implementation="sdpa")
    prompt = ("像在安静的房间里，给身边一个熟人讲一件往事。用自然的普通话，声音放松，"
              "顺着意思往下说，句与句之间自然衔接，结尾轻轻收住。不要用新闻播音腔，不要逐字用力。")
    with torch.inference_mode():
        wavs, rate = model.generate_custom_voice(text=passages, language=["Chinese"] * 3,
            speaker=["Serena"] * 3, instruct=[prompt] * 3, non_streaming_mode=True, max_new_tokens=480)
    for i, wav in enumerate(wavs, start):
        x = np.asarray(wav).reshape(-1)
        assert np.isfinite(x).all() and np.std(x) > .001
        sf.write(out / f"page{i}.wav", x, rate, subtype="FLOAT")
        print(i, len(x)/rate)
    del model
    gc.collect()
    from faster_whisper import WhisperModel
    asr = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
    for i, passage in enumerate(passages, start):
        result, _ = asr.transcribe(str(out / f"page{i}.wav"), language="zh", word_timestamps=True,
                                   condition_on_previous_text=False, beam_size=4)
        words = [(w.word, w.start, w.end) for segment in result for w in segment.words]
        print(i, passage, "".join(w[0] for w in words))
        (out / f"page{i}.json").write_text(json.dumps(dict(text=passage, words=words), ensure_ascii=False))


if __name__ == "__main__":
    main()
