"""One runner, one simulator, one immutable timed corpus. No UI interactions."""
import hashlib
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time

base = Path(sys.argv[1])
root = base.parent / "Library/Application Support/IsolatedF03"
app = "com.jin.duoreader"
pids = set()
fingerprint = None
priorities = {}
def sim(command, *args):
    return subprocess.check_output(["xcrun", "simctl", command, os.environ["DUO_UDID"], app, *args], text=True)

def run(label, *args):
    result = base / ("verify.txt" if "-verify" in args else "seed.txt")
    if result.exists():
        result.unlink()
    launch = sim("launch", "-storeProbe", *args)
    pid = launch.strip().split()[-1]
    assert pid.isdecimal() and pid not in pids, launch
    pids.add(pid)
    print("F03 launch", label, pid, flush=True)
    try:
        until = time.monotonic() + 260
        while not result.exists():
            assert time.monotonic() < until, label
            time.sleep(0.3)
        text = result.read_text()
        print("F03", label, text, flush=True)
        assert text.startswith("PASS pid=" + pid + " "), text
        return text
    finally:
        sim("terminate")

def sources():
    files = sorted(root.glob("*.txt"))
    assert len(files) == 169
    values = [(path.name, hashlib.sha256(path.read_bytes()).hexdigest()) for path in files]
    assert all(name == digest + ".txt" for name, digest in values)
    return values

def check_db(db):
    global fingerprint
    digest = hashlib.sha256()
    with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as connection:
        assert connection.execute("SELECT COUNT(DISTINCT book),COUNT(*) FROM passages").fetchone() == (169, 21632)
        for row in connection.execute("SELECT book,rev,pos,body FROM passages ORDER BY book,pos"):
            digest.update(repr(row).encode())
    connection.close()
    if fingerprint is None:
        fingerprint = digest.hexdigest()
    assert digest.hexdigest() == fingerprint

assert "prepared=169" in run("prepare", "-pairPrepare", "-pairDB0")
source = sources()
if os.environ.get("DB_PHASES") == "true":
    # Two newly built databases, then two counterbalanced pairs per database.
    # Every restart uses the exact same file as its adjacent partner.
    for phase, runs in [
        ("build", [(1, False), (2, True)]),
        ("restart", [(1, False), (1, True), (2, True), (2, False),
                     (1, True), (1, False), (2, False), (2, True)]),
        ("faults", [(1, False), (2, True)])
    ]:
        for seq, (slot, distinct) in enumerate(runs, 1):
            args = ["-pairDB" + str(slot)]
            db = root / args[0] / "index.sqlite"
            assert db.exists() == (phase != "build")
            before = db.stat().st_ino if db.exists() else None
            if phase != "build":
                args.append("-verify")
            if distinct:
                args.append("-dbDistinct")
            if phase == "faults":
                args.append("-pairFaults")
            label = f"{phase}-{seq}-db{slot}-" + ("distinct" if distinct else "group")
            text = run(label, *args)
            values = dict(re.findall(r"(\w+)=([^ ]+)", text))
            assert values["priority"] == "17,17" and values["workerMain"] == "false"
            assert values["distinct"] == str(distinct).lower() and values["hashed"] == "169"
            assert int(values["versions"]) == (0 if phase == "build" else 169)
            assert int(values["parsedRows"]) == (21632 if phase == "build" else 0)
            if phase != "build":
                assert db.stat().st_ino == before
                assert all(int(values[n]) == 0 for n in ["parseUs", "writeUs", "beginUs", "trimUs", "upsertUs", "commitUs"])
            if phase == "faults":
                assert values["faults"] == values["compatibility"] == "verified"
            check_db(db)
        assert sources() == source
        print("F03 DB verified", phase, fingerprint, flush=True)
    assert len(pids) == 13
    print("F03 DB PAIRS PASS", len(pids), flush=True)
    sys.exit(0)

# Adjacent pairs alternate order. Warm here means indexed, new process.
for phase, order in [("build", "1234"), ("restart", "2143"), ("faults", "12")]:
    for slot in order:
        mode = "medium" if slot in "23" else "utility"
        args = ["-pairDB" + slot]
        db = root / args[0] / "index.sqlite"
        assert db.exists() == (phase != "build")
        if mode == "medium":
            args.append("-pairMedium")
        if phase != "build":
            args.append("-verify")
        if phase == "faults":
            args.append("-pairFaults")
        text = run(phase + "-" + slot + "-" + mode, *args)
        values = dict(re.findall(r"(\w+)=([^ ]+)", text))
        assert values["hashed"] == "169" and values["workerMain"] == "false"
        assert values["parsedRows"] == ("21632" if phase == "build" else "0")
        if phase == "faults":
            assert values["faults"] == "verified"
        else:
            entry, end = values["priority"].split(",")
            priorities.setdefault(mode, entry)
            assert entry == end == priorities[mode], values
        check_db(db)
    assert sources() == source
    print("F03 verified", phase, fingerprint, flush=True)
assert int(priorities["utility"]) < int(priorities["medium"]), priorities
print("F03 WORKER PAIRS PASS", priorities, len(pids), flush=True)
