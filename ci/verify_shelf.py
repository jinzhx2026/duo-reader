"""Verify a single app session. Keep raw frames and events on every failure."""
import json
import math
from pathlib import Path
import sys

from PIL import ImageChops, ImageStat
from hinge_feedback import active_paper, read_feedback
from snapshot import image_info, verify_library

STAGES = ("assembling", "studio-installed", "assembled", "controls-ready",
          "picked", "opening", "reading", "returning", "returned")


def timeline(path):
    rows = [line.split("\t") for line in path.read_text().splitlines()]
    if not rows or any(len(row) != 4 for row in rows) or len({r[0] for r in rows}) != 1:
        raise ValueError("incomplete trace or multiple app processes")
    ticks = [float(r[1]) for r in rows]
    dates = [float(r[2]) for r in rows]
    if not all(math.isfinite(t) for t in ticks + dates) or dates != sorted(dates):
        raise ValueError("invalid app clock")
    names = [r[3] for r in rows]
    if ticks != sorted(ticks) or names.count("first-update") != 1:
        raise ValueError(f"invalid scene timeline: {names}")
    if tuple(n for n in names if n != "first-update") != STAGES or names.index("first-update") > names.index("picked"):
        raise ValueError(f"incomplete selection or no scene update before pick: {names}")
    elapsed = {name: round(tick - ticks[0], 3) for name, tick in zip(names, ticks)}
    return elapsed, dict(zip(names, dates))


def verify(folder, mode):
    if mode not in ("direct", "rotated"):
        raise ValueError(mode)
    result_file = folder / "result.json"
    result_file.unlink(missing_ok=True)
    times, dates = timeline(folder / "shelf-events.tsv")
    report = (folder / "archive-light").read_text()
    if not report.startswith("studio "):
        raise ValueError("studio lighting unavailable")
    root = folder / "attachments"
    manifest = json.loads((root / "manifest.json").read_text())
    required = {"library-ready", "reading-after-flight", "reading-confirmed", "shelf-after-return", "feedback-flight"}
    if mode == "rotated":
        required.add("library-turned")
    shots = {}
    captured = {}
    device = set()
    method = "testSelectedBookReturnsToShelf" if mode == "direct" else "testSelectAfterRotation"
    for entry in manifest:
        for a in entry["attachments"]:
            key = a["suggestedHumanReadableName"].split("_")[0]
            if key in shots:
                raise ValueError(f"duplicate screenshot {key}")
            if key in required or key == "library-turned":
                if entry["testIdentifier"].removesuffix("()") != "LookupTests/" + method or a["deviceName"] != "iPhone Duo":
                    raise ValueError("unexpected test or device")
                device.add(a["deviceId"])
                captured[key] = float(a["timestamp"])
                shots[key] = root / a["exportedFileName"]
    if set(shots) != required:
        raise ValueError(f"missing or incorrect screenshots: {set(shots)}")
    # xcresulttool exports in reverse order. Use capture dates and the app's
    # wall clock to associate the images, and uptime for event durations.
    start = dates["controls-ready"]
    ready = captured["library-ready"]
    turned = captured.get("library-turned", ready)
    if (len(device) != 1 or not all(map(math.isfinite, captured.values()))
            or not (start <= ready <= turned < dates["picked"]
                    and dates["reading"] <= captured["reading-after-flight"] <= captured["feedback-flight"]
                    <= captured["reading-confirmed"] < dates["returning"]
                    and dates["returned"] <= captured["shelf-after-return"])):
        raise ValueError("screenshots outside app stages or mixed devices")
    feedback = read_feedback(shots.pop("feedback-flight").read_text())
    coverage = {}
    if len({image_info(path)[0] for path in shots.values()}) != 1:
        raise ValueError("display size changed during selection")
    for name, path in shots.items():
        if name.startswith("reading-"):
            sheet = image_info(path)[1]
            if ImageStat.Stat(sheet).mean[0] < 150:
                raise ValueError("missing paper")
            if ImageStat.Stat(sheet.crop((12, 24, 116, 82))).stddev[0] < 3:
                raise ValueError("blank paper behind controls")
            coverage[name] = active_paper(path, feedback)
        else:
            verify_library(path)
    if mode == "rotated":
        a, b = (image_info(shots[k])[1].crop((10, 36, 118, 86)) for k in ("library-ready", "library-turned"))
        rotation = ImageStat.Stat(ImageChops.difference(a, b)).mean[0]
        if rotation < 2:
            raise ValueError("no visible rotation")
    result = dict(mode=mode, lighting=report, elapsed=times, frames={k: p.name for k, p in shots.items()})
    result["hinge"] = feedback
    result["coverage"] = coverage
    result["captureSeconds"] = {k: round(t - dates["assembling"], 3) for k, t in captured.items()}
    if mode == "rotated":
        result["rotationDifference"] = round(rotation, 3)
    result_file.write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    verify(Path(sys.argv[1]), sys.argv[2])
