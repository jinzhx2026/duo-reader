"""Apply four reviewed cancellation-test-only changes in a clean detached disposable checkout."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import subprocess as sp

DRAFT = Path("ci/cancel-deselect-draft")
PATCH = DRAFT / "deselect.patch"
PATCH_SHA = "d668a734c893e3c02b24ebe4290ff4e31cbe6e4f92705475bde745ec5a4ed1d3"
PRODUCT = ("DuoReader", "Config", "Share", "DuoReaderUITests", "project.yml")
BASE = "1cede001a6f0767e31b81f4980e47b206ff31c60"
PRE = {
    "ci/d09/FilesCancelTests.swift": "89838afd9b2c2aa3f9b7bf560aa0a97ffd6ff98f65cf27e006960f0bb0beefba",
    "ci/d09/d09.py": "af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22",
    "ci/d09/test_cancel.py": "47888c906c13a5e7eea54e5bb23464bdc427d6249fdbd1a62f04afa17b1d1ed7",
    "ci/d09/test_cancel_picker_gate.py": "acc39d4f4c652ef622d0a5edb18eff918cc68a0f0f6f10eafc36315ff7df579c",
}
POST = {
    "ci/d09/FilesCancelTests.swift": "878bbf28fb7c7730bfe1b0612dbdf0366f57fc6d049f9f4b1a86703a78beec5f",
    "ci/d09/d09.py": "6091e7de514d1c23f93227cf9541bd1c4efac554131da8e3244ce3c0ea0e3755",
    "ci/d09/test_cancel.py": "4185352c41d4cd6d7eb9e9975c33b364d242df1e2374c736c8413e89248daa9e",
    "ci/d09/test_cancel_picker_gate.py": "2e4f78787aedb68d7df64ce9fa4ef2b1a14b8bd6ee02430a04009bf50fcc4b4b",
}
SUPPORT = {
    "ci/d09/run.sh": "e58309c96d72dbfcbddaf3b6ba22fa3eaf0296fff880d96b722d225f41a00d00",
    "ci/d09/seal.py": "906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f",
    "ci/d09_original_gate.py": "fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
    "ci/original_sample_table.py": "85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
}


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def regular(root, name):
    rel = Path(name)
    require(not rel.is_absolute() and ".." not in rel.parts, "unsafe relative input")
    target = root
    for part in rel.parts:
        target = target / part
        require(not target.is_symlink(), "linked patch input: " + str(name))
    fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= 2 << 20,
                "unsafe patch input: " + str(name))
        content = stream.read()
        after = os.fstat(fd)
        require(len(content) == after.st_size == info.st_size and
                after.st_mtime_ns == info.st_mtime_ns, "changed patch input")
        return content


def check_files(root, hashes):
    for name, sha in hashes.items():
        require(digest(regular(root, name)) == sha, "exact input drift: " + str(name))


def git(root, *args):
    return sp.check_output(["git", *args], cwd=root)


def paths(raw):
    return {p.decode("ascii") for p in raw.split(b"\0") if p}


def check_patch(root):
    check_files(root, {PATCH: PATCH_SHA})
    raw = git(root, "apply", "--numstat", "-z", str(PATCH))
    names = []
    for row in raw.split(b"\0"):
        if row:
            fields = row.split(b"\t")
            require(len(fields) == 3 and fields[0].isdigit() and fields[1].isdigit(),
                    "patch contains non-text or redirected path")
            names.append(fields[-1].decode("ascii"))
    require(len(names) == len(PRE) and set(names) == PRE.keys(), "exact four patch paths required")
    require(not git(root, "apply", "--summary", str(PATCH)), "patch type/mode change")


def check_checkout(root):
    require(Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve() == root.resolve(),
            "run from repository root")
    branch = sp.run(["git", "symbolic-ref", "-q", "HEAD"], cwd=root, capture_output=True)
    require(branch.returncode == 1, "detached disposable checkout required")
    require(not git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all"),
            "clean disposable checkout required")
    require(not (root / "citation-proof").exists() and not (root / "citation-proof").is_symlink(),
            "existing evidence directory")
    require(not git(root, "diff", "--name-only", BASE, "HEAD", "--", *PRODUCT),
            "formal product differs from reviewed combined baseline")
    for name, sha in PRE.items():
        require(digest(git(root, "show", "HEAD:" + name)) == sha, "committed preimage drift: " + name)


def prepare(root, *, apply=False):
    check_checkout(root)
    check_files(root, PRE)
    check_files(root, SUPPORT)
    check_patch(root)
    git(root, "apply", "--check", "--whitespace=error", str(PATCH))
    if not apply:
        return
    git(root, "apply", "--whitespace=error", str(PATCH))
    check_files(root, POST)
    check_files(root, SUPPORT)
    require(paths(git(root, "diff", "HEAD", "--name-only", "-z")) == PRE.keys(),
            "unexpected worktree patch scope")
    require(not git(root, "diff", "HEAD", "--name-only", "--diff-filter=ADRT", "-z"),
            "unexpected changed file type")
    require(not git(root, "diff", "HEAD", "--name-only", "--", *PRODUCT),
            "formal product must remain unmodified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "apply-disposable"))
    args = parser.parse_args()
    prepare(Path.cwd(), apply=args.action == "apply-disposable")
    print("CANCEL_DESELECT_" + ("PATCH_POSTIMAGES_OK" if args.action == "apply-disposable" else "PREIMAGES_OK"))
