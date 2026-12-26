"""Static-only local Files combination; never modifies a source checkout or runs Swift."""
import argparse
from pathlib import Path
import subprocess
import tempfile

import check

BASE = "de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
PATCH = "ci/format-candidates/combined-local.patch"
PATCH_SHA = "ba31fafb2d21cdb2a364df4e014e583549072060c9e9ae90ba2d394ba037cc0b"
NEW = {"DuoReader/PDFVolume.swift"}
POST = {
    "Config/Inbox.swift": "c11e77d3ce51188c86ffce43358a404d9793eaab15be811c7998fc3278f4a0c7",
    "DuoReader/CollectionStore.swift": "3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d",
    "DuoReader/PersonalShelf.swift": "baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89",
    "DuoReader/ImportedBook.swift": "b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f",
    "DuoReader/ShelfView.swift": "1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8",
    "DuoReader/PDFVolume.swift": "8c84c07f334dce8a4dc1eeb6c7649c3cce553dd68cb2c8f315308b96bef85fa3",
}


def verify_outputs(root, expected):
    files = {str(p.relative_to(root)): p for p in root.rglob("*") if p.is_file() or p.is_symlink()}
    check.require(set(files) == set(expected), "combined output path drift")
    for name, path in files.items():
        check.require(path.is_file() and not path.is_symlink() and
                      check.digest(path.read_bytes()) == expected[name], "combined output drift: " + name)


def verify(repo, ref, patch, temp):
    check.require(check.digest(patch) == PATCH_SHA, "combined patch drift")
    check.git(repo, "merge-base", "--is-ancestor", BASE, ref)
    check.require(not check.git(repo, "diff", "--name-only", BASE, ref, "--", *check.SCOPE),
                  "combined base drift")
    root = temp / "candidate"
    root.mkdir()
    for name in sorted(set(POST) - NEW):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(check.blob(repo, ref, name))
    for name in NEW:
        check.require(not check.git(repo, "ls-tree", "-z", ref, "--", name), "combined new path exists")
    p = temp / "candidate.patch"
    p.write_bytes(patch)
    rows = check.git(root, "apply", "--numstat", "-z", str(p)).split(b"\0")
    touched = {r.split(b"\t", 2)[-1].decode() for r in rows if r}
    check.require(touched == set(POST), "combined patch path drift")
    check.git(root, "apply", "--check", "--whitespace=error", str(p))
    check.git(root, "apply", "--whitespace=error", str(p))
    verify_outputs(root, POST)


def verify_integrated(repo, ref, patch):
    """Verify a committed combined product, not an instrumented working tree."""
    check.require(check.digest(patch) == PATCH_SHA, "combined patch drift")
    check.git(repo, "merge-base", "--is-ancestor", BASE, ref)
    raw = check.git(repo, "diff", "--no-renames", "--name-status", "-z", BASE, ref, "--", *check.SCOPE)
    parts = raw.decode().split("\0")
    expected = {(("A" if path in NEW else "M"), path) for path in POST}
    check.require(parts[-1] == "" and len(parts) == 2 * len(expected) + 1 and
                  set(zip(parts[0:-1:2], parts[1:-1:2])) == expected, "integrated product path drift")
    for path, digest in POST.items():
        row = check.git(repo, "ls-tree", "-z", ref, "--", path)
        check.require(row.startswith(b"100644 blob "), "integrated product mode drift: " + path)
        check.require(check.digest(check.blob(repo, ref, path)) == digest, "integrated product digest drift: " + path)
    library = "DuoReader/LibraryView.swift"
    check.require(check.digest(check.blob(repo, ref, library)) ==
                  "34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1",
                  "integrated LibraryView drift")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--ref", required=True)
    parser.add_argument("--integrated", action="store_true", help="check an already committed exact combined product")
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    try:
        ref = check.resolve(repo, args.ref)
        patch = check.blob(repo, ref, PATCH)
        if args.integrated:
            verify_integrated(repo, ref, patch)
            print("COMBINED INTEGRATED SOURCE ONLY", ref, PATCH_SHA)
        else:
            with tempfile.TemporaryDirectory() as folder:
                verify(repo, ref, patch, Path(folder))
            print("COMBINED STATIC ONLY", ref, PATCH_SHA)
        return 0
    except (check.Drift, OSError, ValueError, subprocess.SubprocessError) as e:
        print("COMBINED DRIFT GATE FAILED:", str(e))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
