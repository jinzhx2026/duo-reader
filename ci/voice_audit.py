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


def audit_player(directory):
    """Compare player clock and actual WAV durations; never assume audible output."""
    rows = [line.split() for line in (directory/"timing.txt").read_text().splitlines()
            if line.startswith(("VOICE_ENV ", "LOAD ", "PLAY ", "MEDIA_CLOCK ", "PLAYER_END "))]
    if len(rows) != 23 or len(rows[0]) != 2 or rows[0][0] != "VOICE_ENV" or rows[1][0] != "LOAD":
        raise ValueError("Expected one complete seven-sentence player test")
    if rows[0][1] not in ("physical", "simulator-or-host"):
        raise ValueError("Unknown environment")
    load = float(rows[1][1])
    if not valid(load):
        raise ValueError("Missing load measurement")
    end = 0.
    gaps = []
    clips = []
    for i in range(7):
        play, clock, finish = rows[2+3*i:5+3*i]
        if (play[:2] != ["PLAY",str(i)] or play[2:9:2] != ["GAP","START","LENGTH","TEXT"]
            or clock[:2] != ["MEDIA_CLOCK",str(i)] or len(clock) != 10
            or clock[2::2] != ["AFTER_REQUEST","OFFSET","LEAD","THERMAL"]
            or finish[:3] != ["PLAYER_END",str(i),"ELAPSED"] or len(finish) != 4):
            raise ValueError("Incomplete or out-of-order playback")
        ready, length = float(play[5]), float(play[7])
        crossed, offset, lead = map(float,clock[3:8:2])
        elapsed = float(finish[3])
        if (not all(valid(v) for v in (ready,length,crossed,offset,elapsed))
            or not 0 <= lead <= offset <= length or crossed < ready or elapsed < .9*length):
            raise ValueError("Invalid or interrupted playback")
        first, _ = pcm(directory/f"en-{i}.wav", round(length*44100))
        start = crossed-offset
        if start < max(ready,end) - .025:
            raise ValueError("Impossible player timeline")
        if i:
            gaps.append(max(0.,start-end))
        end = start+length
        clips.append(dict(ready=ready, media_crossing=crossed, duration=length,
                          rms_lead=first, clock_estimated_start=start, thermal=int(clock[9])))
    return dict(mode="player", environment=rows[0][1], load=load, first_ready=clips[0]["ready"],
                first_media_crossing=clips[0]["media_crossing"], audio=sum(c["duration"] for c in clips),
                estimated_extra_wait=sum(gaps), worst_wait=max(gaps), gaps=gaps, clips=clips,
                release_eligible=False, reason="Media clock cannot measure physical speaker onset or listening quality")


def audit_opening(directory):
    """Compare memory callbacks only. Flag digit mismatches for human listening."""
    lines = (directory/"timing.txt").read_text().splitlines()
    transcript = json.loads((directory/"transcript.json").read_text())

    def single(prefix):
        rows = [line for line in lines if line.startswith(prefix + " ")]
        if len(rows) != 1:
            raise ValueError(f"Expected one {prefix}")
        return rows[0].split()

    metrics = {}
    for name in ("LOAD", "OPENING_PREPARATION", "READY_AT_TAP", "IMMEDIATE_TAP"):
        fields = single(name)
        if len(fields) != (4 if name == "READY_AT_TAP" else 2) or not valid(float(fields[1])):
            raise ValueError(f"Invalid {name}")
        metrics[name.lower()] = float(fields[1])
        if name == "READY_AT_TAP":
            if fields[2] != "AUDIO" or not valid(float(fields[3])):
                raise ValueError("Missing opening duration")
            metrics["audio_duration"] = float(fields[3])
    if single("SEEK_VALIDATED") != ["SEEK_VALIDATED", "1"]:
        raise ValueError("Seek not validated")
    warnings = []
    numbered = 0
    for i in range(7):
        key = f"en-{i}"
        row = single(f"PLAY {i}")
        if row[6:7] != ["LENGTH"] or row[8:9] != ["TEXT"] or not valid(float(row[7])):
            raise ValueError("Invalid playback record")
        pcm(directory/f"{key}.wav", round(float(row[7])*44100))
        original = " ".join(row[9:])
        heard = transcript.get(key)
        if not original or not isinstance(heard, str) or not heard.strip():
            raise ValueError(f"Missing text for {key}")
        expected = "".join(c for c in original if c.isdecimal())
        actual = "".join(c for c in heard if c.isdecimal())
        numbered += bool(expected)
        if expected != actual:
            warnings.append(dict(clip=key, source=original, transcript=heard))
    if not numbered:
        raise ValueError("Missing numeric test case")
    return dict(mode="opening", seconds=metrics, digit_review=warnings,
                release_eligible=False, reason="Memory callback only. Check device sound and listen manually.")


def audit(directory, mode="cpu"):
    if mode == "opening":
        return audit_opening(directory)
    if mode == "player":
        return audit_player(directory)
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
    parser.add_argument("--mode", choices=["cpu","coreml","player","opening"], default="cpu")
    args = parser.parse_args()
    print(json.dumps(audit(args.directory, args.mode), indent=2))
