"""Report matched test-book measurements. Mac compute is never an iPhone latency."""
import argparse
import json
from pathlib import Path

from voice_audit import audit, valid
from voice_onset import RATE, inspect_start, read_clip


def fixture(folder):
    tokens = [s.split()[-1] for s in (folder/"timing.txt").read_text().splitlines()
              if s.startswith("MEMORY_VALIDATED ")]
    if len(tokens) != 1 or not tokens[0].isdecimal():
        raise ValueError("Expected one book identifier")
    return tokens[0]


def compare(folder, baseline):
    result = audit(folder,"stages")
    audit(baseline,"memory")
    number = fixture(folder)
    if number != fixture(baseline):
        raise ValueError("Different fixture numbers")
    files = [f"en-{i}.wav" for i in range(7)]+["seek.wav","ja.wav","es.wav"]
    identical = {}
    for name in files:
        data = (folder/name).read_bytes()
        if not data:
            raise ValueError("Empty clip")
        identical[name] = data == (baseline/name).read_bytes()
    result.update(fixture=number, identical=identical)
    return result


def native(folder):
    data = (folder/"native.txt").read_text().splitlines()
    rows = [s.split() for s in data if s.startswith("NATIVE ") and s.split()[1].isdigit()]
    if len(rows)!=16:
        raise ValueError("Missing native trials")
    text = []
    times = []
    for i, row in enumerate(rows):
        expected = {7:"ja",8:"es"}.get(i,"en")
        if row[1:3] != [str(i),expected] or row[3:11:2] != ["COMPUTE","TIME","LENGTH","LEAD"]:
            raise ValueError("Malformed native measurements")
        compute, elapsed, duration, lead = map(float,row[4:11:2])
        if not (valid(compute) and valid(elapsed) and valid(duration) and 0<=lead<duration and elapsed>=compute):
            raise ValueError("Invalid native timing")
        samples = read_clip(folder/f"native-{i}.wav")
        if len(samples)!=round(duration*RATE):
            raise ValueError("Native clip length mismatch")
        onset = inspect_start(samples)
        text.append(" ".join(row[11:]))
        times.append(dict(compute=compute, duration=duration, lead=onset["original_onset"],
                          estimated_lead=onset["estimated_onset"]))
    if not all(fixture(folder) in text[i] for i in (2,9)):
        raise ValueError("Wrong room number")
    groups = {"opening":[0,10,13],"last":[6,11,14],"seek":[9,12,15]}
    for indices in groups.values():
        if len({text[i] for i in indices})!=1:
            raise ValueError("Repeated phrases differ")
    return dict(mac_cpu={k:[times[i] for i in indices] for k,indices in groups.items()},
                first_seven_compute=sum(v["compute"] for v in times[:7]),
                first_seven_duration=sum(v["duration"] for v in times[:7]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("baseline",type=Path)
    parser.add_argument("--native",action="store_true",help="Also check all 16 Mac WAVs with ffmpeg")
    args=parser.parse_args()
    result=compare(args.directory,args.baseline)
    if args.native:
        result.update(native(args.directory))
    print(json.dumps(result,indent=2))
