"""Verify a single app session. Keep raw frames and events on every failure."""
import json
from pathlib import Path
import sys

from PIL import ImageChops, ImageStat
from snapshot import image_info, verify_library

STAGES = ("assembling", "studio-installed", "assembled", "controls-ready",
          "picked", "opening", "reading", "returning", "returned")


def events(path):
    rows = [line.split("\t") for line in path.read_text().splitlines()]
    if not rows or any(len(row) != 4 for row in rows) or len({r[0] for r in rows}) != 1:
        raise ValueError("incomplete trace or multiple app processes")
    ticks = [float(r[1]) for r in rows]
    names = [r[3] for r in rows]
    if ticks != sorted(ticks) or names.count("first-update") != 1:
        raise ValueError(f"invalid scene timeline: {names}")
    if tuple(n for n in names if n != "first-update") != STAGES or names.index("first-update") > names.index("picked"):
        raise ValueError(f"incomplete selection or no scene update before pick: {names}")
    return {name: round(tick - ticks[0], 3) for name, tick in zip(names, ticks)}


def verify(folder, mode):
    if mode not in ("direct", "rotated"):
        raise ValueError(mode)
    times = events(folder / "shelf-events.tsv")
    report = (folder / "archive-light").read_text()
    if not report.startswith("studio "):
        raise ValueError("studio lighting unavailable")
    root = folder / "attachments"
    manifest = json.loads((root / "manifest.json").read_text())
    shots = {}
    for entry in manifest:
        for a in entry["attachments"]:
            key = a["suggestedHumanReadableName"].split("_")[0]
            if key in shots:
                raise ValueError(f"duplicate screenshot {key}")
            if key in ("library-ready", "library-turned", "reading-after-flight", "shelf-after-return"):
                shots[key] = root / a["exportedFileName"]
    required = {"library-ready", "reading-after-flight", "shelf-after-return"}
    if mode == "rotated":
        required.add("library-turned")
    if set(shots) != required:
        raise ValueError(f"missing or incorrect screenshots: {set(shots)}")
    for name, path in shots.items():
        if name == "reading-after-flight":
            if ImageStat.Stat(image_info(path)[1]).mean[0] < 150:
                raise ValueError("missing paper")
        else:
            verify_library(path)
    if mode == "rotated":
        a, b = (image_info(shots[k])[1].crop((10, 36, 118, 86)) for k in ("library-ready", "library-turned"))
        if ImageStat.Stat(ImageChops.difference(a, b)).mean[0] < 2:
            raise ValueError("no visible rotation")
    result = dict(mode=mode, lighting=report, elapsed=times, frames={k: p.name for k, p in shots.items()})
    (folder / "result.json").write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    verify(Path(sys.argv[1]), sys.argv[2])
