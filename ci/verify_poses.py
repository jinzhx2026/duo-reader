"""Check the five named, active-screen XCTAttachments after xcresult export."""
import json
from pathlib import Path
import sys

from snapshot import image_info

POSES = ("01-closed", "02-half", "03-open", "04-half", "05-closed")


def verify(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    files = [a for test in manifest for a in test["attachments"]]
    sizes = []
    for pose in POSES:
        matches = [item for item in files
                   if f"pose-{pose}" in item.get("suggestedHumanReadableName", "")]
        if len(matches) != 1:
            raise ValueError(f"Expected one screenshot for {pose}, found {len(matches)}")
        path = directory / matches[0]["exportedFileName"]
        size, _ = image_info(path)
        print(pose, size)
        sizes.append(size)
    if sizes[0] != sizes[-1] or any(size == sizes[0] for size in sizes[1:-1]):
        raise ValueError("Expected outer → inner → outer display sizes")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
