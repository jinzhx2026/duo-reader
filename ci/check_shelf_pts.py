"""Audit presentation timestamps of an unmodified simctl movie. No video output."""
import argparse
import json
from pathlib import Path
import subprocess
from fractions import Fraction


def audit(movie):
    probe = subprocess.run([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames",
        "-show_entries", "frame=pts,best_effort_timestamp:stream=time_base,nb_frames",
        "-of", "json", str(movie.resolve())
    ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if probe.stderr:
        raise ValueError(probe.stderr.decode(errors="replace")[:500])
    data = json.loads(probe.stdout)
    stream = data["streams"][0]
    frames = data["frames"]
    if len(frames) < 2 or int(stream.get("nb_frames", len(frames))) != len(frames):
        raise ValueError("missing or incomplete frame stream")
    tick = Fraction(stream["time_base"])
    # Missing actual timestamps invalidate the audit. Never synthesize from frame index.
    pts = [int(f["pts"]) for f in frames]
    gaps = [b - a for a, b in zip(pts, pts[1:])]
    anomalies = [(i, float(tick * pts[i]), float(tick * pts[i+1]))
                 for i, delta in enumerate(gaps) if delta <= 0]
    print(movie, len(pts), "frames, PTS seconds", float(pts[0]*tick), float(pts[-1]*tick))
    print("non-increasing PTS", len(anomalies), anomalies[:10])
    print("decoder estimates differing from PTS",
          sum(f.get("best_effort_timestamp") != f["pts"] for f in frames))
    # Variable frame rate on static screens can legitimately produce long gaps.
    print("longest gaps (start, seconds)", [(float(pts[i]*tick), float(gaps[i]*tick))
          for i in sorted(range(len(gaps)), key=gaps.__getitem__, reverse=True)[:4]])
    return not anomalies


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movies", type=Path, nargs="+")
    results = [audit(path) for path in parser.parse_args().movies]
    raise SystemExit(0 if all(results) else 1)
