"""Check host-only trace export. Keep trace time separate from app uptime."""
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET

root = ET.parse("evidence/profile.xml")
refs = {x.get("id"): x for x in root.iter() if x.get("id")}


def resolve(x):
    return refs[x.get("ref")] if x.get("ref") else x


marks = Path("evidence/marks.tsv").read_text().splitlines()
if len(marks) != 4:
    raise ValueError("fixture did not complete")
pid, tid = marks[0].split()[:2]
states = Counter()
times = []
sleep = []
for row in root.iter("row"):
    thread = resolve(row.find("thread"))
    if resolve(thread.find("tid")).text != tid or resolve(resolve(thread.find("process")).find("pid")).text != pid:
        continue
    states[resolve(row.find("thread-state")).text] += 1
    tagged = row.find("tagged-backtrace")
    trace = (resolve(tagged) if tagged is not None else row).find("backtrace")
    stamp = row.find("sample-time")
    if trace is None or stamp is None:
        continue
    frames = [resolve(x).get("name", "") for x in resolve(trace).iter("frame")]
    for symbol, target in [("b03_work", times), ("b03_sleep", sleep)]:
        if symbol in frames:
            target.append(int(resolve(stamp).text))
print("main thread states", states)
print("fixture pid/tid", pid, tid, "work samples", len(times), "sleep samples", len(sleep))
if len(set(times)) < 2:
    raise ValueError("no timestamped fixture stack series")
print("work range (raw trace units)", min(times), max(times))

bursts = []
for ns in times:
    if not bursts or ns - bursts[-1][-1] > 150_000_000:
        bursts.append([])
    bursts[-1].append(ns)
print("bursts (count, span ms)", [(len(b), (b[-1]-b[0])/1e6) for b in bursts])
if len(bursts) != len(marks) or any(len(b) < 2 for b in bursts):
    raise ValueError("expected one work burst per fixture interval")
print("largest intra-burst gaps ms", [max(y-x for x,y in zip(b,b[1:]))/1e6 for b in bursts])
lo, hi = -float("inf"), float("inf")
for mark, burst in zip(marks, bursts):
    proc, thread, start, end, _ = mark.split()
    if (proc, thread) != (pid, tid):
        raise ValueError("fixture changed thread")
    lo = max(lo, float(start) - burst[0]/1e9)
    hi = min(hi, float(end) - burst[-1]/1e9)
print("compatible constant offsets (seconds)", lo, hi)
if lo > hi:
    raise ValueError("trace and fixture intervals disagree")
