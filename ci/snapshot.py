"""Duo checkpoints test rendering, not gesture latency."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

from PIL import Image, ImageChops, ImageStat

APP = "com.jin.duoreader"
SHOTS = Path("shots")
READER = ["-nosplash", "-reader"]
SCENES = {
    "entrance": (["-entrance"], [0, .32, .58, .90, 1.28, 1.65, 2.02, 2.36, 2.68, 3.05]),
    "orbit": (["-orbit"], [0, .6, 1.2, 1.8]),
    "flip": (READER + ["-flip"], [0, .25, .55, .8, 1.05, 1.4, 1.7, 2.3, 2.8, 3.35, 3.7]),
    "open": (["-nosplash", "-openbook"], [.1, .4, .55, .66, .77, 1, 1.4, 1.7]),
    "shelfdemo": (["-nosplash", "-shelfdemo"], [0, .5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5.5, 6.5, 7, 8]),
    "retrieve": (["-nosplash", "-retrievedemo"],
                 [0, .32, .69, 1.1, 1.45, 1.63, 1.8, 1.97, 2.1, 2.28, 2.49, 2.65,
                  3.14, 3.36, 3.49, 3.66, 3.83, 4.01, 4.77, 5.46]),
    "control": (["-nosplash", "-retrievedemo", "-unlitWell"], [1.45, 1.8, 1.97, 3.49, 4.01]),
}
BASELINES = {
    "launch-artwork": [],
    "reader-outer": READER,
    "reader-tools": READER + ["-showcontrols"],
    "shelf-outer": ["-nosplash"],
    # Layout probes on display 1, never inner-display evidence.
    "innerprobe-reader": READER + ["-innerprobe"],
    "innerprobe-shelf": ["-nosplash", "-innerprobe"],
    "innerprobeflat-shelf": ["-nosplash", "-innerprobeflat"],
    "wideprobe-shelf": ["-nosplash", "-wideprobe"],
}


def sim(*args, check=True, timeout=90):
    return subprocess.run(["xcrun", "simctl", *args], check=check, text=True,
                          stdout=subprocess.PIPE, timeout=timeout).stdout.strip()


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


def verify_library(path, name=None):
    # A floating search bar and cards can mask a wholly unrendered RealityView.
    # Ignore them and require actual content in the middle of every frame.
    _, small = image_info(path)
    # The inner geometry probe is rotated 90 degrees. Both flat probes
    # occupy a centred 466 x 328 pt window on the cover, with the search
    # field and category bar inside the normal portrait sampling area.
    if name == "innerprobe-shelf":
        area = (44, 12, 84, 116)
    elif name in ("innerprobeflat-shelf", "wideprobe-shelf"):
        area = (12, 48, 116, 57)
    else:
        area = (8, 32, 120, 91)
    stats = ImageStat.Stat(small.crop(area))
    if stats.mean[0] < 3 or stats.stddev[0] < 3:
        raise ValueError(f"{path}: empty archive behind controls")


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


def verify_flip(paths):
    # The bundled test opens page 3, holds page 4, then returns to page 3.
    # A moving shadow or a successful landing on only one leg is insufficient.
    times = SCENES["flip"][1]
    if len(paths) != len(times):
        raise ValueError("incomplete page turn sequence")
    hold = times.index(1.7)
    outward = verify_sequence(paths[:hold+1])
    returning = verify_sequence(paths[hold:])
    # Measure the text block, excluding the folio, dot, header and system edges.
    first, middle, last = (image_info(paths[i])[1].crop((5, 10, 123, 70)) for i in (0, hold, -1))

    def change(image):
        return ImageStat.Stat(ImageChops.difference(first, image)).mean[0]

    moved, residual = change(middle), change(last)
    if moved < 2 or ImageStat.Stat(middle).stddev[0] < 4:
        raise ValueError(f"missing destination text or unchanged page: {moved:.2f}")
    if residual > 1:
        raise ValueError(f"return did not restore original page: {residual:.2f}")
    print(f"flip: outgoing={outward} return={returning} text delta={moved:.2f} residual={residual:.2f}")
    return verify_sequence(paths)


def verify_instruments(paths):
    # The dial is only a hairline at device scale. Evaluate the annulus in the
    # original pixels, excluding the status area, button, and centre sparks.
    for path in paths:
        image_info(path)
    distinct = []
    for path in paths:
        with Image.open(path) as image:
            w, h = image.size
            band = image.convert("L").crop((int(.08*w), int(.08*h), int(.92*w), int(.245*h)))
        if all(sum(ImageChops.difference(band, old).histogram()[24:]) > 128 for old in distinct):
            distinct.append(band)
    if len(distinct) < 3:
        raise ValueError("Orbital dial is static or obscured")
    return len(distinct)


def screenshot(udid, path):
    # The scene stays at the requested time. Retry only the transport, never
    # replace a rendered black frame with a later, more favourable one.
    for attempt in range(2):
        try:
            sim("io", udid, "screenshot", "--display=1", str(path), timeout=75)
            return
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            if attempt:
                raise
            print(f"Retrying simctl for {path.name}", flush=True)
            path.unlink(missing_ok=True)
            time.sleep(1)


def sample_confirmed(clock, scene, t):
    if not clock.exists() or clock.read_text() != str(t):
        return False
    if scene is None:
        return True
    try:
        return float(scene.read_text()) == t
    except (FileNotFoundError, ValueError):
        return False


def require_foreground(request, ready, t, path):
    # A valid scene tick can precede an app exit. SpringBoard passes the
    # contrast check, so ask the paused app again *after* the PNG exists.
    token = f"foreground:{t}"
    stage = request.with_name("sample-next")
    stage.write_text(token)
    stage.replace(request)
    deadline = time.monotonic() + 12
    while True:
        seen = ready.read_text() if ready.exists() else "pending"
        if seen == token:
            return
        if seen == f"inactive:{t}":
            raise ValueError(f"{path}: app inactive after capture at {t}s")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"{path}: no foreground reply after capture at {t}s (reply={seen})")
        time.sleep(.1)


def capture(udid, name, flags, times):
    tmp = Path(sim("get_app_container", udid, APP, "data")) / "tmp"
    request, ready = tmp / "sample-time", tmp / "sample-ready"
    marker = tmp / "scene-ready"
    scene = marker if name in ("retrieve", "control", "shelfdemo") else None
    library = scene is not None or name == "shelf-outer" or name.endswith("-shelf")
    state = tmp / "leaf-state"
    installed = tmp / "archive-ready"
    light = tmp / "archive-light"
    for item in (request, ready, marker, state, installed, light):
        item.unlink(missing_ok=True)
    args = flags + (["-sampleClock"] if times else [])
    paths = []
    print(f"Capturing {name} {args}", flush=True)
    sim("launch", "--terminate-running-process", udid, APP, *args)
    try:
        time.sleep(6 if times else 9)
        if library:
            deadline = time.monotonic() + 45
            while not installed.exists() and time.monotonic() < deadline:
                time.sleep(.1)
            if not installed.exists():
                raise TimeoutError(f"{name}: library not assembled")
            report = light.read_text() if light.exists() else "missing lighting report"
            print("Library lighting:", report, flush=True)
            (SHOTS / f"{name}-light.txt").write_text(report)
            # The assembly event precedes the first GPU render transaction.
            time.sleep(1.5)
        if name == "flip":
            deadline = time.monotonic() + 45
            while not state.exists() and time.monotonic() < deadline:
                time.sleep(.2)
            message = state.read_text() if state.exists() else "no paper preparation report"
            print("Paper renderer:", message, flush=True)
            (SHOTS / "leaf-state.txt").write_text(message)
            if not message.startswith("ready=true count=2 "):
                raise ValueError(f"expected both scripted single-page faces: {message}")
        for i, t in enumerate(times or [None], 1):
            if t is not None:
                stage = tmp / "sample-next"
                stage.write_text(str(t))
                stage.replace(request)
                deadline = time.monotonic() + 45
                while not sample_confirmed(ready, scene, t):
                    if time.monotonic() >= deadline:
                        seen = ready.read_text() if ready.exists() else "pending"
                        view = marker.read_text() if marker.exists() else "pending"
                        raise TimeoutError(f"{name}: {t}s not ready (clock={seen}, scene={view})")
                    time.sleep(.1)
            path = SHOTS / (f"{name}-{i}.png" if times else f"{name}.png")
            screenshot(udid, path)
            if t is not None:
                require_foreground(request, ready, t, path)
            if library:
                verify_library(path, name)
            paths.append(path)
            with (SHOTS / f"{name}.jsonl").open("a") as log:
                log.write(json.dumps(dict(file=path.name, sha=os.getenv("GITHUB_SHA"),
                                          display=1, args=args, seconds=t,
                                          foreground=True if t is not None else None,
                                          scene_tick=float(marker.read_text()) if scene is not None else None)) + "\n")
        if times:
            verify = {"orbit": verify_instruments, "flip": verify_flip}.get(name, verify_sequence)
            print(f"{name}: {verify(paths)} visually distinct samples")
        else:
            image_info(paths[0])
    finally:
        failed = sys.exc_info()[0] is not None
        try:
            sim("terminate", udid, APP, check=False)
        except (OSError, subprocess.SubprocessError) as cleanup:
            if not failed:
                raise
            print(f"::warning::{name}: cleanup also failed: {cleanup}", flush=True)


def spill_reading(on, off):
    # C01's left neighbour, directly below its title. No slot, moving case,
    # UI or brass trim in this patch. The outer control lies beyond the lamp.
    with Image.open(on) as a, Image.open(off) as b:
        if a.size != b.size:
            raise ValueError("light control: different camera sizes")
        w, h = a.size
        def luma(im, x0, x1):
            part = im.crop((int(x0*w), int(.56*h), int(x1*w), int(.616*h)))
            return ImageStat.Stat(part.convert("L")).mean[0]
        return (luma(a, .414, .443) - luma(b, .414, .443),
                luma(a, .21, .24) - luma(b, .21, .24))


def check_spill():
    samples = {}
    for name in ("retrieve", "control"):
        samples[name] = {t: SHOTS / f"{name}-{i}.png"
                         for i, t in enumerate(SCENES[name][1], 1)}
    signals = {}
    for t, path in samples["control"].items():
        signals[t] = spill_reading(samples["retrieve"][t], path)
    print("C01 light on minus off, near and far patches:", signals, flush=True)
    (SHOTS / "retrieve-spill.json").write_text(json.dumps(signals))
    # Do not allow a global exposure change or a non-moving scene to pass.
    if any(abs(far) > 2 for near, far in signals.values()):
        raise ValueError("light control: distant patch changed")
    if any(abs(signals[t][0]) > 2 for t in (1.45, 4.01)):
        raise ValueError("light control: residual light on a seated volume")
    if any(signals[t][0] < 2 for t in (1.97, 3.49)):
        raise ValueError("light control: no visible spill on adjacent binding")


def capture_stage(udid, stage):
    if stage == "baselines":
        scenes = {name: (flags, []) for name, flags in BASELINES.items()}
    else:
        stages = {"entrance": ("entrance",), "lighting": ("retrieve", "control"),
                  "turns": ("flip",), "motion": ("orbit", "open", "shelfdemo")}
        scenes = {name: SCENES[name] for name in stages[stage]}
    failed = []
    for name, (flags, times) in scenes.items():
        try:
            capture(udid, name, flags, times)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            traceback.print_exc()
            print(f"::error::{name} failed: {error}", flush=True)
            failed.append(name)
    if stage == "lighting" and not failed:
        check_spill()
    if failed:
        raise SystemExit("Incomplete scenes: " + ", ".join(failed))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["entrance", "lighting", "baselines", "turns", "motion"])
    stage = parser.parse_args().stage
    udid = os.environ["DUO_UDID"]
    SHOTS.mkdir(exist_ok=True)
    capture_stage(udid, stage)


if __name__ == "__main__":
    main()
