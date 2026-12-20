"""Record only the isolated simulator test. Keep partial evidence on failure."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

VIDEO = Path("shelf/modes.mp4" if os.environ.get("RECORD_MODES") == "1" else "shelf/selection.mp4")


def run(command):
    VIDEO.parent.mkdir(exist_ok=True)
    with VIDEO.with_suffix(".log").open("w") as log:
        recorder = subprocess.Popen(
            ["xcrun", "simctl", "io", os.environ["DUO_UDID"], "recordVideo",
             *([] if os.environ.get("STANDARD_PHONE") == "1" else ["--display=1"]),
             "--codec=h264", str(VIDEO)], stdout=log, stderr=subprocess.STDOUT)
        try:
            print(f"Recording pid={recorder.pid} start={time.time()}", flush=True)
            time.sleep(1)
            if recorder.poll() is not None:
                print(VIDEO.with_suffix(".log").read_text(), flush=True)
            # Even a broken recorder must not suppress the original UI test.
            if os.environ.get("ENTRY_PROFILE") == "true":
                import threading
                from profile_entry import profile
                stop = threading.Event()
                worker = threading.Thread(target=profile, args=(stop, VIDEO.parent / "profile.json"), daemon=True)
                worker.start()
                try:
                    return subprocess.run(command).returncode
                finally:
                    stop.set()
                    worker.join(timeout=14)
            return subprocess.run(command).returncode
        finally:
            if recorder.poll() is None:
                recorder.send_signal(signal.SIGINT)
            try:
                recorder.wait(timeout=40)
            except subprocess.TimeoutExpired:
                recorder.kill()
                recorder.wait()
                raise
            print(f"Recording exit={recorder.returncode} end={time.time()}", flush=True)


def verify():
    import imageio_ffmpeg
    if VIDEO.stat().st_size < 20 * 1024:
        raise ValueError("missing or tiny simulator recording")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-xerror",
                    "-i", str(VIDEO), "-map", "0:v:0", "-f", "null", "-"], check=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--verify"]:
        verify()
    else:
        sys.exit(run(sys.argv[1:]))
