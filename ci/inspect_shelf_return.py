"""Inspect exported iPhone shelf evidence offline. Pass the #330 and #332 phone ZIPs."""
import json
import math
import plistlib
import re
import sys
from zipfile import ZipFile


def inspect(path):
    with ZipFile(path) as archive:
        prefix = "entry-attachments/"
        attachments = json.loads(archive.read(prefix + "manifest.json"))[0]["attachments"]
        rows = archive.read("timed-events.tsv").decode().splitlines()
        events = [(float(t), label) for _, _, t, label in (row.split("\t") for row in rows)]
        returned = next(t for t, label in events if label == "returned")
        enabled = next(t for t, label in events if t >= returned and label == "controls-enabled")
        opening = next(t for t, label in events if label == "picked")
        threshold = next(t for t, label in events if label == "threshold-tap")
        taps, targets, trees = [], [], []
        for item in attachments:
            name = item["suggestedHumanReadableName"]
            stamp = item["timestamp"]
            if not name.startswith(("Synthesized Event", "UI Snapshot", "App UI hierarchy")):
                continue
            data = archive.read(prefix + item["exportedFileName"])
            if name.startswith("App UI hierarchy"):
                if stamp >= returned:
                    trees.append((stamp, data.decode()))
                continue
            if not data.startswith(b"bplist"):
                continue
            objects = plistlib.loads(data)["$objects"]
            for node in objects:
                if not isinstance(node, dict):
                    continue
                def get(key):
                    value = node[key]
                    return objects[value.data] if isinstance(value, plistlib.UID) else value
                if "coordinate.x" in node and get("offset") == 0:
                    taps.append((stamp, get("coordinate.x"), get("coordinate.y")))
                if stamp >= returned and "identifier" in node and get("identifier") == "personal-shelf":
                    rect = objects[get("frame")["NS.rectval"].data]
                    targets.append((stamp, get("enabled"), rect))
        assert len(trees) == len(targets) == 1, (len(trees), len(targets))
        stamp, tree = trees[0]
        assert tree.count("identifier: 'personal-shelf'") == 1
        def bounds(line):
            return tuple(map(float, re.findall(r"-?\d+(?:\.\d+)?", line.split("{{")[1].split("}}")[0])))
        window = bounds(next(l for l in tree.splitlines() if "Window (Main)" in l))
        frame = bounds(next(l for l in tree.splitlines() if "identifier: 'personal-shelf'" in l))
        x, y, w, h = frame
        assert targets[0][1] and w >= 44 and h >= 44
        assert window[0] <= x and window[1] <= y and x+w <= sum(window[::2]) and y+h <= sum(window[1::2])
        hits = [t for t, a, b in taps if threshold < t < opening and math.hypot(a-x-w/2, b-y-h/2) < 0.1]
        assert hits and not any(t >= returned for t, _, _ in taps)
        print(path, "frame", frame, "enabled", targets[0][1], "center taps before reading", len(hits))
        print("return to enable / hierarchy (s)", round(enabled-returned, 3), round(stamp-returned, 3))
        print("full-window toolbar", any(bounds(l) == window for l in tree.splitlines() if "Toolbar," in l))
        print("No post-return synthesized tap. Actual UIKit hit recipient unknown.")


if __name__ == "__main__":
    for filename in sys.argv[1:]:
        inspect(filename)
