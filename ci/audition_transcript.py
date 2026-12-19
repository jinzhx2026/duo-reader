"""Independent transcription of fixed lab recordings, never personal books."""
from hashlib import sha256
import json
from pathlib import Path
import unicodedata

from faster_whisper import WhisperModel


def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold()
                   if unicodedata.category(c)[0] in "LMN")


def main():
    model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
    data = []
    visited = set()
    for folder in [Path("mandarin"), Path("world")]:
        if not folder.is_dir():
            continue
        cn = (folder / "paragraph.json").is_file()
        info = json.loads((folder / ("paragraph.json" if cn else "texts.json")).read_text())
        for path in sorted(folder.glob("*.wav")):
            lang = "zh" if cn else path.stem.split("-")[0]
            expected = info["text"] if cn else info[path.stem]
            # A one-edition comparison can point both workflow inputs to the
            # same audition. Keep genuinely different takes, even if named alike.
            key = (path.name, expected, sha256(path.read_bytes()).digest())
            if key in visited:
                continue
            visited.add(key)
            segments, _ = model.transcribe(str(path), language=lang, beam_size=4,
                                           condition_on_previous_text=False, word_timestamps=True)
            words = [dict(text=w.word, start=w.start, end=w.end) for s in segments for w in s.words]
            result = "".join(w["text"] for w in words).strip()
            match = normalize(result) == normalize(expected)
            print(path.name, result, match, flush=True)
            data.append(dict(file=path.name, lang=lang, source=expected, transcript=result,
                             normalized_match=match, timing=words))
    if not data:
        raise ValueError("Missing recordings")
    out = Path("audition")
    out.mkdir(exist_ok=True)
    (out / "transcripts.json").write_text(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
