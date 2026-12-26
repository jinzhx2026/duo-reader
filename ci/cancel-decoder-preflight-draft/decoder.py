"""Move only the existing exact HEVC native decoder compile before simulator creation."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import signal
import stat
import subprocess as sp
import sys
import tempfile

DRAFT = Path("ci/cancel-decoder-preflight-draft")
RUNNER = Path("ci/d09/run.sh")
RUNNER_PRE = "e58309c96d72dbfcbddaf3b6ba22fa3eaf0296fff880d96b722d225f41a00d00"
RUNNER_POST = "b55f67c14a4ec0c25a448955682c748d948dcda35ec24b891bcd69c1e1061dc2"
SOURCE = Path("ci/phone_decode.swift")
SOURCE_SHA = "8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5"
TOOLCHAIN = Path("citation-proof/toolchain.txt")
TOOLCHAIN_LINES = ["Xcode 27.3", "Build version 27C47", "27.3"]
COMPILE_TIMEOUT = 300
DECODE_TIMEOUT = 420
D09_CASE = "DuoReaderUITests/FilesRootTests/testExportCancelTwice"
ENV = "D09_PREFLIGHT_DECODER_DIR"
POST = {
    "ci/d09/FilesCancelTests.swift":"878bbf28fb7c7730bfe1b0612dbdf0366f57fc6d049f9f4b1a86703a78beec5f",
    "ci/d09/d09.py":"6091e7de514d1c23f93227cf9541bd1c4efac554131da8e3244ce3c0ea0e3755",
    "ci/d09/test_cancel.py":"4185352c41d4cd6d7eb9e9975c33b364d242df1e2374c736c8413e89248daa9e",
    "ci/d09/test_cancel_picker_gate.py":"2e4f78787aedb68d7df64ce9fa4ef2b1a14b8bd6ee02430a04009bf50fcc4b4b",
}
START = 'PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)\n'
PREFLIGHT = ('if [[ "$capture" = hevc ]]; then\n'
             '  python3 -I -B ci/cancel-decoder-preflight-draft/decoder.py compile\n'
             'fi\n')
OLD = """  python3 -I -B - <<'DECODE_HEVC'
import pathlib, subprocess, tempfile
with tempfile.TemporaryDirectory(prefix="d09-decoder-") as folder:
    decoder = pathlib.Path(folder) / "decode"
    subprocess.run(["xcrun", "swiftc", "-O", "ci/phone_decode.swift", "-o", str(decoder)],
                   check=True, timeout=120)
    with open("citation-proof/pts.txt", "xb") as out:
        subprocess.run([str(decoder)], stdout=out, check=True, timeout=420)
DECODE_HEVC
"""
NEW = '  python3 -I -B ci/cancel-decoder-preflight-draft/decoder.py decode\n'


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def regular(path, size=32 << 20, *, executable=False):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
                0 < info.st_size <= size, "unsafe native decoder preflight input")
        require(not executable or info.st_mode & stat.S_IXUSR,
                "compiled decoder is not executable")
        raw = stream.read(size + 1)
        after = os.fstat(fd)
        require(info.st_size == len(raw) == after.st_size and
                info.st_mtime_ns == after.st_mtime_ns, "decoder preflight input changed")
        return raw


def transform(raw):
    require(sha(raw) == RUNNER_PRE, "existing D09 runner drift")
    body = raw.decode("utf-8")
    require(body.count(START) == 1 and body.count(OLD) == 1, "runner compile anchor drift")
    out = body.replace(START, PREFLIGHT + START).replace(OLD, NEW).encode("utf-8")
    require(sha(out) == RUNNER_POST, "disposable runner postimage drift")
    return out


def git(*args):
    return sp.check_output(["git", *args])


def apply_runner():
    require(not (Path("citation-proof").exists() or Path("citation-proof").is_symlink()),
            "existing evidence prohibited")
    before = {p.decode() for p in git("diff", "HEAD", "--name-only", "-z").split(b"\0") if p}
    require(before == POST.keys(), "only reviewed cancellation patch may precede decoder preflight")
    for name, expected in POST.items():
        require(sha(regular(Path(name))) == expected, "disposable cancellation postimage drift")
    raw = regular(RUNNER)
    out = transform(raw)
    RUNNER.write_bytes(out)
    require(sha(regular(RUNNER)) == RUNNER_POST, "disposable runner write drift")
    after = {p.decode() for p in git("diff", "HEAD", "--name-only", "-z").split(b"\0") if p}
    require(after == (set(POST) | {str(RUNNER)}), "unexpected preflight runner scope")


def folder_from_env():
    raw = os.environ.get(ENV)
    require(raw is not None, "fresh private decoder folder required")
    folder = Path(raw)
    require(folder.is_absolute() and not folder.is_symlink(), "unsafe decoder folder path")
    mode = folder.lstat().st_mode
    require(stat.S_ISDIR(mode) and stat.S_IMODE(mode) == 0o700, "private decoder folder required")
    return folder


def source_and_toolchain(root):
    source = regular(root / SOURCE)
    require(sha(source) == SOURCE_SHA, "exact prepared HEVC decoder source drift")
    toolchain = regular(root / TOOLCHAIN, 1024)
    require(toolchain.decode("utf8").splitlines() == TOOLCHAIN_LINES, "exact Xcode 27.3 toolchain required")
    return {"source_sha256": sha(source), "toolchain_sha256": sha(toolchain)}


def exact_compile(command, root, timeout):
    # A timeout must also stop descendants of xcrun/swiftc, not leave a
    # compiler process competing with a future simulator.
    child = sp.Popen(command, cwd=root, start_new_session=True)
    try:
        code = child.wait(timeout=timeout)
    except sp.TimeoutExpired:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        child.wait(timeout=10)
        raise
    if code:
        raise sp.CalledProcessError(code, command)


def compile_decoder(root, folder, compiler=exact_compile):
    initial = source_and_toolchain(root)
    require(not any(folder.iterdir()), "decoder preflight folder is not fresh")
    binary = folder / "decode"
    command = ["xcrun", "swiftc", "-O", str(SOURCE), "-o", str(binary)]
    # Same source, flags, compiler and output executable as the old runner.
    # Exactly one bounded attempt, before any simulator is created.
    print("D09 DECODER_PREFLIGHT_BEGIN", flush=True)
    compiler(command, root, COMPILE_TIMEOUT)
    require(source_and_toolchain(root) == initial, "decoder input drift during compile")
    binary_sha = sha(regular(binary, executable=True))
    receipt = dict(initial, binary_sha256=binary_sha)
    with (folder / "binding.json").open("x") as out:
        json.dump(receipt, out, sort_keys=True)
    print("D09 DECODER_PREFLIGHT_OK", json.dumps(receipt, sort_keys=True), flush=True)
    return receipt


def decoder_binding(root, folder):
    binary = folder / "decode"
    expected = dict(source_and_toolchain(root), binary_sha256=sha(regular(binary, executable=True)))
    receipt = json.loads(regular(folder / "binding.json", 4096))
    require(receipt == expected, "precompiled decoder binding mismatch")
    return binary, expected


def decode_originals(root, folder, decoder=sp.run):
    binary, expected = decoder_binding(root, folder)
    with (root / "citation-proof/pts.txt").open("xb") as out:
        decoder([str(binary)], cwd=root, stdout=out, check=True, timeout=DECODE_TIMEOUT)
    require(decoder_binding(root, folder)[1] == expected, "decoder changed during decode")
    print("D09 PREFLIGHT_DECODER_EXECUTED", json.dumps(expected, sort_keys=True), flush=True)


def verify_log(root):
    raw = regular(root / "citation-proof/run.log", 8 << 20).decode(errors="replace")
    begin = list(re.finditer(r"^D09 DECODER_PREFLIGHT_BEGIN$", raw, re.MULTILINE))
    compiled = list(re.finditer(r"^D09 DECODER_PREFLIGHT_OK (\{[^\n]+\})$", raw, re.MULTILINE))
    executed = list(re.finditer(r"^D09 PREFLIGHT_DECODER_EXECUTED (\{[^\n]+\})$", raw, re.MULTILINE))
    first = list(re.finditer(r"^D09 cancel-open-1 [0-9.]+$", raw, re.MULTILINE))
    last = list(re.finditer(r"^D09 cancel-return-2 [0-9.]+$", raw, re.MULTILINE))
    require(all(len(rows)==1 for rows in (begin,compiled,first,last,executed)),
            "missing or duplicate decoder preflight/cancellation evidence")
    require(begin[0].start() < compiled[0].start() < first[0].start() <
            last[0].start() < executed[0].start(), "decoder compiled or executed out of order")
    receipt = json.loads(compiled[0].group(1))
    current = source_and_toolchain(root)
    require(set(receipt)==set(current)|{"binary_sha256"} and
            all(receipt.get(k)==v for k,v in current.items()) and
            isinstance(receipt.get("binary_sha256"),str) and re.fullmatch(r"[0-9a-f]{64}",receipt["binary_sha256"]) and
            json.loads(executed[0].group(1))==receipt,
            "preflight compiled/executed digest binding mismatch")


def run_disposable():
    apply_runner()
    # The temp directory belongs to this single native invocation, never an
    # old receipt or an externally supplied compiler binary; cleaned on exit.
    with tempfile.TemporaryDirectory(prefix="d09-preflight-decoder-") as tmp:
        folder = str(Path(tmp).resolve())
        env = dict(os.environ, **{ENV: folder})
        sp.run(["bash", str(RUNNER), "--combined-cancel-hevc"], env=env, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run-disposable", "compile", "decode", "verify-log"))
    args = parser.parse_args()
    if args.mode == "run-disposable":
        run_disposable()
    elif args.mode == "compile":
        compile_decoder(Path.cwd(), folder_from_env())
    elif args.mode == "decode":
        decode_originals(Path.cwd(), folder_from_env())
    else:
        verify_log(Path.cwd())
        print("D09 DECODER_PREFLIGHT_ORDER_AND_BINDING_OK", flush=True)
