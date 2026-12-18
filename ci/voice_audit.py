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


def audit_memory(directory):
    """Audit scheduled buffers, playback callbacks and player-clock onset, not speaker onset."""
    lines = [line.split() for line in (directory/"timing.txt").read_text().splitlines() if line.strip()]

    def one(key, run=None):
        rows = [r for r in lines if r[0] == key and (run is None or r[1:2] == [str(run)])]
        if len(rows) != 1:
            raise ValueError(f"Expected one {key} for run {run}")
        return rows[0]

    env = one("VOICE_ENV")[1]
    load = float(one("LOAD")[1])
    prime = float(one("PRIME_SECONDS")[1])
    number = one("MEMORY_VALIDATED")[1]
    if (env not in ("physical", "simulator-or-host") or not valid(load) or not valid(prime)
            or not number.isdecimal() or not 1101 <= int(number) <= 9988):
        raise ValueError("Invalid environment or fixture")
    trials = {}
    for run, label in enumerate(("immediate","prepared","seek"), 1):
        ready = float(one("PCM_READY",run)[2])
        clock = one("MEMORY_CLOCK",run)
        end = one("MEMORY_END",run)
        if clock[2::2] != ["TAP","OPEN","LEAD","THERMAL"] or end[3::2] != ["ELAPSED","AUDIO"]:
            raise ValueError("Invalid playback fields")
        tap, opened, lead = map(float,clock[3:8:2])
        count, elapsed, audio = int(end[2]), float(end[4]), float(end[6])
        if (not all(valid(v) for v in (ready,tap,opened,elapsed,audio))
                or not 0 <= lead < tap or ready > tap or elapsed < audio*.9
                or abs(opened-tap-(prime if run == 2 else 0)) > .001
                or not (count == 7 if run == 1 else 1 <= count <= 7 if run == 2 else count == 1)):
            raise ValueError("Implausible playback measurements")
        queue = [r for r in lines if r[:2] == ["BUFFER_QUEUE",str(run)]]
        done = [r for r in lines if r[:2] == ["BUFFER_DONE",str(run)]]
        if len(queue) != count or sorted(int(r[2]) for r in done) != list(range(count)):
            raise ValueError("Incomplete playback")
        total = last = late = 0.
        for i, row in enumerate(queue):
            if int(row[2]) != i or row[3::2] != ["AT","DURATION","EST_LATE"]:
                raise ValueError("Unexpected buffer sequence")
            at, duration, delay = map(float,row[4::2])
            if (not valid(at) or not valid(duration) or not 0 <= delay <= at
                    or (i == 0 and not ready <= at <= tap)
                    or abs(delay - (max(0.,at-last) if i else 0.)) > .001):
                raise ValueError("Invalid queue timing")
            pcm(directory/("seek.wav" if run == 3 else f"en-{i}.wav"), round(duration*44100))
            total += duration
            last = max(at,last) + duration
            late += delay
        if abs(total-audio) > .001:
            raise ValueError("Duration mismatch")
        trials[label] = dict(callback=ready, clock_after_tap=tap, clock_after_open=opened,
                             lead=lead, buffers=count, estimated_lateness=late,
                             playback_elapsed=elapsed, audio_duration=audio)
    return dict(mode="memory", environment=env, load=load, prime=prime, trials=trials,
                release_eligible=False, reason="Player clock and callbacks cannot verify speaker output.")


def audit_stages(directory):
    """Split first-buffer latency without double counting concurrent synthesis and startup."""
    result = audit_memory(directory)
    result["mode"] = "stages"
    lines = (directory/"timing.txt").read_text().splitlines()
    stages = [line.split() for line in lines if line.startswith("VOICE_STAGE ")]
    calls = [line.split() for line in lines if line.startswith("VOICE_INFERENCE ")]
    if [s[1] for s in stages] != ["1","2","3"] or any(len(s)!=6 for s in stages):
        raise ValueError("Missing or duplicate playback stages")
    if any(len(row)!=4 for row in calls):
        raise ValueError("Incomplete inference trace")
    calls = [(float(a),float(b),int(n)) for _,a,b,n in calls]
    if any(not valid(a) or not valid(b) or b<=a or n<=4410 for a,b,n in calls):
        raise ValueError("Invalid inference trace")
    if any(a[1]>b[0] for a,b in zip(calls,calls[1:])):
        raise ValueError("Unexpected concurrent or unordered inference")
    starts = [float(row[2]) for row in stages]
    for i, key in enumerate(("immediate","prepared","seek")):
        trial = result["trials"][key]
        opened, parsed, activation, active = map(float,stages[i][2:])
        tap = opened + (result["prime"] if i==1 else 0)
        delivered = tap+trial["callback"]
        if not (0<opened<=parsed<=activation<=active<=delivered and math.isfinite(active)):
            raise ValueError("Invalid engine or parse timestamps")
        if i==1 and abs(activation-tap)>.001:
            raise ValueError("Preparation timestamp mismatch")
        # Japanese and Spanish probes run after the final, single-sentence seek.
        bound = starts[i+1] if i<2 else delivered
        group = [(a,b) for a,b,_ in calls if opened<=a<bound]
        if len(group)!=trial["buffers"] or group[-1][1]>bound:
            raise ValueError("Unexpected number of inference calls")
        begin,end = group[0]
        if begin<parsed or end>delivered or (i==1 and end>tap):
            raise ValueError("First inference does not match opening")
        trial.update(parse=parsed-opened, activation=active-activation,
                     to_inference=begin-opened, first_inference=end-begin,
                     overlap=max(0.,min(active,end)-max(activation,begin)),
                     dispatch_after_both=delivered-max(active,end),
                     callback_to_clock=trial["clock_after_tap"]-trial["callback"],
                     all_inference=[b-a for a,b in group])
    return result


def audit(directory, mode="cpu"):
    if mode == "stages":
        return audit_stages(directory)
    if mode == "memory":
        return audit_memory(directory)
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
    parser.add_argument("--mode", choices=["cpu","coreml","player","opening","memory","stages"], default="cpu")
    args = parser.parse_args()
    print(json.dumps(audit(args.directory, args.mode), indent=2))
