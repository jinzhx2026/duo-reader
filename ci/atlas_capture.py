"""Keep only launch diagnostics for this isolated test, including after a failed tap."""
from pathlib import Path
import json
import os
import re
import subprocess
import sys

out = Path("citation-proof")
out.mkdir(exist_ok=True)
udid = os.environ["DUO_UDID"]
container = subprocess.check_output(
    ["xcrun", "simctl", "get_app_container", udid, "com.jin.duoreader", "data"], text=True
).strip()
pids = set()
for phase in ("seed", "after-clean", "after-direct"):
    file = Path(container, "Documents", f"atlas-launch-{phase}.txt")
    if not file.exists():
        print("F04 missing", phase)
        continue
    text = file.read_text()
    print(text, flush=True)
    (out / file.name).write_text(text)
    pids.update(re.findall(r"pid=(\d+)", text))
reports = []
diagnostics = Path.home().joinpath("Library/Logs/DiagnosticReports")
for report in diagnostics.glob("*.ips"):
    if not report.name.startswith(("DuoReader", "SimMetalHost")):
        continue
    if report.stat().st_mtime < (out / "displays.txt").stat().st_mtime:
        continue
    try:
        raw = report.read_text()
        data = json.loads(raw.split("\n", 1)[1])
        pid = str(data.get("pid"))
        term = data.get("termination", {})
        details = json.dumps([term, data.get("asi", {})])
        host = report.name.startswith("SimMetalHost")
        linked = [p for p in pids if re.search(r"(?<!\d)" + p + r"(?!\d)", details)]
        if host:
            if not linked:
                continue
        elif pid not in pids or udid not in data.get("procPath", ""):
            continue
        stacks = []
        for thread in data.get("threads", []):
            if thread.get("triggered") or thread.get("queue") == "com.apple.main-thread":
                stacks.append({"triggered": thread.get("triggered", False),
                               "symbols": [f.get("symbol", "?")[:100] for f in thread.get("frames", [])[:12]]})
        reports.append({"pid": pid, "role": "SimMetalHost" if host else "DuoReader",
                        "linked_app_pids": linked, "at": data.get("captureTime"),
                        "signal": data.get("exception", {}).get("signal"),
                        "code": term.get("code"), "namespace": term.get("namespace"),
                        "xpc": re.findall(r"XPC_ERROR_[A-Z_]+", details),
                        "gpu": re.findall(r"GPU[^\"\\]{0,64}error[^\"\\]{0,24}", details, re.I),
                        "stacks": stacks})
    except (ValueError, KeyError, IndexError):
        print("F04 unreadable simulator diagnostic")
print("F04 matching simulator reports", reports, flush=True)
(out / "launch-summary.json").write_text(json.dumps({"pids": sorted(pids), "matching_reports": reports}))
if "--check" in sys.argv:
    assert len(pids) == 3, pids
    for phase in ("seed", "after-clean", "after-direct"):
        text = (out / f"atlas-launch-{phase}.txt").read_text()
        for required in ["cold-init", "phase=active", "shelf-enabled=true", "atlas-frame=",
                         "visitAtlas enabled=true", "present-atlas", "open-suggestions"]:
            assert required in text, (phase, required)
        if os.environ.get("ATLAS_MOUNT") == "true":
            assert not reports, reports
            assert "DIAGNOSTIC-NO-3D" not in text
            markers = ["reality-assembling", "reality-assembled", "reality-scene-ready",
                       "hall-ready", "shelf-enabled=true", "visitAtlas enabled=true", "open-suggestions"]
            if os.environ.get("ATLAS_PAIR", "").startswith("original"):
                assert "mount-ready" not in text
            else:
                markers = ["phase=active", "layout-sample", "mount-ready"] + markers
                mount = next(row for row in text.splitlines() if "reality-assembling" in row)
                assert "state=0" in mount and "scene=0,key=true,hidden=false" in mount
                assert "stable=2 active=true key=true" in text
            assert text.count("reality-assembling") == 1
            times = [float(next(row for row in text.splitlines() if marker in row).split()[1])
                     for marker in markers]
            assert times == sorted(times), (phase, markers, times)
            print("F04 REALITY 3D", phase, dict(zip(markers, times)))
        if os.environ.get("ATLAS_NOHALL") == "true":
            marker = "DIAGNOSTIC-NO-3D" if phase == "after-direct" else "REAL-3D"
            assert marker in text, (phase, marker)
    if os.environ.get("ATLAS_NOHALL") == "true":
        print("F04 DIAGNOSTIC ONLY clean=3D direct=NO-3D atlas+suggestions cold=3")
    else:
        print("F04 ATLAS RELAUNCH PASS clean=atlas+suggestions direct=atlas+suggestions cold=3")
