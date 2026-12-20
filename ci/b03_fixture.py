"""Check host-only trace export. Keep trace time separate from app uptime."""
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
times = []
sleep = []
for row in root.iter("row"):
    trace = row.find("backtrace")
    stamp = row.find("sample-time")
    if trace is None or stamp is None:
        continue
    frames = [resolve(x).get("name", "") for x in resolve(trace).iter("frame")]
    for symbol, target in [("b03_work", times), ("b03_sleep", sleep)]:
        if symbol in frames:
            target.append(int(resolve(stamp).text))
print("fixture pid/tid", pid, tid, "work samples", len(times), "sleep samples", len(sleep))
if len(set(times)) < 2:
    raise ValueError("no timestamped fixture stack series")
print("work range (raw trace units)", min(times), max(times))
