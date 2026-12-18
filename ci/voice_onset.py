"""Estimate a conservative start offset for the first buffer only. Never modify the source."""
import argparse
from array import array
import json
import math
from pathlib import Path
import subprocess
import sys

RATE = 44100
WINDOW = 220


def inspect_start(samples):
    if len(samples) < RATE // 10 or not all(math.isfinite(x) for x in samples):
        raise ValueError("Invalid samples")

    def first(db):
        limit = 10**(db/10)
        for i in range(0, len(samples)-WINDOW+1, WINDOW):
            if sum(v*v for v in samples[i:i+WINDOW]) > WINDOW*limit:
                return i
        raise ValueError("No audible signal")

    # Leave 100 ms before the earliest quiet frame. Never remove more than half a second.
    quiet = first(-75)
    onset = first(-45)
    offset = min(RATE//2, max(0, quiet-RATE//10))
    # Avoid opening at a discontinuity or skipping even a brief transient.
    if any(abs(x) > .001 for x in samples[:offset+1]):
        offset = 0
    return dict(offset_frames=offset, saved_seconds=offset/RATE,
                original_onset=onset/RATE, estimated_onset=(onset-offset)/RATE)


def read_clip(path):
    meta = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams",
                                                "-of","json",str(path)]))["streams"]
    if len(meta)!=1 or meta[0].get("channels")!=1 or int(meta[0].get("sample_rate",0))!=RATE:
        raise ValueError("Expected a mono 44.1 kHz source")
    samples = array("f",subprocess.check_output(["ffmpeg","-v","error","-xerror","-i",str(path),
                                               "-f","f32le","-"]))
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clips",nargs="+",type=Path)
    args = parser.parse_args()
    print(json.dumps({p.name:inspect_start(read_clip(p)) for p in args.clips},indent=2))
