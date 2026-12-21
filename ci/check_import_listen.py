"""Only the isolated fixture is inspected. Neither utterances nor audio leave the device."""
from pathlib import Path
import json
import sys
import os

failed = []
for ext in (("epub",) if os.getenv("AUDIO_EPUB_ONLY") == "1" else ("epub", "txt")):
    try:
        events = json.loads(Path(sys.argv[1], "audio-" + ext + ".json").read_text())
        origin = next(e["time"] for e in events if e["name"] == "request")
        for e in events:
            print("A04", ext, e["name"], e["page"], round((e["time"] - origin)*1000, 2),
                  e["identifier"], e["language"], e["same"], flush=True)
        actions = [(e["name"], e["page"]) for e in events
                   if not e["name"].startswith("stage-") and e["name"] not in ("range", "didStart", "finished")]
        if os.getenv("AUDIO_NAV") == "1":
            assert actions[0] == ("request", 3)
            assert actions[1:-3] in [[("pause", 3)], [("submit", 3), ("pause", 3)], []], actions
            assert actions[-3:] == [("turn", 4), ("turn", 5), ("return", 5)], actions
            assert all(e["same"] for e in events if e["name"] == "submit")
            print("A04 NAV ONLY", actions, flush=True)
            continue
        expected = [("request", 3), ("submit", 3), ("pause", 3), ("turn", 4), ("turn", 5),
                    ("request", 5), ("submit", 5), ("pause", 5), ("return", 5)]
        if actions == [("request", 3)] + expected:
            assert any(e["name"].startswith("stage-timeout-") and e["page"] == 3 for e in events)
            print("A04", ext, "FIRST REQUEST FAILED, checking explicit recovery only", flush=True)
        else:
            assert actions == expected, actions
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
