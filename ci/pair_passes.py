"""Match independent captures by pose, never by treating their clocks as one take."""
import json
import re
import sys
from pathlib import Path

POSES = ["01-closed", "02-half", "03-open", "04-half", "05-closed"]


def correlate(events, samples):
    order = [(panel, pose) for panel in ("active", "inner") for pose in POSES]
    if [(p, k) for p, k, _ in events] != order:
        raise ValueError("missing or unordered screen events")
    rows = []
    last = 0
    for panel, key, stamp in events:
        if not float(stamp) > last:
            raise ValueError("overlapping or unordered captures")
        last = float(stamp)
        s = samples[panel][key]
        if s["anchor"] != "1" or s["pages"] != ("1" if key.endswith("closed") else "1,2"):
            raise ValueError("reading position changed")
        rows.append(dict(recording=panel+".mp4", pose=key, epoch=last,
                         degrees=s["deg"], pixels=s["displayPixels"], pages=s["pages"]))
    return rows


if __name__ == "__main__":
    root = Path(sys.argv[1])
    events = re.findall(r"^(active|inner) .*?(\d\d-[a-z]+) radians=.*? epoch=([0-9.]+)",
                        (root / "events.log").read_text(), re.M)
    samples = {p: json.loads((root / d / "poses.json").read_text())["samples"]
               for p, d in [("active", "poses"), ("inner", "inner-poses")]}
    (root / "paired.json").write_text(json.dumps(correlate(events, samples), indent=2))
