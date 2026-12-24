"""Correlate feedback with the screenshot for each task. Fixtures are not sensor events."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageStat, ImageOps

from snapshot import image_info

FIXTURES = {
    "01-open": ("open", "vertical", "book", "1,2", "2"),
    "02-half": ("partial", "vertical", "book", "1,2", "2"),
    "03-flat": ("open", "vertical", "book", "1,2", "2"),
    "04-table": ("partial", "horizontal", "book", "1,2", "2"),
    "05-cover": ("closed", "none", "book", "2", "2"),
    "06-reopen": ("open", "vertical", "book", "1,2", "2"),
    "notes": ("open", "vertical", "notes", "2", "2"),
    "citation": ("open", "vertical", "notes", "1", "1"),
    "resume": ("open", "vertical", "book", "1,2", "1"),
    "atlas": ("open", "vertical", "atlas", "1", "1"),
    "restored": ("open", "vertical", "book", "1,2", "1"),
}


def read_feedback(line):
    values = dict(pair.split("=", 1) for pair in line.strip().split())
    required = {"source", "status", "deg", "size", "axis", "seam", "inset", "mode", "anchor", "pages"}
    if not required.issubset(values) or values["anchor"] not in values["pages"].split(","):
        raise ValueError(f"Missing feedback or lost page: {line}")
    return values


def paired(files, prefix, key):
    name = prefix + "-" + key
    found = [a["exportedFileName"] for a in files
             if a["suggestedHumanReadableName"].split("_", 1)[0].split(".", 1)[0] == name]
    if len(found) != 1:
        raise ValueError(f"Expected one {name}, got {len(found)}")
    return found[0]


def paper_check(im, axis, mode, center=0.5):
    # Inspect the book only. The simulator lab surrounds it with a grey area
    # and places a 50pt selector + 44pt bottom padding below it. Never crop native screenshots.
    w, h = im.size

    def light(x, y, dx, dy):
        box = (round(x*w), round(y*h), round((x+dx)*w), round((y+dy)*h))
        return ImageStat.Stat(im.crop(box)).mean[0]

    corners = [light(x, y, .03, .03) for y in (.02, .95) for x in (.02, .95)]
    if mode != "book":
        # B12, fixed study sample. Both surfaces are light. Distinguish prose
        # from the companion title and its controls, not by theme alone.
        if axis != "vertical" or mode not in ("notes", "atlas") or min(corners) < 165:
            raise ValueError("missing light study surfaces")
        def ink(left, top, right, bottom):
            box = (round(left*w), round(top*h), round(right*w), round(bottom*h))
            hist = im.crop(box).histogram()
            return sum(hist[:145]) / sum(hist)
        prose, card = (.525, .025) if mode == "atlas" else (.025, .525)
        lines = [ink(prose, y/100, prose+.45, (y+6)/100) for y in (12, 18, 24, 30)]
        title = ink(card, .05, card+.45, .105)
        controls = ink(card, .16, card+.45, .55)
        if not all(.035 <= v <= .32 for v in lines) or ink(prose, .05, prose+.45, .10) > .02:
            raise ValueError(f"{mode}: reading text missing, obscured or reversed")
        if not .025 <= title <= .20 or not .006 <= controls <= .18:
            raise ValueError(f"{mode}: missing companion title or content")
        return dict(textBands=lines, companionTitle=title, companionContent=controls)
    if min(corners) < 165:
        raise ValueError("missing paper corners")
    if axis == "horizontal":
        im = im.transpose(Image.Transpose.TRANSPOSE)
        w, h = im.size
    # The division can be off-centre. Sample the declared seam, never a
    # fixed centre line standing in for the physical position.
    difference = light(center - .08, .70, .025, .14) - light(center - .003, .70, .006, .14)
    if axis != "none" and difference < 14:
        raise ValueError(f"missing seam on {axis} axis ({difference:.1f})")
    if axis == "none" and abs(difference) > 10:
        raise ValueError("unexpected cover seam")
    return {"seamContrast": round(difference, 2)}


def active_paper(path, state):
    """Only for full-screen, default-paper Duo tests, with no lab crop."""
    status, axis = state["status"], state["axis"]
    if state["source"] != "api" or status not in ("closed", "partial", "open"):
        raise ValueError("missing system hinge callback")
    if not 0 <= float(state["deg"]) <= 180:
        raise ValueError("invalid device angle")
    closed = status == "closed"
    if state["mode"] != "book" or state["anchor"] != "1" or state["pages"] != ("1" if closed else "1,2"):
        raise ValueError("wrong visible pages for active display")
    axes = ("none",) if closed else ("vertical", "horizontal")
    if axis not in axes:
        raise ValueError("division does not match the active display")
    width, height = map(int, state["size"].split("x"))
    if min(width, height) <= 0:
        raise ValueError("invalid window size")
    seam, inset = float(state["seam"]), float(state["inset"])
    extent = width if axis == "vertical" else height
    if closed and (seam != 0 or inset != 0):
        raise ValueError("closed cover retained a fold")
    center = 0.5 if closed else seam / extent
    if not .08 < center < .997 or not 0 <= inset < min(center, 1 - center) * extent:
        raise ValueError("division outside the reading window")
    with Image.open(path) as image:
        # XCTest keeps the panel pixel order and records the displayed orientation in EXIF.
        im = ImageOps.exif_transpose(image).convert("L")
    w, h = im.size
    # Window dimensions in the app's feedback are truncated to whole points.
    scale = round(w / width)
    if scale < 1 or abs(w - scale * width) > scale or abs(h - scale * height) > scale:
        raise ValueError("window does not fill the active screenshot")
    edges = {"left": (0, 0, 1, h), "right": (w-1, 0, w, h),
             "top": (0, 0, w, 1), "bottom": (0, h-1, w, h)}
    means = {name: round(ImageStat.Stat(im.crop(box)).mean[0], 2) for name, box in edges.items()}
    # Single-pixel black bars used to pass the inset corner samples.
    if min(means.values()) < 100:
        raise ValueError(f"dark border on active screen: {means}")
    return dict(displayPixels=(w, h), edgeLuma=means, **paper_check(im, axis, "book", center))


def verify(directory, summary=None):
    tests = json.loads((directory / "manifest.json").read_text())
    files = [a for test in tests for a in test["attachments"]]
    rows, failures = {}, {}
    for key in ["native", *FIXTURES]:
        try:
            raw = (directory / paired(files, "feedback", key)).read_text()
            state = read_feedback(raw)
            rows[key] = state
            path = directory / paired(files, "folio", key)
            size, _ = image_info(path)
            state.update(file=path.name, pixels=size)
            if key == "native":
                state.update(active_paper(path, state))
            else:
                actual = tuple(state[k] for k in ("status", "axis", "mode", "pages", "anchor"))
                if state["source"] != "fixture" or actual != FIXTURES[key]:
                    raise ValueError(f"unexpected layout {actual}")
                if int(state["deg"]) != {"open": 180, "partial": 90, "closed": 0}[state["status"]]:
                    raise ValueError("incorrect fixture angle")
                width, height = map(int, state["size"].split("x"))
                w, h = size
                # Mirror HingeBookWindow.laboratory on the 466pt cover.
                scale = min(w / width, (h - 100 * w/466) / height)
                x, y = (w - width * scale)/2, (h - 94 * w/466 - height * scale)/2
                crop = tuple(round(t) for t in (x, y, x + width * scale, y + height * scale))
                state["viewport"] = crop
                extent = height if state["axis"] == "horizontal" else width
                center = .5 if state["axis"] == "none" else float(state["seam"]) / extent
                with Image.open(path) as image:
                    viewport = image.convert("L").crop(crop)
                    state.update(paper_check(viewport, state["axis"], state["mode"], center))
            print(key, state)
        except (OSError, ValueError, KeyError) as error:
            failures[key] = str(error)
    if not failures and rows["02-half"]["seamContrast"] <= rows["01-open"]["seamContrast"]:
        failures["02-half"] = "fold did not deepen the spine shadow"
    result = dict(samples=rows, errors=failures)
    (directory / "feedback.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    if summary:
        with Path(summary).open("a") as log:
            log.write("### 铰链与阅读画面\n\n布局模拟只证明阅读视图的响应。自动开合证据另见 pose 附件。\n\n")
            log.write("|场景|来源|姿态|角度|方向|模式|页码|结论|\n|---|---|---|---|---|---|---|---|\n")
            for key in ["native", *FIXTURES]:
                row = rows.get(key, {})
                vals = [row.get(k, "—") for k in ("source","status","deg","axis","mode","pages")]
                log.write("|" + "|".join([key, *vals, failures.get(key, "已核对")]) + "|\n")
    if failures:
        raise ValueError(failures)
    return result


if __name__ == "__main__":
    verify(Path(sys.argv[1]), *sys.argv[2:])
