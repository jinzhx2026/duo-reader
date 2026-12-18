"""Build a randomized A/B listening copy and a separate answer key. Keep source timing."""
import argparse
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import wave
from array import array

from voice_onset import RATE, read_clip


def measure(path):
    result = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af",
                             "loudnorm=print_format=json", "-f", "null", "-"],
                            capture_output=True, text=True, check=True)
    data = json.loads(result.stderr[result.stderr.rindex("{"):result.stderr.rindex("}")+1])
    loudness, peak = float(data["input_i"]), float(data["input_tp"])
    if not all(map(math.isfinite, (loudness, peak))):
        raise ValueError("Non-finite loudness or peak")
    return loudness, peak


def mix(pairs, output, seed):
    levels = {path: measure(path) for pair in pairs for path in pair}
    # Only measure with loudnorm. Apply one constant gain per recording,
    # lowering the common target if any estimated true peak would exceed -2 dBTP.
    target = min([-23.] + [level-peak-2 for level, peak in levels.values()])
    rng = random.Random(seed)
    key = []
    with wave.open(str(output), "wb") as audio:
        audio.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        for index, pair in enumerate(pairs):
            for position, path in enumerate(rng.sample(pair, 2)):
                if index or position:
                    audio.writeframes(bytes(2 * (RATE//2 if position else RATE)))
                gain = target - levels[path][0]
                clip = read_clip(path)
                scale = 32767 * 10**(gain/20)
                pcm = array("h", (round(x*scale) for x in clip))
                if sys.byteorder != "little":
                    pcm.byteswap()
                key.append(dict(pair=index+1, side="AB"[position], source=path.name,
                                start=audio.getnframes()/RATE, samples=len(pcm), gain_db=gain))
                audio.writeframes(pcm.tobytes())
    return dict(target_lufs=target, clips=key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("clips", type=Path, nargs="+", help="Consecutive matched pairs of WAVs")
    parser.add_argument("--seed", type=int, help="Replay an ordering")
    args = parser.parse_args()
    keyfile = args.output.with_suffix(".key.json")
    if len(args.clips)%2 or args.output.suffix.lower() != ".wav":
        parser.error("Expected WAV output and complete pairs")
    if args.output.exists() or keyfile.exists():
        parser.error("Choose a new output name")
    key = mix(list(zip(args.clips[::2], args.clips[1::2])), args.output, args.seed)
    keyfile.write_text(json.dumps(key, indent=2))
