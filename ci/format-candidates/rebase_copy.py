"""Rebase previously compiled format candidates onto the native-verified copy picker.

Never changes the live checkout: the historic and integrated commits are pinned.
The derived patches are independent inputs to a new native compile and UI test,
not a claim that the historical compile covers the integrated product.
"""
import argparse
import hashlib
import subprocess as sp
import tempfile
from pathlib import Path

import check

HISTORIC = "56e6b4cc25dffb68315c9ddfe0fe4275754ab717"
INTEGRATED = "de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
SHELF = "DuoReader/PersonalShelf.swift"
OLD_SHA = "750178e55b4d931ca6598d8ea9b68a0996a214d7619df8d87c99f27d988c5871"
NEW_SHA = "1b9555becbbe838f5ccf274f44d3ba9f5723f8e8de6157dbc7f0ee904f08c6e5"
OLD = b"        let picker = UIDocumentPickerViewController(forOpeningContentTypes: types, asCopy: false)\n"
NEW = OLD.replace(b"false", b"true")
HEADER = ("diff --git a/" + SHELF + " b/" + SHELF + "\n").encode()


def copy_picker(body):
    check.require(body.count(OLD) == 1 and NEW not in body, "picker line drift")
    return body.replace(OLD, NEW)


def git_blob_id(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest().encode()


def adapt_patch(patch, old_base, old_result):
    # Only the known picker section may change: its context line and Git index IDs.
    check.require(patch.count(HEADER) == 1, "picker patch section missing/duplicate")
    prefix, section = patch.split(HEADER)
    shelf, sep, rest = section.partition(b"\ndiff --git ")
    check.require(shelf.count(b" " + OLD) == 1 and b" " + NEW not in shelf,
                  "picker context drift")
    old_idx = b"index " + git_blob_id(old_base)[:7] + b".." + git_blob_id(old_result)[:7] + b" 100644\n"
    new_idx = b"index " + git_blob_id(copy_picker(old_base))[:7] + b".." + git_blob_id(copy_picker(old_result))[:7] + b" 100644\n"
    check.require(shelf.count(old_idx) == 1, "picker patch index drift")
    return prefix + HEADER + shelf.replace(old_idx, new_idx).replace(b" " + OLD, b" " + NEW) + sep + rest


def verify(repo, ref, root):
    check.git(repo, "merge-base", "--is-ancestor", HISTORIC, INTEGRATED)
    check.git(repo, "merge-base", "--is-ancestor", INTEGRATED, ref)
    scope = check.git(repo, "diff", "--name-only", HISTORIC, INTEGRATED, "--", *check.SCOPE)
    check.require(scope.decode().splitlines() == [SHELF], "integrated product scope drift")
    old = check.blob(repo, HISTORIC, SHELF)
    new = check.blob(repo, INTEGRATED, SHELF)
    check.require(check.digest(old) == OLD_SHA and check.digest(new) == NEW_SHA and copy_picker(old) == new,
                  "integrated picker drift")
    check.require(not check.git(repo, "diff", "--name-only", INTEGRATED, ref, "--", *check.SCOPE),
                  "new product drift requires review")
    results = {}
    for name, spec in (("pdf", check.PDF), ("docx", check.DOCX)):
        for path in (spec["patch"], *spec["fix"]):
            check.require(check.blob(repo, HISTORIC, path) == check.blob(repo, ref, path),
                          "historical candidate or fixture drift: " + path)
        historic = root / (name + "-historic")
        check.verify_candidate(repo, HISTORIC, spec, historic)
        rebased = adapt_patch(check.blob(repo, HISTORIC, spec["patch"]), old, (historic / SHELF).read_bytes())
        p = root / (name + "-copy.patch")
        p.write_bytes(rebased)
        dest = root / (name + "-copy")
        dest.mkdir()
        for path in sorted(spec["files"] - spec["new"]):
            f = dest / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(check.blob(repo, ref, path))
        rows = check.git(dest, "apply", "--numstat", "-z", str(p)).split(b"\0")
        touched = {r.split(b"\t", 2)[-1].decode() for r in rows if r}
        check.require(touched == spec["files"], "rebased path set drift")
        check.git(dest, "apply", "--check", "--whitespace=error", str(p))
        check.git(dest, "apply", "--whitespace=error", str(p))
        actual = {str(x.relative_to(dest)) for x in dest.rglob("*") if x.is_file()}
        check.require(actual == spec["files"], "rebased output paths drift")
        for path in sorted(actual):
            expected = (historic / path).read_bytes()
            if path == SHELF:
                expected = copy_picker(expected)
            check.require((dest / path).read_bytes() == expected, "rebased postimage drift: " + path)
        results[name] = rebased
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--ref", required=True)
    parser.add_argument("--out", type=Path, help="Optional NEW directory for independent derived patches")
    args = parser.parse_args(argv)
    try:
        repo = Path(args.repo).resolve()
        ref = check.resolve(repo, args.ref)
        with tempfile.TemporaryDirectory() as folder:
            results = verify(repo, ref, Path(folder))
        if args.out is not None:
            args.out.mkdir()
            for name, patch in results.items():
                with (args.out / (name + "-copy.patch")).open("xb") as f:
                    f.write(patch)
        print("PINNED PRODUCT", ref)
        for name, patch in results.items():
            print(name.upper(), "rebased patch SHA-256", check.digest(patch))
        print("STATIC ONLY; separately recompile and test native Files on 27.3")
        return 0
    except (check.Drift, OSError, ValueError, sp.SubprocessError) as e:
        print("COPY REBASE GATE FAILED:", e)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
