"""Capture one unedited recording. Diagnostic failures never certify UI coverage."""
from pathlib import Path
import os
import re
import signal
import subprocess
import sys
import tempfile
import time

out = Path("citation-proof")
out.mkdir(exist_ok=True)
if os.environ.get("ATLAS_PAIR"):
    import atexit
    import json
    raw = tempfile.TemporaryFile(mode="w+")
    stream_gpu = subprocess.Popen([
        "/usr/bin/log", "stream", "--style", "ndjson", "--level", "info",
        "--predicate", 'process == "SimMetalHost"'
    ], stdout=raw)
    print("F04 pair", os.environ["ATLAS_PAIR"], "host stream start", time.time(), flush=True)

    @atexit.register
    def finish_gpu():
        early = stream_gpu.poll()
        if early is None:
            stream_gpu.send_signal(signal.SIGINT)
            try:
                stream_gpu.wait(timeout=6)
            except subprocess.TimeoutExpired:
                stream_gpu.kill()
                stream_gpu.wait()
        raw.seek(0)
        errors = []
        hosts = set()
        for line in raw:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            msg = row.get("eventMessage", "")
            pid = row.get("processID")
            if pid:
                hosts.add(str(pid))
            if re.search(r"GPU.*(?:error|fault|hang|timeout)|command buffer.*(?:fail|error)|MTLCommandBufferError|execution error|page fault", msg, re.I):
                errors.append([row.get("timestamp"), pid, msg[:360]])
        summary = dict(arm=os.environ["ATLAS_PAIR"], earlyExit=early, exitCode=stream_gpu.returncode,
                       hostPIDs=sorted(hosts), count=len(errors), first=errors[:3])
        print("F04 GPU host observations", summary, flush=True)
        (out / "gpu.json").write_text(json.dumps(dict(summary, events=errors[:100])))
        raw.close()

io = ["xcrun", "simctl", "io", os.environ["DUO_UDID"]]
displays = subprocess.check_output(io + ["enumerate"], stderr=subprocess.STDOUT, text=True)
(out / "displays.txt").write_text(displays)
print(displays, flush=True)


def record(label, path, options, command=None):
    log = out / (label + ".log")
    with log.open("w") as stream:
        process = subprocess.Popen(io + ["recordVideo", *options, "--codec=h264", str(path)],
                                   stdout=stream, stderr=subprocess.STDOUT,
                                   env={**os.environ, "NSUnbufferedIO": "YES"})
        start = time.monotonic()
        try:
            if command:
                # Only the interval with a running encoder is video time. Keep
                # startup latency separately and never start XCTest before ready.
                while "Recording started" not in log.read_text(errors="replace"):
                    if process.poll() is not None or time.monotonic() - start > 30:
                        raise RuntimeError("Recorder did not signal start")
                    time.sleep(0.1)
                began = time.monotonic()
                print(f"F04 recorder startup={began - start:.3f}s", flush=True)
                start = began
            else:
                time.sleep(2)
            ready = process.poll() is None
            if command:
                result = subprocess.run(command)
                if result.returncode == 0 and os.environ.get("STALE_CITATION") == "true":
                    # End on the visible progress check, not a static simulator
                    # home screen during XCTest teardown. Keep the whole take.
                    subprocess.run(["xcrun", "simctl", "launch", os.environ["DUO_UDID"],
                                    "com.jin.duoreader", "-storeProbe", "-f04After"], check=True)
                    time.sleep(1)
            else:
                result = None
        finally:
            elapsed = time.monotonic() - start
            alive = process.poll() is None
            if alive:
                process.send_signal(signal.SIGINT)
            try:
                status = process.wait(timeout=45)
            except subprocess.TimeoutExpired:
                process.kill()
                status = process.wait()
            report = (f"{label} pid={process.pid} options={options} "
                      f"alive_at_stop={alive} exit={status} seconds={elapsed:.2f}")
            (out / (label + ".status")).write_text(report + "\n")
            print(report, log.read_text(errors="replace"), flush=True)
    if result:
        if not ready or not alive or status != 0 or path.stat().st_size < 20480:
            raise RuntimeError("No complete citation video")
        return elapsed, result


options = []
if os.environ["EXPECTED_MODEL"] == "iPhone19,4":
    # Reproduce the ambiguous default on an idle screen, before any UI actions.
    with tempfile.TemporaryDirectory() as folder:
        record("default-probe", Path(folder) / "default.mp4", [])
    ids = re.findall(r"\((\d+)\) LCD:", displays)
    if len(ids) != 1:
        raise RuntimeError("Cannot identify Duo LCD from simctl mapping")
    options = ["--display=" + ids[0]]

movie = out / "continuous.mp4"
duration, test_result = record("record", movie, options, sys.argv[1:])
# Check the source asset, without transcoding or modifying the uploaded file.
subprocess.run(["xcrun", "swift", "-", str(movie), str(duration)], input=r'''
import Foundation
import AVFoundation
let video = AVURLAsset(url: URL(fileURLWithPath: CommandLine.arguments[1]))
let seconds = video.duration.seconds
let expected = Double(CommandLine.arguments[2])!
FileHandle.standardError.write(Data("F04 video expected=\(expected) actual=\(seconds)\n".utf8))
guard let track = video.tracks(withMediaType: .video).first, seconds.isFinite,
      seconds >= expected - 4, seconds <= expected + 8 else { fatalError("incomplete recording") }
print("F04 continuous seconds=\(seconds) size=\(track.naturalSize)")
''', text=True, check=True)

test_result.check_returncode()
