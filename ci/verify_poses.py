"""Join the active display, system callback and XCTest hinge angles at each stop."""
import json
import math
from pathlib import Path
import sys

from hinge_feedback import active_paper, paired, read_feedback
from snapshot import image_info

POSES = ("01-closed", "02-half", "03-open", "04-half", "05-closed")


def check_pose(directory, files, pose):
    path = directory / paired(files, "pose", pose)
    sensor = directory / paired(files, "sensor", pose)
    state = read_feedback(sensor.read_text())
    posture = pose.split("-")[1]
    target = {"closed": 0, "half": math.pi / 2, "open": math.pi}[posture]
    expected = "partial" if posture == "half" else posture
    if state["status"] != expected:
        raise ValueError(f"{pose}: unexpected status {state['status']}")
    requested, measured = float(state["requested"]), float(state["measured"])
    if not math.isclose(requested, target, abs_tol=1e-5) or not math.isclose(measured, target, abs_tol=.05):
        raise ValueError(f"{pose}: target and measured hinge angles disagree")
    if not math.isclose(math.degrees(measured), float(state["deg"]), abs_tol=5):
        raise ValueError(f"{pose}: stale or mismatched app callback")
    size, _ = image_info(path)
    state.update(file=path.name, sensor=sensor.name, pixels=size, **active_paper(path, state))
    return state


def verify(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    files = [a for test in manifest for a in test["attachments"]]
    rows, errors = {}, {}
    for pose in POSES:
        try:
            rows[pose] = check_pose(directory, files, pose)
            print(pose, rows[pose]["displayPixels"], rows[pose]["deg"], rows[pose]["edgeLuma"])
        except (OSError, ValueError, KeyError) as error:
            errors[pose] = str(error)
    if not errors:
        sizes = [rows[pose]["displayPixels"] for pose in POSES]
        if sizes[0] != sizes[-1] or any(size == sizes[0] for size in sizes[1:-1]):
            errors["displays"] = "Expected outer → inner → outer display sizes"
    result = dict(samples=rows, errors=errors)
    (directory / "poses.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    if errors:
        raise ValueError(errors)
    return result


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
