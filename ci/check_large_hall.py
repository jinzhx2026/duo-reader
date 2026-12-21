from pathlib import Path
root = Path("citation-proof")
pids = set()
for phase, rows in [("cold", "21632"), ("warm", "0")]:
    pid, start, end, *metrics = (root / (phase + ".worker")).read_text().split()
    pids.add(pid)
    assert metrics == ["169", "2757715", rows, "false", "true"], metrics
    events = {}
    for line in (root / (phase + ".tsv")).read_text().splitlines():
        process, uptime, wall, stage = line.split("\t")
        assert pid == process
        events.setdefault(stage, float(uptime))
    assert any(x.startswith("sync-us-") and x.endswith("-books-169") for x in events)
    init = events["app-init"]
    assert "first-update" in events and "scene-ready" in events and "controls-enabled" in events
    print("F03 HALL", phase, "pid", pid, "ms from app-init", {k:round(1000*(v-init),2) for k,v in events.items()},
          "workerStart", round(int(start)/1e6-init*1000,2), "workerEnd", round(int(end)/1e6-init*1000,2))
assert len(pids) == 2
