"""Sample only the audited simulator process, once per slow interval."""
import json
import re
import os
from pathlib import Path
import subprocess
import time


def main_stack(report):
    active = False
    for line in report.splitlines():
        if "Thread_" in line:
            if active:
                return
            active = "com.apple.main-thread" in line or "main thread" in line.lower()
        if active:
            yield line[:230]


WINDOWS = {"threshold-tap": "assembling", "assembled": "scene-ready",
           "threshold-ready": "threshold-dismissed"}


def profile(stop, report_path=None):
    report = {stage: {"status": "not-collected"} for stage in WINDOWS}
    try:
        collect(stop, report)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        report["error"] = str(exc)
    finally:
        print("PROFILE report", json.dumps(report), flush=True)
        if report_path is not None:
            report_path.write_text(json.dumps(report, indent=2))
    return report


def collect(stop, report):
    root = None
    started = time.time()
    status = "container unavailable"
    deadline = time.monotonic() + 180
    timeouts = 0
    while not stop.wait(0.5):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            print("PROFILE discovery deadline:", status, flush=True)
            return
        try:
            result = subprocess.run(["xcrun", "simctl", "get_app_container",
                                     os.environ["DUO_UDID"], "com.jin.duoreader", "data"],
                                    capture_output=True, text=True, timeout=min(10, remaining))
        except subprocess.TimeoutExpired:
            timeouts += 1
            print("PROFILE container timeout", timeouts, flush=True)
            if timeouts >= 3:
                return
            continue
        if stop.is_set():
            return
        if result.returncode == 0 and result.stdout.strip():
            root = Path(result.stdout.strip()) / "tmp/shelf-events.tsv"
            try:
                fresh = root.stat().st_mtime >= started
                if fresh and any(line.endswith("\tthreshold-tap") for line in root.read_text().splitlines()):
                    print("PROFILE source found", time.time(), flush=True)
                    break
            except FileNotFoundError:
                pass  # Installation may replace the container during discovery.
            status = "no fresh threshold-tap"
    else:
        print("PROFILE stopped:", status, flush=True)
        return
    pid = None
    for stage, end in WINDOWS.items():
        item = report[stage]
        while not stop.wait(0.08):
            if not root.exists():
                continue
            rows = [x.split("\t") for x in root.read_text().splitlines()]
            matches = [x for x in rows if len(x) == 4 and x[3] == stage]
            if not matches:
                continue
            proc, _, wall, _ = matches[-1]
            if not proc.isdecimal() or (pid and proc != pid):
                print("PROFILE invalid or changed PID", flush=True)
                return
            item.update(pid=proc, event=float(wall), status="target-unavailable")
            if any(x[-1] == end for x in rows):
                item["status"] = "missed"
                print("Missed profile", stage, flush=True)
                break
            exe = subprocess.run(["ps", "-p", proc, "-o", "comm="], capture_output=True,
                                 text=True, timeout=3).stdout.strip()
            if not exe.endswith("/DuoReader.app/DuoReader") and exe != "DuoReader":
                print("Profile target unavailable", stage, flush=True)
                return
            if stop.is_set():
                return
            pid = proc
            dest = Path("shelf") / ("stack-" + stage + ".txt")
            item.update(start=time.time(), status="sample-error")
            try:
                result = subprocess.run(["sample", pid, "1", "20", "-file", str(dest)],
                                        capture_output=True, text=True, timeout=12)
            except subprocess.TimeoutExpired as exc:
                item.update(status="timeout", error=str(exc), stderr=str(exc.stderr or "")[:300])
                return
            finally:
                item["finish"] = time.time()
            item.update(code=result.returncode, stderr=result.stderr[:300])
            if result.returncode:
                return
            item["status"] = "missing-file"
            graph = list(main_stack(dest.read_text(errors="replace")))
            item["status"] = "captured" if has_frames(graph) else "no-main-frames"
            print("MAIN", stage, len(graph), "\n" + "\n".join(graph[:90]), flush=True)
            break
        if stop.is_set():
            print("PROFILE stopped at", stage, flush=True)
            return


def has_frames(graph):
    return any(re.search(r"\b\d+\s+\S.*\(in .+\)", line) for line in graph[1:])


def validate(folder):
    for name in ("profile.json", "timed-events.tsv"):
        if not (folder / name).is_file():
            print("Profile validation missing", name)
            return False
    report = json.loads((folder / "profile.json").read_text())
    rows = [line.split("\t") for line in (folder / "timed-events.tsv").read_text().splitlines()]
    passed = True
    for stage, end in WINDOWS.items():
        item = report.get(stage, {})
        status = item.get("status", "missing")
        if status == "captured":
            pid = item["pid"]
            starts = [float(r[2]) for r in rows if r[3] == stage]
            ends = [float(r[2]) for r in rows if r[3] == end]
            path = folder / ("stack-" + stage + ".txt")
            if {r[0] for r in rows} != {pid} or starts != [item["event"]] or len(ends) != 1:
                status = "trace-mismatch"
            elif not starts[0] <= item["start"] < item["finish"] <= ends[0]:
                status = "window-unconfirmed"
            elif not path.is_file():
                status = "missing-file"
            else:
                raw = path.read_text(errors="replace")
                if not re.search(r"(?m)^Process:\s+DuoReader\s+\[" + re.escape(pid) + r"\]", raw):
                    status = "process-mismatch"
                elif not has_frames(list(main_stack(raw))):
                    status = "no-main-frames"
        print("Profile validation", stage, status)
        passed &= status == "captured"
    return passed and "error" not in report


if __name__ == "__main__":
    raise SystemExit(0 if validate(Path("shelf")) else 1)
