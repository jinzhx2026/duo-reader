"""Only the isolated fixture is inspected. Neither utterances nor audio leave the device."""
from pathlib import Path
import json
import sys

failed = []
for ext in ("epub", "txt"):
    try:
        events = json.loads(Path(sys.argv[1], "audio-" + ext + ".json").read_text())
        print("A04", ext, [(e["name"], e["page"]) for e in events], flush=True)
        assert [(e["name"], e["page"]) for e in events if e["name"] not in ("range", "didStart")] == [
            ("request", 3), ("submit", 3), ("pause", 3), ("turn", 4), ("turn", 5),
            ("request", 5), ("submit", 5), ("pause", 5), ("return", 5)]
        for page in (3, 5):
            group = {e["name"]: e for e in events if e["page"] == page}
            request = group["request"]["time"]
            voice = group["submit"]
            assert voice["same"] and voice["identifier"] and voice["language"].lower().startswith("zh")
            assert request <= voice["time"] <= group["range"]["time"] <= group["pause"]["time"]
            times = {name: round((group[name]["time"] - request) * 1000, 2)
                     for name in ("submit", "didStart", "range", "pause") if name in group}
            print("A04 SYSTEM", ext, page, voice["identifier"], voice["language"], voice["quality"], "rate", voice["rate"], "ms", times, flush=True)
    except Exception as error:
        failed.append((ext, repr(error)))
assert not failed, failed
