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
for report in Path.home().joinpath("Library/Logs/DiagnosticReports").glob("DuoReader*.ips"):
    if report.stat().st_mtime < (out / "displays.txt").stat().st_mtime:
        continue
    try:
        data = json.loads(report.read_text().split("\n", 1)[1])
        if str(data.get("pid")) not in pids or udid not in data.get("procPath", ""):
            continue
        reports.append({"pid": data["pid"], "signal": data.get("exception", {}).get("signal"),
                        "code": data.get("termination", {}).get("code"),
                        "namespace": data.get("termination", {}).get("namespace")})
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
        if os.environ.get("ATLAS_NOHALL") == "true":
            marker = "DIAGNOSTIC-NO-3D" if phase == "after-direct" else "REAL-3D"
            assert marker in text, (phase, marker)
    if os.environ.get("ATLAS_NOHALL") == "true":
        print("F04 DIAGNOSTIC ONLY clean=3D direct=NO-3D atlas+suggestions cold=3")
    else:
        print("F04 ATLAS RELAUNCH PASS clean=atlas+suggestions direct=atlas+suggestions cold=3")
