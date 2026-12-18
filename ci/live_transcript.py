"""Transcribe only synthetic live-check output without sending text to the recognizer."""
from pathlib import Path
import json
from faster_whisper import WhisperModel

def main():
    model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
    results = {}
    for path in sorted(Path("audition").glob("*.wav")):
        lang = path.stem.split("-")[0]
        if lang in ("base","latent","text"):
            index = int(path.stem.split("-")[1])
            lang = {12:"ja",13:"es"}.get(index,"en")
        runs, _ = model.transcribe(str(path), language=lang, beam_size=4, condition_on_previous_text=False)
        results[path.stem] = "".join(r.text for r in runs).strip()
        print("TRANSCRIPT", path.stem, results[path.stem], flush=True)
    if not results:
        raise ValueError("No synthesized audio")
    Path("audition/transcript.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
