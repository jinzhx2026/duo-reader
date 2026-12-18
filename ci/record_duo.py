"""Two uninterrupted, independent simulator originals. Never synthesize missing frames."""
import csv
import itertools
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

OUT = Path("shelf")
# simctl permits one recorder per device. XCTest captures display 1 for
# the entire lifetime of each case while simctl owns display 3.
DISPLAYS = {"inner": "3"}
CASES = {"testBaseline": "baseline", "testUnclocked": "unclocked",
         "testLiterature": "mist", "testNight": "night", "testRelief": "hills", "testRiver": "river"}
PAIR = os.getenv("AISLE_PAIR") == "1"
if PAIR:
    CASES = {"testStaticPages": "static", "testCleanLamp": "clean"}
VOICE = os.getenv("VOICE_PROOF") == "1"
if VOICE:
    CASES = {"testTempoSamples": "voice"}
DESK = os.getenv("DESK_PROOF") == "1"
if DESK:
    CASES = {"testReaderServiceDesk": "desk"}
IMPORT = os.getenv("IMPORT_PROOF") == "1"
if IMPORT:
    CASES = {"testListenImportedBook": "import"}
EVENT = re.compile(r"DUO_EVENT\s+(\S+)\s+(\S+)\s+([0-9]+\.[0-9]+)")
FRAME = re.compile(r"\bn:\s*(\d+) pts:\s*(-?\d+) pts_time:(\S+).*checksum:([0-9A-F]+).*mean:\[(\d+)\] stdev:\[([\d.]+)\]")


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + "\n")


def record(command):
    OUT.mkdir(exist_ok=True)
    shutil.copyfile("shots/displays.txt", OUT / "displays.txt")
    print((OUT / "displays.txt").read_text(), flush=True)
    base = ["xcrun", "simctl", "io", os.environ["DUO_UDID"], "recordVideo"]
    processes, clocks, events = {}, {}, []
    try:
        for screen, display in DISPLAYS.items():
            with (OUT / (screen + ".log")).open("w") as log:
                clocks[screen] = dict(display=display, launch=time.time())
                processes[screen] = subprocess.Popen(
                    [*base, "--display=" + display, "--codec=h264", str(OUT / (screen + ".mp4"))],
                    stdout=log, stderr=subprocess.STDOUT)
        time.sleep(2)
        for screen, proc in processes.items():
            if proc.poll() is not None:
                print((OUT / (screen + ".log")).read_text())
                raise RuntimeError(screen + " recorder exited before the test")
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, errors="replace") as test:
            for line in test.stdout:
                print(line, end="", flush=True)
                match = EVENT.search(line)
                if match:
                    book, action, stamp = match.groups()
                    events.append(dict(book=book, action=action, utc=float(stamp)))
        time.sleep(1)
        return test.returncode
    finally:
        for screen, proc in processes.items():
            clocks[screen]["stop"] = time.time()
            clocks[screen]["early"] = proc.poll() is not None
            if not clocks[screen]["early"]:
                proc.send_signal(signal.SIGINT)
        for screen, proc in processes.items():
            try:
                proc.wait(timeout=75)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            clocks[screen]["exit"] = proc.returncode
        write("clocks.json", clocks)
        write("events.json", events)


def inspect(ffmpeg, screen):
    # Inspect decoder output before any frame-rate conversion. Include black
    # frames and repeated images. PTS, not frame index, measures elapsed time.
    # Only the discarded null sink gets synthetic ticks to avoid muxer warnings.
    # showinfo reads the original timestamps, no file is rewritten.
    cmd = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "info", "-xerror",
           "-nostats", "-filter_threads", "1", "-fflags", "+igndts", "-copyts", "-i", str(OUT / (screen + ".mp4")), "-map", "0:v:0",
           "-vf", "scale=96:128,format=gray,showinfo,setpts=N/TB", "-fps_mode", "passthrough",
           "-f", "null", "-"]
    frames, problems = [], []
    with subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True, errors="replace") as proc:
        for line in proc.stderr:
            match = FRAME.search(line)
            if "pts_time:" in line and "showinfo" in line and not match:
                problems.append("missing PTS or unparsed frame metadata")
            if match:
                n, pts, stamp, fingerprint, mean, deviation = match.groups()
                if int(n) != (frames[-1][0] + 1 if frames else 0):
                    problems.append("frame sequence at " + n)
                if frames and int(pts) < frames[-1][1]:
                    problems.append("decreasing PTS at " + n)
                frames.append((int(n), int(pts), float(stamp), fingerprint, int(mean), float(deviation)))
            elif "showinfo" not in line and "frame=" not in line:
                print(line.rstrip())
    if proc.returncode:
        problems.append("decode error")
    with (OUT / (screen + ".csv")).open("w") as file:
        rows = csv.writer(file)
        rows.writerow(("frame", "pts", "seconds", "checksum", "mean", "stdev"))
        rows.writerows(frames)
    if len({f[3] for f in frames if f[4] > 3 and f[5] > 5}) < 8:
        problems.append("missing or static visible content")
    return dict(equal_pts=sum(a[1] == b[1] for a,b in zip(frames, frames[1:])), frames=len(frames), first=frames[0][2] if frames else None,
                last=frames[-1][2] if frames else None, issues=problems)


def keep_recordings():
    import plistlib
    plans = list(Path("build/Build/Products").glob("*.xctestrun"))
    if len(plans) != 1:
        raise RuntimeError("Expected one build-for-testing plan: " + str(plans))
    plan = plistlib.loads(plans[0].read_bytes())
    targets = [target for config in plan.get("TestConfigurations", [])
               for target in config["TestTargets"]]
    if not targets:
        targets = [v for k, v in plan.items() if not k.startswith("__") and isinstance(v, dict)]
    if not targets:
        raise RuntimeError("No UI test target")
    for target in targets:
        target["SystemAttachmentLifetime"] = "keepAlways"
        target["PreferredScreenCaptureFormat"] = "screenRecording"
    plans[0].write_bytes(plistlib.dumps(plan))


def verify_handover(trace, events, books):
    """Check the layout actually shown between the API event and resize.

    A missing intermediate sample can be a synchronous resize. Report it
    without claiming the asynchronous path passed.
    """
    report = {}
    for book in books:
        result = report[book] = dict(issues=[], observed=False)
        actions = {e["action"]: e["utc"] for e in events if e["book"] == book}
        if "close" not in actions or "closed" not in actions:
            result["issues"].append("missing closure markers")
            continue
        rows = [r for r in trace if r[1] == book and r[2] == "closed"
                and actions["close"] <= float(r[0]) <= actions["closed"]]
        # Use the measured fully open bounds, not hard-coded simulator sizes.
        opened = [r for r in trace if r[1] == book and r[2] == "open"
                  and r[6] == "true" and float(r[0]) < actions["close"]]
        if not opened or not rows:
            result["issues"].append("missing open or closed window samples")
            continue
        size = opened[-1][4]
        prior = list(itertools.takewhile(lambda r: r[4] == size, rows))
        result["observed"] = bool(prior)
        if len(prior) == len(rows) or rows[-1][6] != "false":
            result["issues"].append("missing return to single cover")
            continue
        if prior:
            result["inner_after_close_seconds"] = round(float(rows[len(prior)][0]) - float(prior[0][0]), 4)
            expected = "false" if book == "baseline" else "true"
            if any(r[6] != expected for r in prior):
                result["issues"].append("unexpected leaf layout before resize")
    return report


def verify():
    import imageio_ffmpeg
    clocks = json.loads((OUT / "clocks.json").read_text())
    events = json.loads((OUT / "events.json").read_text())
    evidence = {}
    for screen in DISPLAYS:
        result = inspect(imageio_ffmpeg.get_ffmpeg_exe(), screen)
        clock = clocks[screen]
        if clock["early"] or clock["exit"] != 0:
            result["issues"].append("recorder stopped abnormally")
        evidence[screen] = result
    raw = Path("aisle-attachments")
    manifest = raw / "manifest.json"
    kept = {}
    for case in json.loads(manifest.read_text()) if manifest.exists() else []:
        test = case["testIdentifier"].split("/")[-1].split("(")[0]
        if test not in CASES:
            continue
        for item in case["attachments"]:
            if not item["exportedFileName"].endswith(".mp4"):
                continue
            key = CASES[test]
            screen = "cover-" + key
            shutil.copyfile(raw / item["exportedFileName"], OUT / (screen + ".mp4"))
            kept[key] = item["timestamp"]
            evidence[screen] = inspect(imageio_ffmpeg.get_ffmpeg_exe(), screen)
    write("cover-starts.json", kept)
    for key in CASES.values():
        if key not in kept:
            evidence["cover-" + key] = dict(issues=["No XCTest video"])
    expected = "enter portrait rotate landscape restore upright fold folded half next previous unfold unfolded open hold close returned closed leave back".split()
    if PAIR:
        cycle = "fold half unfold hold close returned closed".split()
    if VOICE:
        expected = "catalog choice samples calm brisk natural fold unfold hold close closed done".split()
    if DESK:
        expected = "library paper lightsChanged voice reader lightsRestored flow original lamp fold unfold hold close closed studioStart studioPause studioResume studioEnd paragraph mandarinEnd parallelOpen parallelClose englishEnd parallelDone harbor harborReturn autoPage singleAgain harborEnd".split()
    if IMPORT:
        expected = "library open select text speaking pause resume next chooseTXT english fold return compare system reference done".split()
    for book in CASES.values():
        if PAIR:
            expected = ["ready"] + cycle * 3
            if book == "clean":
                expected += ["catalog", "voice", "synthReady", "play", "speaking", "paused"] + cycle + ["resume", "advanced", "finished", "replay", "stopped"]
            expected += ["done"]
        run = [e for e in events if e["book"] == book]
        if [e["action"] for e in run] != expected or any(
                b["utc"] < a["utc"] for a, b in zip(run, run[1:])):
            evidence[book] = dict(issues=["missing or unordered operation markers"])
        elif any(run[i + 1]["utc"] - run[i]["utc"] < 3
                 for i, action in enumerate(expected) if action == "hold"):
            evidence[book] = dict(issues=["insufficient open dwell"])
    trace_file = OUT / "lamp-trace.tsv"
    if VOICE:
        from voice_samples import audit
        evidence["samples"] = audit(OUT / "lamp-proof", imageio_ffmpeg.get_ffmpeg_exe())
    elif PAIR or DESK or IMPORT:
        print("Uninstrumented pair: use original recordings and action order")
    elif trace_file.exists():
        with trace_file.open() as stream:
            trace = [row for row in csv.reader(stream, delimiter="\t") if len(row) == 8]
        handover = verify_handover(trace, events, CASES.values())
        write("lamp-handover.json", handover)
        for book, result in handover.items():
            if not result["observed"]:
                print("No asynchronous close interval observed:", book)
            if result["issues"]:
                evidence["window-" + book] = result
    else:
        evidence["windows"] = dict(issues=["missing lamp-trace.tsv"])
    write("audit.json", evidence)
    print("DUO COVERAGE", str(evidence)[:1200])
    if any(item["issues"] for item in evidence.values()):
        sys.exit("Recording needs review. Preserve both originals.")
    print("Decode and markers passed. Visual acceptance still requires playback.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--prepare"]:
        keep_recordings()
    elif sys.argv[1:] == ["--verify"]:
        verify()
    else:
        sys.exit(record(sys.argv[1:]))
