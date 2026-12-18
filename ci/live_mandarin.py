"""On-demand Serena B baseline. Input is a newly generated synthetic book only."""
from pathlib import Path
from time import perf_counter
from tempfile import TemporaryDirectory
import json
import subprocess

from narrate import model, plan, synthesize, decode, RATE, REVISION
from stream_probe import assess

def measure():
    output = Path("audition")
    output.mkdir(exist_ok=True)
    start = perf_counter()
    model(True)
    loaded = perf_counter() - start
    # Create the unknown text AFTER loading the model. No cache or recording lookup.
    subprocess.run(["python", "ci/import_fixture.py"], check=True)
    opened = perf_counter()
    text = subprocess.check_output(["ci/chinese/.build/release/Extract", "DuoReader/ImportProof.epub"]).decode()
    phrases = [p+"。" for p in text.strip().split("。")[:2]]
    assert len(phrases) == 2 and text.startswith("".join(phrases))
    passages = plan([dict(text=p, lang="zh-CN") for p in phrases])
    assert len(passages) == 2
    report = dict(model=REVISION, voice="Serena", load=loaded, parsed=perf_counter()-opened, results=[])
    arrivals = []
    with TemporaryDirectory() as scratch:
        for i, p in enumerate(passages):
            pending = Path(scratch) / "new.wav"
            t = perf_counter()
            synthesize(p, pending)
            pcm = decode(pending)
            now = perf_counter()
            arrivals.append((now-opened, len(pcm)*2))
            result = dict(text=p.text, elapsed=now-opened, seconds=now-t, audio=len(pcm)/RATE)
            print(result, flush=True)
            report["results"].append(result)
            (output / f"zh-{i}.wav").write_bytes(pending.read_bytes())
    report["playback"] = assess(arrivals, .25)
    print(report, flush=True)
    (output / "zh.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    measure()
