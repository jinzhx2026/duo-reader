"""Offline B03 coverage planning. Synthetic ticks are never stack evidence.

Run python3 ci/b03_windows.py timed-events.tsv [--samples samples.jsonl].
Each JSON line must have integer pid, thread "main", uptime in seconds on
the app's systemUptime clock, error in seconds bounding alignment uncertainty,
and frames (nonempty list of symbol strings). Never use command start time
as a substitute for a frame timestamp. No wall-clock conversion here.
"""
import argparse
import json
import math
from pathlib import Path

from measure_b03 import measure, read_trace


def windows(trace):
    measure(trace)  # Preserve the original early-entry and single-launch checks.
    events = {}
    callbacks = []
    for line in trace.splitlines():
        pid, stamp, _, label = line.split("\t")
        events[label] = float(stamp)
        if label.startswith("probe-scene-main-received="):
            callbacks.append((float(label.split("=")[1]), float(stamp)))
    (received, resumed), = callbacks
    if not events["assembled"] <= events["probe-subscribe"] <= received <= resumed <= events["scene-ready"]:
        raise ValueError("callback outside scene window")
    return int(pid), {
        "entry": (events["threshold-tap"], events["assembling"]),
        "hall": (events["hall-start"], events["hall-end"]),
        "racks": (events["racks-start"], events["racks-end"]),
        "subscription": (events["probe-subscribe"], received),
        "main_resume": (received, resumed),
        "fade": (events["threshold-ready"], events["threshold-dismissed"]),
    }


def classify(pid, spans, samples):
    groups = {key: [] for key in spans}
    groups["unassigned"] = []
    prev = -1
    for sample in samples:
        t, err = sample["uptime"], sample["error"]
        frames = sample["frames"]
        if (type(sample["pid"]) is not int or sample["pid"] != pid or sample["thread"] != "main"
                or not isinstance(frames, list) or not frames
                or not all(isinstance(f, str) and f.strip() for f in frames)
                or not all(type(v) in (int, float) and math.isfinite(v) for v in (t, err))
                or err < 0 or t < 0 or t <= prev):
            raise ValueError("invalid process, main stack or timestamp")
        prev = t
        key = next((k for k, (a, b) in spans.items() if a < t - err and t + err < b),
                   "unassigned")
        groups[key].append(sample)
    return groups


def plan(spans, period_ms, error_ms):
    # Strict interior on a nanosecond grid. An exact multiple can lose both endpoints.
    if period_ms <= 0 or error_ms < 0:
        raise ValueError("invalid sampling parameters")
    return {key: {"duration_ms": round((b-a)*1000, 3),
                  "min_synthetic_ticks": max(0, math.ceil((round((b-a)*1e9)-2*error_ms*1000000)/(period_ms*1000000))-1)}
            for key, (a, b) in spans.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--samples", type=Path)
    parser.add_argument("--period-ms", type=int, default=10)
    parser.add_argument("--error-ms", type=int, default=2)
    args = parser.parse_args()
    pid, spans = windows(read_trace(args.trace))
    if args.samples:
        rows = [json.loads(line) for line in args.samples.read_text().splitlines()]
        if not rows:
            parser.error("empty sample stream")
        groups = classify(pid, spans, rows)
        print(json.dumps(groups, ensure_ascii=False))
    else:
        print(json.dumps({"mode": "synthetic", "pid": pid,
                          "period_ms": args.period_ms, "error_ms": args.error_ms,
                          "windows": plan(spans, args.period_ms, args.error_ms)}))


if __name__ == "__main__":
    main()
