"""Wall-clock cap for a manually approved free CircleCI job; no child secrets printed."""
import os
import signal
import subprocess
import sys


def main():
    if len(sys.argv) < 3 or not sys.argv[1].isdigit() or not (1 <= int(sys.argv[1]) <= 1800):
        return 2
    proc = subprocess.Popen(sys.argv[2:], start_new_session=True)
    try:
        return proc.wait(timeout=int(sys.argv[1]))
    except subprocess.TimeoutExpired:
        print("NATIVE WALL CLOCK CAP REACHED", flush=True)
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        return 124


if __name__ == "__main__":
    raise SystemExit(main())
