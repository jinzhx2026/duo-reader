"""Duo checkpoints test rendering, not gesture latency."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

from PIL import Image, ImageChops, ImageStat

APP = "com.jin.duoreader"
SHOTS = Path("shots")
READER = ["-nosplash", "-reader"]
SCENES = {
    "entrance": (["-entrance"], [0, .25, .55, .75, .95, 1.30, 1.87, 2.25]),
    "retrieve": (["-nosplash", "-retrievedemo"], [0, .2, .38, .56, .75, .9, 1.05, 1.2]),
    "open": (["-nosplash", "-openbook"], [.1, .4, .55, .66, .77, 1, 1.4, 1.7]),
    "flip": (READER + ["-flip"], [0, .25, .55, .8, 1.05, 1.4, 1.7, 2.3, 2.8, 3.35, 3.7]),
    "shelfdemo": (["-nosplash", "-shelfdemo"], [0, 1, 2, 3, 4, 5, 6, 7, 8]),
}
BASELINES = {
    "shelf-outer": ["-nosplash"],
    "reader-outer": READER,
    "dock-collapsed": READER + ["-dockcollapsed"],
    # Layout probes on display 1, never inner-display evidence.
    "innerprobe-reader": READER + ["-innerprobe"],
    "innerprobe-shelf": ["-nosplash", "-innerprobe"],
    "innerprobeflat-shelf": ["-nosplash", "-innerprobeflat"],
    "wideprobe-shelf": ["-nosplash", "-wideprobe"],
}


def sim(*args, check=True):
    return subprocess.run(["xcrun", "simctl", *args], check=check, text=True,
                          stdout=subprocess.PIPE, timeout=90).stdout.strip()


def image_info(path):
    with Image.open(path) as im:
        im.load()
        if im.format != "PNG" or min(im.size) < 320:
            raise ValueError(f"{path}: invalid screenshot dimensions or format")
        small = im.convert("L").resize((128, 128))
        # A sleeping or booting display can contain a bright system glyph
        # (#87 entrance-1, mean 0.49 / 255) yet have no rendered app content.
        stats = ImageStat.Stat(small)
        if stats.stddev[0] < 2 or stats.mean[0] < 2:
            raise ValueError(f"{path}: black or uniform frame")
        return im.size, small


def verify_sequence(paths):
    images = [image_info(path) for path in paths]
    if len({size for size, _ in images}) != 1:
        raise ValueError("unexpected display size change")
    # Ignore the status area and allow intentional holds and return to start.
    distinct = []
    for _, im in images:
        region = im.crop((8, 12, 120, 116))
        if all(ImageStat.Stat(ImageChops.difference(region, old)).mean[0] > .4
               for old in distinct):
            distinct.append(region)
    if len(distinct) < 3:
        raise ValueError(f"{paths[0]}: insufficient visual changes")
    return len(distinct)


def capture(udid, name, flags, times):
    tmp = Path(sim("get_app_container", udid, APP, "data")) / "tmp"
    request, ready = tmp / "sample-time", tmp / "sample-ready"
    for item in (request, ready):
        item.unlink(missing_ok=True)
    args = flags + (["-sampleClock"] if times else [])
    paths = []
    print(f"Capturing {name} {args}", flush=True)
    sim("launch", udid, APP, *args)
    try:
        time.sleep(6 if times else 9)
        for i, t in enumerate(times or [None], 1):
            if t is not None:
                stage = tmp / "sample-next"
                stage.write_text(str(t))
                stage.replace(request)
                deadline = time.monotonic() + 20
                while not ready.exists() or ready.read_text() != str(t):
                    if time.monotonic() >= deadline:
                        raise TimeoutError(f"{name}: no acknowledgement at {t}s")
                    time.sleep(.1)
            path = SHOTS / (f"{name}-{i}.png" if times else f"{name}.png")
            sim("io", udid, "screenshot", "--display=1", str(path))
            paths.append(path)
            with (SHOTS / f"{name}.jsonl").open("a") as log:
                log.write(json.dumps(dict(file=path.name, sha=os.getenv("GITHUB_SHA"),
                                          display=1, args=args, seconds=t)) + "\n")
        if times:
            print(f"{name}: {verify_sequence(paths)} visually distinct samples")
        else:
            image_info(paths[0])
    finally:
        sim("terminate", udid, APP, check=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["entrance", "baselines", "motion"])
    stage = parser.parse_args().stage
    udid = os.environ["DUO_UDID"]
    SHOTS.mkdir(exist_ok=True)
    if stage == "baselines":
        for name, flags in BASELINES.items():
            capture(udid, name, flags, [])
    else:
        for name, (flags, times) in SCENES.items():
            if (stage == "entrance") == (name == "entrance"):
                capture(udid, name, flags, times)


if __name__ == "__main__":
    main()
