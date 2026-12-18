"""Blind transcription of generated probes. Never show target text to either model."""
import hashlib
import json
from pathlib import Path
from voice_grid import LANGS, MODES, SEEDS


def inputs(folder, numbers_only):
    paths = sorted(folder.glob("*.wav"))
    for size in (49, 23):
        expected = {f"{mode}_{seed}-{i}" for mode in MODES for seed in SEEDS for i in range(size)}
        if {p.stem for p in paths} == expected:
            break
    else:
        raise ValueError("Incomplete or mixed voice grid")
    for path in paths:
        index = int(path.stem.split("-")[1])
        if not numbers_only or 17 <= index < 23 or index >= 43:
            yield path, LANGS.get(index, "en")


def transcribe_grid(folder, model_name, recognizer, numbers_only):
    # Scope the cache to one model and run. Only reuse byte-identical WAVs
    # under the same language hint, never text, seed or a similar recording.
    cache = {}
    results = {}
    for path, language in inputs(folder, numbers_only):
        key = (language, hashlib.sha256(path.read_bytes()).digest())
        if key not in cache:
            segments, _ = recognizer.transcribe(str(path), language=language,
                                                beam_size=4, condition_on_previous_text=False)
            cache[key] = (path.stem, "".join(s.text for s in segments).strip())
        source, text = cache[key]
        results[path.stem] = text
        print(model_name, path.stem, "source", source, text, flush=True)
    print(model_name, "unique recordings", len(cache), "entries", len(results), flush=True)
    return results


def review(model_name, numbers_only):
    from faster_whisper import WhisperModel
    recognizer = WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=4)
    results = transcribe_grid(Path("audition"), model_name, recognizer, numbers_only)
    Path("review-"+model_name+".json").write_text(json.dumps(results, ensure_ascii=False, indent=2))


if __name__=="__main__":
    review("small",False)
    review("medium.en",True)
