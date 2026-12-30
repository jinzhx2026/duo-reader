"""Linux-only synthetic directory experiment; never use an application root."""
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
LEAF = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
EXT = {".txt", ".epub", ".pdf", ".docx"}

def check(ok):
    if not ok:
        raise ValueError("synthetic fixture mismatch")

def private(fd):
    s = os.fstat(fd)
    check(stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid()
          and stat.S_IMODE(s.st_mode) == 0o700)

def open_dir(root, name):
    fd = os.open(name, DIR, dir_fd=root)
    try:
        private(fd)
    except Exception:
        os.close(fd)
        raise
    return fd

def stamp(s):
    return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,
            s.st_uid,s.st_mode,s.st_nlink]

def proof(d, name):
    check(name in ("owned.epub", "other.docx", "link.epub"))
    try:
        fd = os.open(name, LEAF, dir_fd=d)
    except OSError:
        return None
    try:
        a = os.fstat(fd)
        cap = (128 if name.endswith(".epub") else 8) << 20
        if not (stat.S_ISREG(a.st_mode) and a.st_uid == os.getuid()
                and a.st_nlink == 1 and 0 < a.st_size <= cap):
            return None
        h = hashlib.sha256()
        total = 0
        while True:
            part = os.read(fd, 65536)
            if not part:
                break
            total += len(part)
            if total > cap:
                return None
            h.update(part)
        b = os.fstat(fd)
        c = os.stat(name, dir_fd=d, follow_symlinks=False)
        if total == a.st_size and stamp(a) == stamp(b) == stamp(c):
            return [stamp(a), h.hexdigest()]
        return None
    except OSError:
        return None
    finally:
        os.close(fd)

def write(d, name, raw):
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                 0o600, dir_fd=d)
    try:
        with os.fdopen(fd, "wb", closefd=False) as f:
            f.write(raw)
            f.flush()
            os.fsync(fd)
    finally:
        os.close(fd)

def collect(root):
    # Projection of the two stock scan directories for these fixed names.
    # This is not a Foundation URL or an installed App scan.
    found = []
    for folder in ("BookInbox", "Incoming"):
        d = open_dir(root, folder)
        try:
            found.extend((folder, n) for n in os.listdir(d)
                         if not n.startswith(".") and Path(n).suffix in EXT)
        finally:
            os.close(d)
    return sorted(found)

def recover(d, registry):
    result = {}
    for name in sorted(os.listdir(d)):
        # Unknown leaf never opened or certified, including symlinks.
        result[name] = "held"
        if name in registry and registry[name] is not None and proof(d, name) == registry[name]:
            result[name] = "observed-retained"
    return result

def examine(root, registry):
    private(root)
    check(collect(root) == [("BookInbox","legacy.txt"),("Incoming","old.docx")])
    d = open_dir(root, "AdmissionPending")
    try:
        check(recover(d, registry) == {"link.epub":"held","other.docx":"held",
                                      "owned.epub":"observed-retained"})
        check(proof(d, "link.epub") is None)
    finally:
        os.close(d)

def main():
    # Test child inherits the exact already-open synthetic root FD. This is
    # not independently discovering a production root after restart.
    if len(sys.argv) == 4 and sys.argv[1] == "--child":
        examine(int(sys.argv[2]), json.loads(sys.argv[3]))
        print("D04 PENDING CHILD RETAINED NO SCAN")
        return
    check(len(sys.argv) == 1)
    with tempfile.TemporaryDirectory(prefix="d04-synthetic-") as tmp:
        root = os.open(tmp, DIR)
        try:
            private(root)
            for n in ("BookInbox","Incoming","AdmissionPending"):
                os.mkdir(n, 0o700, dir_fd=root)
            inbox = open_dir(root, "BookInbox")
            incoming = open_dir(root, "Incoming")
            d = open_dir(root, "AdmissionPending")
            try:
                raw = b"synthetic original bytes"
                write(inbox, "legacy.txt", b"legacy")
                write(incoming, "old.docx", b"old")
                write(d, "owned.epub", raw)
                write(d, "other.docx", b"unknown")
                unknown = stamp(os.stat("other.docx", dir_fd=d, follow_symlinks=False))
                os.symlink("../BookInbox/legacy.txt", "link.epub", dir_fd=d)
                own = proof(d, "owned.epub")
                check(own is not None and own[1] == hashlib.sha256(raw).hexdigest())
                registry = {"owned.epub":own}
                examine(root, registry)
                child = subprocess.run(
                    [sys.executable, "-B", str(Path(__file__).resolve()),
                     "--child", str(root), json.dumps(registry)],
                    pass_fds=(root,), capture_output=True, text=True, timeout=15, check=True)
                check(child.stdout == "D04 PENDING CHILD RETAINED NO SCAN\n" and not child.stderr)
                os.rename("owned.epub", "preserved.old", src_dir_fd=d, dst_dir_fd=d)
                write(d, "owned.epub", raw)
                changed = proof(d, "owned.epub")
                check(changed is not None and changed[1] == own[1] and changed[0][1] != own[0][1])
                check(recover(d, registry)["owned.epub"] == "held")
                check(os.stat("preserved.old", dir_fd=d, follow_symlinks=False).st_ino == own[0][1])
                check(stamp(os.stat("other.docx", dir_fd=d, follow_symlinks=False)) == unknown)
                check(stat.S_ISLNK(os.stat("link.epub", dir_fd=d, follow_symlinks=False).st_mode)
                      and os.readlink("link.epub", dir_fd=d) == "../BookInbox/legacy.txt")
                check(collect(root) == [("BookInbox","legacy.txt"),("Incoming","old.docx")])
            finally:
                os.close(d)
                os.close(incoming)
                os.close(inbox)
        finally:
            os.close(root)
    print("D04 PRIVATE PENDING FILESYSTEM FIXTURE OK")

if __name__ == "__main__":
    main()
