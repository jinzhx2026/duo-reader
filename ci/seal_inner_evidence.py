"""Local draft: stream an allowlisted Duo evidence bundle to age. No network."""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tarfile
import tempfile

LIMITS = {
    '13-inner-gate.mp4': 160 << 20,
    '13-inner-book.mp4': 200 << 20,
    'gate-displays.txt': 64 << 10,
    'inner-displays.txt': 64 << 10,
    'opening-device.json': 128 << 10,
    'opening-events.tsv': 8 << 20,
    'clips.jsonl': 2 << 20,
    'tests.json': 2 << 20,
    'Open.xcresult.zip': 30 << 20,
}
TOTAL = 280 << 20
BASE = '6c05c5e24675d5152a2fd716dc01b8614218c753'
CANDIDATE = 'c0ef4115c40a71ce2f8ccacbd205006a850738b31f44927e0defdba6e2119259'


def need(value):
    if not value:
        raise ValueError('Evidence input check failed')


def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def snapshot(st):
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def tar_entry(name, size):
    info = tarfile.TarInfo(name)
    info.size = size
    info.mode = 0o600
    return info


def seal(source, destination, run, workflow_sha, recipient, age):
    need(re.fullmatch('[0-9]{1,20}', run))
    need(re.fullmatch('[0-9a-f]{40}', workflow_sha))
    need(re.fullmatch(r'age1[a-z0-9]{58}', recipient))
    need(destination.name == 'duo-inner-evidence.age' and not os.path.lexists(destination))
    need(source.resolve() != destination.parent.resolve())
    with contextlib.ExitStack() as stack:
        fd = os.open(source, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        stack.callback(os.close, fd)
        files = []
        total = 0
        for name, maximum in LIMITS.items():
            f = stack.enter_context(os.fdopen(os.open(name, os.O_RDONLY | os.O_NOFOLLOW |
                                        os.O_NONBLOCK, dir_fd=fd), 'rb'))
            st = os.fstat(f.fileno())
            need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and 0 < st.st_size <= maximum)
            total += st.st_size
            need(total <= TOTAL)
            sha = digest(f)
            need(snapshot(st) == snapshot(os.fstat(f.fileno())))
            f.seek(0)
            files.append((name, f, st, sha))
        manifest = json.dumps(dict(kind='duo-inner-evidence-v1', run=run,
                                   workflow_sha=workflow_sha, baseline=BASE, candidate=CANDIDATE,
                                   files=[dict(name=n, size=s.st_size, sha256=h) for n, f, s, h in files]),
                              separators=(',', ':')).encode()
        temp_fd, temp_name = tempfile.mkstemp(prefix='.seal-', dir=destination.parent)
        temp = Path(temp_name)
        try:
            with os.fdopen(temp_fd, 'wb') as ciphertext:
                process = subprocess.Popen([age, '--encrypt', '-r', recipient], stdin=subprocess.PIPE,
                                           stdout=ciphertext, stderr=subprocess.DEVNULL)
                try:
                    with process.stdin, tarfile.open(fileobj=process.stdin, mode='w|', format=tarfile.USTAR_FORMAT) as tar:
                        tar.addfile(tar_entry('manifest.json', len(manifest)), io.BytesIO(manifest))
                        for name, f, st, sha in files:
                            tar.addfile(tar_entry(name, st.st_size), f)
                            need(snapshot(st) == snapshot(os.fstat(f.fileno())))
                    need(process.wait(timeout=30) == 0)
                except BaseException:
                    if process.poll() is None:
                        process.kill()
                    process.wait()
                    raise
                ciphertext.flush()
                os.fsync(ciphertext.fileno())
            with temp.open('rb') as stream:
                need(stream.read(31) == b'age-encryption.org/v1\n-> X25519')
                stream.seek(0)
                ciphertext_sha = digest(stream)
            os.link(temp, destination)
            return ciphertext_sha
        finally:
            temp.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser()
    for n in ('source', 'destination', 'run', 'workflow_sha', 'recipient', 'age'):
        p.add_argument(n)
    args = p.parse_args()
    try:
        print('SEALED', seal(Path(args.source), Path(args.destination), args.run,
                             args.workflow_sha, args.recipient, args.age))
    except (OSError, ValueError, subprocess.SubprocessError, tarfile.TarError):
        print('SEALED FAIL')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
