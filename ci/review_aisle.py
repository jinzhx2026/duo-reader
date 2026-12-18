"""Review Duo aisle recordings in presentation order. Requires ffmpeg and numpy.

Run python ci/review_aisle.py <extracted artifact dir> [--realtime].
Clock calibration measures rendered timestamps, not physical screen latency.
A missing color or a dark frame is a review candidate, never a UI assertion.
"""
import argparse
import csv
import itertools
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import statistics
import subprocess
import time

import numpy as np


def read_tick(im):
    # LampVideoClock is 128 x 12 pt, trailing inset 24 pt, top inset 8 pt.
    # The outer landscape pass can be rotated and is not used for calibration.
    crop = im[:50, -174:]
    red, green, blue = crop.transpose(2, 0, 1)
    y, x = np.where((red > 180) & (green < 65) & (blue > 180))
    if len(x) < 24:
        return None
    x, y = int(np.median(x)), int(np.median(y))
    if x + 94 >= crop.shape[1] or y < 1:
        return None
    row = crop[y - 1:y + 2].mean(axis=0)
    r, g, b = row[x + 88]
    if r > 90 or g < 130 or b < 160:
        return None
    tick = 0
    for i in range(16):
        value = row[x + 7 + i * 5].mean()
        if 70 < value < 185:
            return None
        tick = tick * 2 + int(value >= 185)
    return tick


def clock_origin(rows, reference):
    # Unwrap modulo 6553.6 s near this recording, including a wrap mid-case.
    samples = []
    for pts, _, tick in rows:
        if tick is not None:
            epoch = round(((reference + pts) * 10 - tick) / 65536)
            samples.append((tick + 65536 * epoch) / 10 - pts)
    if len(samples) < 8:
        return None
    center = statistics.median(samples)
    if abs(center - reference) > 30:
        return None
    errors = sorted(abs(t - center) for t in samples)
    return center, errors[int(0.95 * len(errors))], len(samples)


def classify(im, inner):
    sample = im[::3, ::3]
    if sample.mean() < 2:
        return "dark"
    if sample.mean() > 120:
        return "paper"
    r, g, b = sample.transpose(2, 0, 1)
    gold = (r > 184) & (g > 117) & (b < 172) & (r > g)
    ink = (r > 145) & (g > 145) & (b > 145)
    if inner:
        # Ignore the clock and require controls in the left leaf.
        gold, ink = gold[153:, 11:152], ink[20:, 159:]
    else:
        ink = ink[20:]
    if ink.sum() > 22:
        return "both" if gold.sum() > 38 else "text"
    return "other"


def leaf_markers(im):
    """Window references (red) and attached pane marks (green and blue).
    Only meaningful for the instrumented landscape Duo inner recording.
    """
    def present(x, y, channel):
        crop = im[y - 4:y + 4, x - 8:x + 8]
        primary = crop[:, :, channel]
        other = np.maximum(crop[:, :, (channel + 1) % 3], crop[:, :, (channel + 2) % 3])
        # The recorded blue marker can have green=135. Detect dominance
        # rather than fixed secondary-channel levels, including dim frames.
        return int(np.count_nonzero((primary > 72) &
                                    (primary.astype(int) - other > 40)) >= 36)
    return (present(238, 30, 0), present(713, 30, 0),
            present(238, 16, 1), present(713, 16, 2))


def side_levels(im):
    # Symmetrical samples of the inner background, off the text and controls.
    # Median intensity is robust to small antialiasing and glyph changes.
    h, w = im.shape[:2]
    band = im[h // 5:h // 3:3]
    left = band[:, w // 12:w // 3:3]
    right = band[:, w - w // 3:w - w // 12:3]
    return tuple(round(float(np.median(a.mean(axis=2))), 2) for a in (left, right))


def pair_intervals(levels, events):
    # A sparse VFR run may include a single presentation just before black.
    # Keep all frames. Assign cases only when all expected windows are unambiguous.
    order = [e["book"] for e in events if e["action"] == "close"]
    windows = []
    for visible, group in itertools.groupby(levels, key=lambda x: max(x[1:]) >= 4):
        frames = list(group)
        if not visible:
            continue
        spans = []
        for side, group2 in itertools.groupby(frames, key=lambda x:
                "left" if x[1] < 0.55 * x[2] else "right" if x[2] < 0.55 * x[1] else ""):
            sample = list(group2)
            if side:
                spans.append(dict(dimmer=side, first=sample[0][0], last=sample[-1][0],
                                  frames=len(sample)))
        windows.append(dict(first=frames[0][0], last=frames[-1][0],
                            frames=len(frames), asymmetric=spans))
    aligned = len(order) == len(windows) and len(order) in (6, 7) and all(
        w["last"] - w["first"] >= 3 for w in windows)
    if aligned:
        for window, book in zip(windows, order):
            window["case"] = book
    return dict(order_only=aligned, windows=windows, visual_acceptance="pending")


def reading_lights(im):
    """Locate both white lamp cores in the upright, full-size cover recording."""
    h, w = im.shape[:2]
    inset = round(min(16, w * 0.035))
    low, high = int(h * 0.19), int(h * 0.79)
    centers = []
    for x in (inset, w - inset):
        strip = im[low:high, x - 4:x + 4]
        y, _ = np.where(strip.min(axis=2) >= 200)
        if not 8 <= len(y) <= 48 or int(y.max()) - int(y.min()) > 8:
            return None
        centers.append(float(np.median(y)) + low + 0.5)
    if abs(centers[0] - centers[1]) > 2:
        return None
    return round(100 * (sum(centers) / (2 * h) - 0.20) / 0.58, 2)


def lamp_intervals(samples):
    # Do not silently interpolate missed frames or assume the screens share a clock.
    runs = []
    for visible, group in itertools.groupby(samples, key=lambda item: item[1] is not None):
        frames = list(group)
        if visible:
            runs.append(dict(first=frames[0][0], last=frames[-1][0], count=len(frames),
                             start_percent=frames[0][1], end_percent=frames[-1][1]))
    return runs


def review(path, realtime):
    inner = path.stem == "inner"
    w, h = (951, 669) if inner else (466, 678)
    filters = ("transpose=1," if inner else "") + f"scale={w}:{h},format=rgb24,setpts=N/TB"
    command = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-fflags", "+igndts",
               "-copyts", "-threads", "2", "-noautorotate", "-i", str(path), "-filter_threads", "1",
               "-vf", filters, "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
    with path.with_suffix(".csv").open() as f:
        times = [float(r["seconds"]) for r in csv.DictReader(f)]
    if not times or times != sorted(times):
        raise ValueError(f"Invalid timing for {path}")
    rows, markers, levels, lights = [], [], [], []
    pair = (path.parent / "cover-static.mp4").exists()
    with subprocess.Popen(command, stdout=subprocess.PIPE) as proc:
        start = time.monotonic()
        for pts in times:
            data = proc.stdout.read(w * h * 3)
            if len(data) != w * h * 3:
                raise ValueError(f"Missing frame at {pts} in {path}")
            if realtime:
                time.sleep(max(0, start + pts - time.monotonic()))
            im = np.frombuffer(data, dtype=np.uint8).reshape(h, w, 3)
            if path.stem == 'cover-clean':
                lights.append((pts, reading_lights(im)))
            if inner and pair:
                levels.append((pts, *side_levels(im)))
            rows.append((pts, classify(im, inner),
                         None if pair else read_tick(im)))
            if inner and not pair:
                markers.append((pts, rows[-1][1], *leaf_markers(im)))
        if proc.stdout.read(1) or proc.wait():
            raise ValueError(f"Decode mismatch for {path}")
    if lights:
        with path.with_suffix(".lights.csv").open("w") as f:
            out = csv.writer(f)
            out.writerow(("seconds", "estimated_percent"))
            out.writerows(lights)
        report = dict(intervals=lamp_intervals(lights), visual_acceptance="pending")
        (path.parent / "reading-lights.json").write_text(json.dumps(report, indent=2) + "\n")
    if levels:
        with path.with_suffix(".levels.csv").open("w") as f:
            out = csv.writer(f)
            out.writerow(("seconds", "left", "right"))
            out.writerows(levels)
        events = json.loads((path.parent / "events.json").read_text())
        report = pair_intervals(levels, events)
        # The static control has no gold play button. Don't score it as a lamp.
        for window in report["windows"]:
            if window.get("case") == "clean":
                samples = [row for row in rows if window["first"] <= row[0] <= window["last"]]
                window["text_without_controls"] = handover_flags(samples, None, [])
            else:
                for i, (t, _, tick) in enumerate(rows):
                    if window["first"] <= t <= window["last"]:
                        rows[i] = (t, window.get("case", "unassigned"), tick)
        (path.parent / "pair-review.json").write_text(json.dumps(report, indent=2) + "\n")
    if markers:
        with path.with_suffix(".markers.csv").open("w") as f:
            out = csv.writer(f)
            out.writerow(("seconds", "appearance", "left_ref", "right_ref", "left_leaf", "right_leaf"))
            out.writerows(markers)
    with path.with_suffix(".review.csv").open("w") as f:
        out = csv.writer(f)
        out.writerow(("seconds", "appearance", "render_tick"))
        out.writerows(rows)
    return rows


def handover_flags(rows, origin, events):
    """Flag every text-only stretch. Labels are hints, not causes."""
    flags = []
    markers = [e for e in events if e["action"] in ("fold", "close")]
    for state, group in itertools.groupby(rows, key=lambda r: r[1]):
        frames = list(group)
        if state != "text":
            continue
        start, end = frames[0][0], frames[-1][0]
        flag = dict(first=start, last=end, frames=len(frames))
        if origin and markers:
            utc = start + origin[0]
            nearest = min(markers, key=lambda e: abs(e["utc"] - utc))
            distance = utc - nearest["utc"]
            if abs(distance) <= 3:
                flag.update(book=nearest["book"], near=nearest["action"],
                            estimated_delta=round(distance, 3))
        flags.append(flag)
    return flags


def asymmetric_intervals(path):
    # Also include dimming frames that no longer meet text thresholds.
    with path.open() as f:
        rows = list(csv.DictReader(f))
    out = []
    for key, group in itertools.groupby(rows, key=lambda r: tuple(
            r[name] for name in ("left_ref", "right_ref", "left_leaf", "right_leaf"))):
        frames = list(group)
        if key[0] != key[1] or key[2] != key[3]:
            out.append(dict(first=float(frames[0]["seconds"]), last=float(frames[-1]["seconds"]),
                            frames=len(frames), window="".join(key[:2]), leaves="".join(key[2:])))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--realtime", action="store_true")
    args = parser.parse_args()
    root = args.folder
    references = json.loads((root / "cover-starts.json").read_text())
    refs = {"inner": json.loads((root / "clocks.json").read_text())["inner"]["launch"]}
    refs.update({"cover-" + k: v for k, v in references.items()})
    events = json.loads((root / "events.json").read_text())
    required = {"mist", "night", "hills", "river"}
    if set(references) not in (required, required | {"baseline", "unclocked"}, {"static", "clean"}, {"voice"}, {"desk"}, {"import"}):
        raise ValueError("Missing gallery or incomplete control pair")
    # Decode the independent recordings concurrently for real-time review.
    with ThreadPoolExecutor(max_workers=len(refs) if args.realtime else 1) as pool:
        tasks = {stem: pool.submit(review, root / (stem + ".mp4"), args.realtime)
                 for stem in refs}
    for stem, ref in refs.items():
        rows = tasks[stem].result()
        origin = clock_origin(rows, ref)
        print(stem, len(rows), "clock (offset UTC, p95 deviation, n)", origin, flush=True)
        if stem == "inner" and ("voice" in references or "desk" in references or "import" in references):
            print("No overlay clock. Inspect the inner recording in presentation order.")
            continue
        if stem == "inner" and "static" in references:
            print("Compare original video against pair-review.json; no timestamp overlays.")
            continue
        if stem == "inner":
            flags = handover_flags(rows, origin, events)
            report = dict(clock=origin, text_only=flags, visual_acceptance="pending")
            if "baseline" in references:
                report["asymmetric_markers"] = asymmetric_intervals(root / "inner.markers.csv")
            (root / "handover-review.json").write_text(json.dumps(report, indent=2) + "\n")
            if flags or not origin:
                print("Review original video: text-only frames or unavailable clock", flags)
        if origin:
            for e in events:
                if (stem == "inner" or stem == "cover-" + e["book"]) and e["action"] in (
                        "fold", "hold", "close", "returned", "closed"):
                    print(e["book"], e["action"], round(e["utc"] - origin[0], 3))
        for state, group in itertools.groupby(rows, key=lambda r: r[1]):
            frames = list(group)
            print(state, frames[0][0], frames[-1][0], len(frames), flush=True)


if __name__ == "__main__":
    main()
