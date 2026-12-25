"""Only regular, single-link files. Stream straight into age, never create a plain archive."""
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import tarfile

ALLOWED = ("01-export.mp4", "02-import.mp4", "run.log", "toolchain.txt", "phone.json",
           "displays.txt", "clips.jsonl", "checks.json", "summary.json", "pts.txt")


def pack(directory, stream, result, run, commit):
    if result not in ("pass", "fail"):
        raise ValueError("bad outcome")
    root = os.open(directory, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
    manifest = dict(version="D09-1", result=result, run=run, commit=commit, files={}, missing=[])
    try:
        with tarfile.open(fileobj=stream, mode="w|") as archive:
            for name in ALLOWED:
                try:
                    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=root)
                except FileNotFoundError:
                    if result == "pass":
                        raise
                    manifest["missing"].append(name)
                    continue
                with os.fdopen(fd, "rb") as f:
                    info = os.fstat(fd)
                    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                        raise ValueError("unsafe input")
                    if not info.st_size:
                        if result == "pass":
                            raise ValueError("empty input")
                        manifest["missing"].append(name)
                        continue
                    if info.st_size > 1024 ** 3:
                        raise ValueError("size bound")
                    h = hashlib.sha256()
                    for part in iter(lambda: f.read(1024 ** 2), b""):
                        h.update(part)
                    f.seek(0)
                    member = tarfile.TarInfo(name)
                    member.size = info.st_size
                    archive.addfile(member, f)
                    end = os.fstat(fd)
                    if info.st_size != end.st_size or info.st_mtime_ns != end.st_mtime_ns:
                        raise ValueError("changed during read")
                    manifest["files"][name] = {"bytes": info.st_size, "sha256": h.hexdigest()}
            if not manifest["files"]:
                raise ValueError("nothing to transfer")
            data = json.dumps(manifest, sort_keys=True).encode()
            item = tarfile.TarInfo("manifest.json")
            item.size = len(data)
            archive.addfile(item, io.BytesIO(data))
    finally:
        os.close(root)


if __name__ == "__main__":
    pack(Path("citation-proof"), sys.stdout.buffer, *sys.argv[1:])
