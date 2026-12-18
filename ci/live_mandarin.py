"""On-demand Serena B baseline. Input is a newly generated synthetic book only."""
from pathlib import Path
from time import perf_counter
from tempfile import TemporaryDirectory
import json
import subprocess

from narrate import model, plan, synthesize, decode, RATE, REVISION

def measure():
    output = Path("audition")
    output.mkdir(exist_ok=True)
    start = perf_counter()
    model(True)
    loaded = perf_counter() - start
    # Create the unknown text AFTER loading the model. No cache or recording lookup.
    subprocess.run(["python", "ci/import_fixture.py"], check=True)
    opened = perf_counter()
    rows = json.loads(subprocess.check_output(["ci/chinese/.build/release/Extract", "DuoReader/ImportProof.epub"]))
    passages = plan(rows)
    assert len(passages) == 2 and all(p.text != p.spoken for p in passages)
    report = dict(model=REVISION, voice="Serena", load=loaded, parsed=perf_counter()-opened, results=[])
    with TemporaryDirectory() as scratch:
        for i, p in enumerate(passages):
            pending = Path(scratch) / "new.wav"
            t = perf_counter()
            synthesize(p, pending)
            pcm = decode(pending)
            now = perf_counter()
            result = dict(text=p.text, spoken=p.spoken, elapsed=now-opened, seconds=now-t, audio=len(pcm)/RATE)
            print(result, flush=True)
            report["results"].append(result)
            (output / f"zh-{i}.wav").write_bytes(pending.read_bytes())
    print(report, flush=True)
    (output / "zh.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    measure()
