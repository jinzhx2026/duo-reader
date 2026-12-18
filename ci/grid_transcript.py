"""Blind transcription of generated probes. Never show target text to either model."""
import json
from pathlib import Path
from faster_whisper import WhisperModel

languages = {10:"ja",11:"es",12:"fr",13:"de",14:"ko",15:"pt",16:"it"}


def review(model_name, numbers_only):
    recognizer = WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=4)
    results = {}
    for path in sorted(Path("audition").glob("*.wav")):
        index = int(path.stem.split("-")[1])
        if numbers_only and index < 17:
            continue
        segments, _ = recognizer.transcribe(str(path), language=languages.get(index,"en"),
                                            beam_size=4, condition_on_previous_text=False)
        results[path.stem] = "".join(s.text for s in segments).strip()
        print(model_name, path.stem, results[path.stem], flush=True)
    if len(results)!=(36 if numbers_only else 138):
        raise ValueError("Unexpected number of trials")
    Path("review-"+model_name+".json").write_text(json.dumps(results, ensure_ascii=False, indent=2))


if __name__=="__main__":
    review("small",False)
    review("medium.en",True)
