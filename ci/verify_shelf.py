"""Verify a single app session. Keep raw frames and events on every failure."""
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageStat
from hinge_feedback import active_paper, read_feedback
from snapshot import image_info, verify_library

STAGES = ("assembling", "studio-installed", "assembled", "controls-ready",
          "picked", "opening", "reading", "returning", "returned", "empty-search")


COVER_OPEN = ("picked", "opening", "fold-back", "expanding", "reading")
RECORDING = STAGES[:4] + COVER_OPEN + ("ribbon", "closing", "covered") + STAGES[7:] + COVER_OPEN[:2] + ("withdraw",) + COVER_OPEN[2:]


def timeline(path, *, recording=False):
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
    expected = RECORDING if recording else STAGES
    if tuple(n for n in names if n != "first-update") != expected or names.index("first-update") > names.index("picked"):
        raise ValueError(f"incomplete selection or no scene update before pick: {names}")
    if recording:
        names[-6:] = ["repicked", "reopening", "withdraw", "refold", "reexpanding", "reopened"]
        if not ticks[names.index("reopening")] < ticks[names.index("withdraw")] < ticks[names.index("refold")]:
            raise ValueError("expected ribbon withdrawal before folding")
        for begin, end in (("fold-back", "reading"), ("refold", "reopened")):
            start, finish = names.index(begin), names.index(end)
            if not ticks[start] < ticks[start + 1] < ticks[finish]:
                raise ValueError("expected fold before expansion")
        if not ticks[names.index("ribbon")] < ticks[names.index("closing")] < ticks[names.index("covered")] < ticks[names.index("returning")]:
            raise ValueError("missing cover handoff interval")
    elapsed = {name: round(tick - ticks[0], 3) for name, tick in zip(names, ticks)}
    return elapsed, dict(zip(names, dates))


def check_console(shots, feedback, dates, captured):
    # Portrait cover only. Compare the cyan glyphs against the same device's
    # pre-selection console, independently of the moving background.
    w, h = map(int, feedback["size"].split("x"))
    if w >= h or feedback["status"] != "closed":
        raise ValueError("expected portrait cover")
    def region(name, box):
        with Image.open(shots[name]) as im:
            return im.convert("RGB").resize((w, h)).crop(box)

    def glyphs(name):
        button = region(name, (w-90, 72, w-38, 116))
        return {i for i, (r, g, b) in enumerate(zip(*(band.tobytes() for band in button.split())))
                if g > 125 and b > 165 and min(g, b) - r > 45}

    reference = glyphs("library-ready")
    if len(reference) < 30:
        raise ValueError("missing reference button")
    samples = ("shelf-after-return", "shelf-before-tap")
    scores = {k: round(len(reference & glyphs(k)) / len(reference), 3) for k in samples}
    if scores["shelf-before-tap"] < 0.7:
        raise ValueError(f"button not visible before tap: {scores}")
    if scores["shelf-after-return"] < 0.7:
        raise ValueError(f"button missing in earliest return sample: {scores}")
    # Camera motion may finish after the first sample. Once the button is
    # actionable, the book wall must stay put through the search response.
    wall = (30, 190, w-30, int(h * 0.63))
    views = [region(k, wall).convert("L") for k in ("shelf-before-tap", "shelf-search-result")]
    drift = ImageStat.Stat(ImageChops.difference(*views)).mean[0]
    if drift > 2:
        raise ValueError(f"camera moved during search: {drift}")
    box = (w//2-80, 120, w//2+80, 170)
    before, after = [region(k, box).convert("L") for k in ("shelf-before-tap", "shelf-search-result")]
    if sum(a > 180 and a-b > 70 for b, a in zip(before.tobytes(), after.tobytes())) < 60:
        raise ValueError("no visible search response")
    first = samples[0]
    return dict(buttonOverlap=scores, cameraDifference=round(drift, 3), firstVisibleSample=first,
                secondsAfterReturn=round(captured[first] - dates["returned"], 3))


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
    required = {"library-ready", "reading-after-flight", "reading-confirmed", "shelf-after-return", "shelf-before-tap",
                "shelf-search-result", "feedback-flight"}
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
                    and dates["returned"] <= captured["shelf-after-return"] < captured["shelf-before-tap"]
                    < dates["empty-search"] < captured["shelf-search-result"])):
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
    result["console"] = check_console(shots, feedback, dates, captured)
    result["hinge"] = feedback
    result["coverage"] = coverage
    result["captureSeconds"] = {k: round(t - dates["assembling"], 3) for k, t in captured.items()}
    if mode == "rotated":
        result["rotationDifference"] = round(rotation, 3)
    result_file.write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    verify(Path(sys.argv[1]), sys.argv[2])
