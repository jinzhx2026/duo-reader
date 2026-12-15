"""Correlate feedback with the screenshot for each task. Fixtures are not sensor events."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageStat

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


def paper_check(im, axis, mode):
    # Inspect the book only. The simulator lab surrounds it with a grey area
    # and places a 50pt posture selector below it. Never crop native screenshots.
    w, h = im.size

    def light(x, y, dx, dy):
        box = (round(x*w), round(y*h), round((x+dx)*w), round((y+dy)*h))
        return ImageStat.Stat(im.crop(box)).mean[0]

    corners = [light(x, y, .03, .03) for y in (.02, .95) for x in (.02, .95)]
    if min(corners[::2]) < 165:
        raise ValueError("missing left paper corners")
    if mode != "book":
        if max(corners[1::2]) > 140:
            raise ValueError("no dark companion on the right")
        return {}
    if min(corners) < 165:
        raise ValueError("missing paper corners")
    if axis == "horizontal":
        im = im.transpose(Image.Transpose.TRANSPOSE)
        w, h = im.size
    difference = light(.42, .70, .025, .14) - light(.497, .70, .006, .14)
    if axis != "none" and difference < 14:
        raise ValueError(f"missing seam on {axis} axis ({difference:.1f})")
    if axis == "none" and abs(difference) > 10:
        raise ValueError("unexpected cover seam")
    return {"seamContrast": round(difference, 2)}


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
                if state["source"] not in ("nil", "geometry", "api") or state["mode"] != "book":
                    raise ValueError("native check is not a device reading")
                if state["source"] == "api" and not 0 <= float(state["deg"]) <= 180:
                    raise ValueError("invalid device angle")
                if state["axis"] == "none" and state["pages"] != "1":
                    raise ValueError("cover should show one page")
            else:
                actual = tuple(state[k] for k in ("status", "axis", "mode", "pages", "anchor"))
                if state["source"] != "fixture" or actual != FIXTURES[key]:
                    raise ValueError(f"unexpected layout {actual}")
                width, height = map(int, state["size"].split("x"))
                w, h = size
                scale = min(w / width, (h - 52 * w/466) / height)
                x, y = (w - width * scale)/2, (h - 50 * w/466 - height * scale)/2
                crop = tuple(round(t) for t in (x, y, x + width * scale, y + height * scale))
                state["viewport"] = crop
                with Image.open(path) as image:
                    state.update(paper_check(image.convert("L").crop(crop), state["axis"], state["mode"]))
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
