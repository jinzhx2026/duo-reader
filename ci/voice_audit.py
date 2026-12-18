"""Audit paired offline trials. Never turn a non-device benchmark into a release pass."""
from collections import defaultdict
from pathlib import Path
import argparse
import hashlib
import json
import math
import wave
from array import array
import sys


def valid(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def pcm(path, count):
    with wave.open(str(path), "rb") as clip:
        if clip.getparams()[:3] != (1,2,44100) or clip.getnframes() != count:
            raise ValueError(f"Invalid format: {path}")
        raw = clip.readframes(count)
    if len(raw) != count * 2:
        raise ValueError(f"Truncated: {path}")
    values = array("h", raw)
    if sys.byteorder != "little":
        values.byteswap()
    # Detect 10 ms RMS above -45 dBFS instead of relying on one sample.
    for i in range(0, len(values)-440, 441):
        if sum(x*x for x in values[i:i+441]) > 441 * 32768**2 * 10**(-4.5):
            return i/44100, hashlib.sha256(raw).hexdigest()
    raise ValueError(f"Silent output: {path}")


def playback(rows, head_start=0., speed=1.):
    """Replay one worker, at most three future clips and a six-second refill target.
    head_start counts from the start of generation, not from model installation.
    The first clip enters the sink at click time or when ready, whichever is later.
    """
    if head_start < 0 or not valid(speed) or not rows:
        raise ValueError("No valid replay")
    ready = 0.
    ends, starts = [], []
    stalls = []
    for i, row in enumerate(rows):
        if i:
            # Once the active clip is playing its whole duration no longer
            # counts toward queued audio. The pending synth counts as a slot.
            j = max(0, i-3)
            while j < i-1 and ends[i-1]-ends[j] >= 6:
                j += 1
            ready = max(ready, starts[j])
        ready += row["compute"]
        if i and ready > ends[-1]:
            stalls.append(ready-ends[-1])
        starts.append(max(ready, ends[-1] if i else head_start))
        ends.append(starts[-1] + row["duration"]/speed)
    return dict(wait=starts[0]-head_start, gaps=len(stalls), missing=sum(stalls))


def audit(directory, mode="cpu"):
    if mode not in ("cpu","coreml"):
        raise ValueError("Unknown mode")
    groups = defaultdict(list)
    for row in json.loads((directory/"trials.json").read_text()):
        if any(not valid(row[k]) for k in ("duration","compute","load","samples")):
            raise ValueError("Invalid timing")
        if not all(type(row[k]) is int and row[k] >= 0 for k in ("run","index","samples","threads")):
            raise ValueError("Invalid identifiers")
        if abs(row["duration"] - row["samples"]/44100) > 1e-6:
            raise ValueError("Sample count mismatch")
        groups[row["run"]].append(row)
    sequence = [2,1,1,2] if mode == "cpu" else [2]
    if sorted(groups) != list(range(len(sequence))):
        raise ValueError("Trial missing")
    results = []
    fingerprints = {}
    locales = None
    for run, threads in enumerate(sequence):
        rows = groups[run]
        if [r["index"] for r in rows] != list(range(len(rows))):
            raise ValueError("Missing or reordered sentence")
        if not all(r["threads"] == threads and r["load"] == rows[0]["load"] for r in rows):
            raise ValueError("Thread or session mismatch")
        languages = [r["locale"] for r in rows]
        if locales is None:
            locales = languages
        expected = ["en-US"]*(7 if mode == "cpu" else 3) + ["ja","es"]
        if languages != locales or languages != expected:
            raise ValueError("Unexpected test sequence")
        elapsed = end = gap = 0.
        identical = []
        for r in rows:
            i = r["index"]
            silence,digest = pcm(directory/f"trial-{run}-{i}.wav", r["samples"])
            key = 0 if mode == "coreml" and i == 2 else i
            if key in fingerprints:
                identical.append(fingerprints[key] == digest)
            else:
                fingerprints[key] = digest
            if i == 0:
                lead = silence
            if r["locale"] == "en-US":
                # Optimistic bound: generate serially, with unlimited read-ahead.
                elapsed += r["compute"]
                if i:
                    gap += max(0.,elapsed-end)
                end = max(end,elapsed) + r["duration"]
        english = rows[:-2]
        duration = sum(r["duration"] for r in english)
        first = rows[0]["compute"] + lead
        results.append(dict(run=run, threads=threads, load=rows[0]["load"],
                            first_compute=rows[0]["compute"], silence=lead,
                            first_without_load=first, first_with_load=first+rows[0]["load"],
                            english_duration=duration, english_compute=elapsed, ratio=elapsed/duration,
                            ideal_stall=gap, ja_compute=rows[-2]["compute"], es_compute=rows[-1]["compute"],
                            matching=sum(identical), compared=len(identical),
                            queue=playback(english), double_speed=playback(english, speed=2)))
    return dict(trials=results, mode=mode, release_eligible=False,
                reason="No end-to-end device onset, 30-minute playback or listening acceptance")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--mode", choices=["cpu","coreml"], default="cpu")
    args = parser.parse_args()
    print(json.dumps(audit(args.directory, args.mode), indent=2))
