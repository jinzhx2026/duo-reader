"""Sample only the audited simulator process, once per slow interval."""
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


def profile(stop):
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
    for stage, end in [("threshold-tap", "assembling"), ("assembled", "scene-ready"),
                       ("threshold-ready", "threshold-dismissed")]:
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
            if any(x[-1] == end for x in rows):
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
            start = time.time()
            result = subprocess.run(["sample", pid, "1", "20", "-file", str(dest)],
                                    capture_output=True, text=True, timeout=12)
            print("PROFILE", pid, stage, wall, start, time.time(), result.returncode,
                  result.stderr[:300], flush=True)
            if result.returncode:
                return
            graph = list(main_stack(dest.read_text(errors="replace")))
            print("MAIN", stage, len(graph), "\n" + "\n".join(graph[:90]), flush=True)
            break
        if stop.is_set():
            print("PROFILE stopped at", stage, flush=True)
            return
