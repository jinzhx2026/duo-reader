"""Read one timed-events.tsv per early-entry launch. All durations are seconds."""
import argparse
import json
import math
from pathlib import Path
import re
from zipfile import ZipFile, is_zipfile


def read_trace(path):
    if not is_zipfile(path):
        return path.read_text(encoding="utf-8")
    with ZipFile(path) as archive:
        names = [n for n in archive.namelist() if n.split("/")[-1] == "timed-events.tsv"]
        if len(names) != 1:
            raise ValueError("expected one timed-events.tsv")
        return archive.read(names[0]).decode("utf-8")


def measure(text, baseline=False):
    events = {}
    pids = set()
    last = -1.0
    for line in text.splitlines():
        pid, stamp, _, stage = line.split("\t")
        pids.add(int(pid))
        now = float(stamp)
        if not math.isfinite(now) or now < last:
            raise ValueError("invalid or decreasing uptime")
        events.setdefault(stage, []).append(now)
        last = now
    if len(pids) != 1 or "prewarm-start" in events:
        raise ValueError("expected one launch without prewarm")

    def one(key):
        if len(events.get(key, [])) != 1:
            raise ValueError("missing or repeated " + key)
        return events[key][0]

    def tagged(prefix):
        keys = [k for k in events if k.startswith(prefix)]
        if len(keys) != 1:
            raise ValueError("missing or repeated " + prefix)
        return keys[0][len(prefix):], one(keys[0])

    def delta(a, b):
        if not (math.isfinite(a) and math.isfinite(b) and 0 <= a <= b):
            raise ValueError(f"invalid interval {a} -> {b}")
        return round(b - a, 6)

    stages = ("threshold-shown entry-source-programmatic threshold-tap canopy-skipped "
              "assembling hall-start hall-end racks-start racks-end assembled first-update "
              "scene-ready controls-ready threshold-ready threshold-dismissed controls-enabled "
              "bookstore-tap bookstore-visible").split()
    times = [one(k) for k in stages]
    if not 0 < times[2] - times[0] < 0.65:
        raise ValueError("entry outside early action window")
    # Independent update subscriptions can deliver in either order.
    if not one("assembled") <= one("first-update") <= one("bookstore-visible"):
        raise ValueError("unexpected first update")
    chain = [s for s in stages if s != "first-update"]
    result = {a + " -> " + b: delta(one(a), one(b)) for a, b in zip(chain, chain[1:])}
    result["assembled -> first-update"] = delta(one("assembled"), one("first-update"))
    result["action -> enabled"] = delta(one("threshold-tap"), one("controls-enabled"))
    if baseline:
        return result

    for key in ("threshold-tap", "threshold-ready"):
        result[key + " audit interval"] = delta(one(key), one("probe-" + key + "-write-return"))
        payload, logged = tagged("probe-" + key + "-queue-start=")
        start, worker, main = map(float, re.split("-worker=|-main=", payload))
        delta(one(key), start)
        delta(main, logged)
        result[key + " worker delay incl 100ms"] = delta(start, worker)
        result[key + " main queue delay"] = delta(worker, main)

    received, logged = tagged("probe-scene-main-received=")
    result["subscription -> callback"] = delta(one("probe-subscribe"), float(received))
    result["callback -> main marker"] = delta(float(received), logged)
    delta(logged, one("scene-ready"))
    for a, b in [("threshold-tap", "probe-entrance-state-set"),
                 ("threshold-tap", "probe-library-appear"),
                 ("probe-entrance-state-set", "canopy-skipped"),
                 ("threshold-ready", "probe-sleep-start"),
                 ("probe-sleep-start", "probe-sleep-resumed"),
                 ("probe-sleep-resumed", "threshold-dismissed"),
                 ("threshold-dismissed", "probe-console-appear")]:
        result[a + " -> " + b] = delta(one(a), one(b))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true", help="historical traces without probes")
    parser.add_argument("paths", type=Path, nargs="+")
    args = parser.parse_args()
    for path in args.paths:
        try:
            print(json.dumps({"file": str(path), "seconds": measure(read_trace(path), args.baseline)}))
        except (ValueError, OSError) as exc:
            parser.error(f"{path}: {exc}")
