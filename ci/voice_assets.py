"""Install the pinned reference assets in an isolated CI directory, before launching Swift."""
from pathlib import Path
import hashlib
import json
import subprocess
import time

start = time.monotonic()
manifest = json.loads(Path("ci/live/supertonic.swift/Models/supertonic-3.json").read_text())
for item in manifest["files"]:
    path = Path("models") / item["path"]
    path.parent.mkdir(exist_ok=True, parents=True)
    urls = [
        "https://github.com/onethreeeseven/supertonic.swift/releases/download/models-supertonic-3-aafc6e32416a/" + item["asset"],
        f"https://huggingface.co/supertone-oss-archive/supertonic-3/resolve/{manifest['revision']}/{item['path']}",
    ]
    for url in urls:
        if subprocess.call(["curl", "-fsSL", "--retry", "2", "--max-time", "180", "-o", str(path), url]):
            continue
        if path.stat().st_size == item["size"] and hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]:
            break
    else:
        raise RuntimeError(item["path"])
print("Verified", len(manifest["files"]), "assets in", time.monotonic()-start)
