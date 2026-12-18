"""Local multilingual audiobook renderer. Python 3.11+, FFmpeg. See NARRATION_LAB.md."""
import argparse
from dataclasses import asdict, dataclass
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

LANGUAGES = "zh en ja es ar fr ko hi de pt ru".split()
REVISION = "0c0e3051f131929182e2c023b9537f8b1c68adfe"
DIRECTION = ("像在安静的房间里，给身边一个熟人讲一件往事。用自然的普通话，声音放松，"
             "顺着意思往下说，句与句之间自然衔接，结尾轻轻收住。不要用新闻播音腔，不要逐字用力。")
RATE = 24000


@dataclass(frozen=True)
class Passage:
    tag: str
    text: str
    spoken: str
    offset: int  # UTF-16 units relative to this paragraph
    paragraph: int

    @property
    def lang(self):
        return self.tag.split("-")[0]

    @property
    def key(self):
        voice = [REVISION, "Serena", DIRECTION] if self.lang == "zh" else ["supertonic-1.3.1", "F1", 10]
        record = json.dumps([1, voice, self.tag, self.spoken], ensure_ascii=False)
        return hashlib.sha256(record.encode()).hexdigest()


def chunks(text, limit):
    # Only cut at natural boundaries. Never split an unbroken word or guess a reading.
    while len(text) > limit:
        for pattern in (r'[。！？؟।!?]+[”」』’"]*|(?<!\d)\.[”"]*(?=\s)',
                        r'[,，、;；:：،](?!\d)', r'\s+'):
            ends = [m.end() for m in re.finditer(pattern, text[:limit+1])
                    if m.end() <= limit and text[:m.end()].strip()]
            if ends and ends[-1] >= limit // 3:
                break
        else:
            raise ValueError("Add punctuation or split a long passage")
        yield text[:ends[-1]]
        text = text[ends[-1]:]
    if text:
        yield text


def plan(rows, default=None):
    if not isinstance(rows, list):
        raise ValueError("Expected an array of paragraphs")
    result = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) - {"text", "lang", "spoken"}:
            raise ValueError(f"Paragraph {i}: invalid fields")
        tag = row.get("lang", default)
        if not isinstance(tag, str) or not re.fullmatch(r"[a-zA-Z]{2}(?:-[a-zA-Z0-9]{2,8})*", tag):
            raise ValueError(f"Paragraph {i}: supply a language tag")
        tag = tag.lower()
        lang = tag.split("-")[0]
        if lang not in LANGUAGES or tag.startswith("zh-yue"):
            raise ValueError(f"Paragraph {i}: unsupported language {tag}")
        text = row.get("text")
        spoken = row.get("spoken", text)
        if not all(isinstance(s, str) and s.strip() for s in (text, spoken)):
            raise ValueError(f"Paragraph {i}: empty original or reading")
        limit = 100 if lang in ("zh", "ja") else 220
        if "spoken" in row and len(spoken) > limit:
            raise ValueError(f"Paragraph {i}: split the custom reading into shorter paragraphs")
        offset = 0
        parts = [text] if "spoken" in row else chunks(text, limit)
        for part in parts:
            if part.strip():
                result.append(Passage(tag, part, row.get("spoken", part).strip(), offset, i))
            offset += len(part.encode("utf-16-le")) // 2
    if not result:
        raise ValueError("No readable paragraphs")
    return result


@lru_cache(maxsize=1)
def model(chinese):
    if chinese:
        import torch
        from huggingface_hub import snapshot_download
        from qwen_tts import Qwen3TTSModel
        root = snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", revision=REVISION,
                                 ignore_patterns=["*.bin", "*.pt", "*.onnx"])
        return Qwen3TTSModel.from_pretrained(root, device_map="cpu", dtype=torch.float32,
                                            attn_implementation="sdpa")
    from supertonic import TTS
    return TTS(auto_download=True)


def synthesize(p, path):
    tts = model(p.lang == "zh")
    if p.lang == "zh":
        import torch
        import soundfile
        torch.set_num_threads(min(4, os.cpu_count() or 1))
        torch.manual_seed(int(p.key[:8], 16))
        with torch.inference_mode():
            wavs, rate = tts.generate_custom_voice(text=[p.spoken], language=["Chinese"],
                speaker=["Serena"], instruct=[DIRECTION], non_streaming_mode=True, max_new_tokens=640)
        if len(wavs[0]) / rate >= 50:
            raise ValueError(f"Paragraph {p.paragraph}: possible truncation, split paragraph")
        soundfile.write(path, wavs[0], rate, subtype="FLOAT")
    else:
        wav, _ = tts.synthesize(p.spoken, voice_style=tts.get_voice_style(voice_name="F1"),
                                lang=p.lang, total_steps=10)
        tts.save_audio(wav, str(path))


def decode(path):
    import numpy as np
    data = subprocess.check_output(["ffmpeg", "-v", "error", "-xerror", "-i", str(path),
        "-map", "0:a:0", "-ar", str(RATE), "-ac", "1", "-f", "f32le", "-"])
    samples = np.frombuffer(data, dtype="<f4")
    if len(samples) < RATE // 10 or not np.isfinite(samples).all() or samples.std() < .001:
        raise ValueError("Empty, invalid or silent recording")
    return samples


def render(passages, dest, cache, generate=synthesize):
    import numpy as np
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as scratch, tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        # Batch misses by engine to avoid repeatedly loading models on code switches.
        for p in sorted(passages, key=lambda x: x.lang == "zh"):
            wav = cache / (p.key + ".wav")
            if wav.exists():
                continue
            pending = Path(scratch) / (p.key + ".wav")
            generate(p, pending)
            decode(pending)
            os.replace(pending, wav)
        output = Path(tmp) / "book.m4a"
        raw = Path(tmp) / "book.pcm"
        cues = []
        with raw.open("wb") as stream:
            for i, p in enumerate(passages):
                if i:
                    gap = .45 if p.paragraph != passages[i-1].paragraph else .12
                    stream.write(bytes(round(gap * RATE) * 2))
                pcm = decode(cache / (p.key + ".wav"))
                # One constant gain per passage, no compression within it.
                gain = min(.87 / float(np.abs(pcm).max()), .082 / float(pcm.std()), 4.)
                begin = stream.tell() // 2
                stream.write(np.rint(pcm * gain * 32767).astype("<i2").tobytes())
                cues.append(dict(**asdict(p), start=begin, end=stream.tell() // 2))
        meta = Path(tmp) / "book.txt"
        with meta.open("w", encoding="utf-8") as file:
            print(";FFMETADATA1", file=file)
            for i, c in enumerate(cues, 1):
                print(f"[CHAPTER]\nTIMEBASE=1/{RATE}\nSTART={c['start']}\nEND={c['end']}\n"
                      f"title={i} · {c['tag']}", file=file)
        subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-f", "s16le", "-ar", str(RATE),
            "-ac", "1", "-i", str(raw), "-i", str(meta), "-map", "0:a", "-map_chapters", "1",
            "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(output)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(output),
                        "-map", "0:a", "-f", "null", "-"], check=True)
        probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_chapters",
            "-show_entries", "format=duration:chapter=start_time", "-of", "json", str(output)]))
        if abs(float(probe["format"]["duration"]) - cues[-1]["end"] / RATE) > .1:
            raise ValueError("Encoded duration mismatch")
        if len(probe["chapters"]) != len(cues) or any(
                abs(float(ch["start_time"]) - cue["start"] / RATE) > .002
                for ch, cue in zip(probe["chapters"], cues)):
            raise ValueError("Encoded chapter markers differ from the reading order")
        index = Path(tmp) / "index.json"
        index.write_text(json.dumps(dict(rate=RATE, cues=cues), ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(index, dest.with_suffix(".cues.json"))
        os.replace(output, dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--lang")
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".m4a" or args.source.resolve() in (
            args.output.resolve(), args.output.with_suffix(".cues.json").resolve()):
        parser.error("Choose a distinct .m4a output")
    text = args.source.read_text(encoding="utf-8-sig")
    rows = json.loads(text) if args.source.suffix.lower() == ".json" else [
        {"text": line} for line in text.splitlines() if line.strip()]
    passages = plan(rows, args.lang)
    print(len(passages), "passages", sorted({p.tag for p in passages}))
    if not args.plan:
        render(passages, args.output, args.cache or args.output.parent / ".narration-cache")


if __name__ == "__main__":
    main()
