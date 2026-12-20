"""Summarize Mach run_state observations. Running includes runnable threads."""
from collections import Counter
from pathlib import Path
import math

from b03_windows import windows


def summarize(trace, states):
    pid, spans = windows(trace)
    samples = []
    last = -1
    for line in states.splitlines():
        proc, start, end, result, state = line.split("\t")
        a, b = float(start), float(end)
        if int(proc) != pid or int(result) or not (last < a <= b and math.isfinite(b)):
            raise ValueError("wrong process, invalid clock or failed thread_info")
        last = b
        samples.append((a, b, int(state)))
    print("PID", pid, "total", len(samples), "1=running/runnable 3=waiting")
    for label, (lo, hi) in spans.items():
        rows = [(a, b, st) for a, b, st in samples if lo < a <= b < hi]
        points = [lo] + [a for a, _, _ in rows] + [hi]
        gap = max(y-x for x, y in zip(points, points[1:]))
        print(label, "seconds", round(hi-lo, 4), "observations", dict(Counter(r[2] for r in rows)),
              "max gap ms", round(gap*1000, 2))
        if label in ("entry", "hall", "racks", "fade") and not rows:
            raise ValueError("no observations in " + label)


if __name__ == "__main__":
    summarize(Path("shelf/timed-events.tsv").read_text(), Path("shelf/entry-states.tsv").read_text())
