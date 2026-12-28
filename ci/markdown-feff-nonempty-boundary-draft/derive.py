"""Exact source-only extraction and reversible scalar non-empty gate; no native."""
import argparse, hashlib, subprocess as sp
from pathlib import Path
REF = "eefa510a377c19fa2495d66bb46d04f649c43205"
WORKFLOW = ".github/workflows/duo-markdown-snapshot-admission-apple-v1.yml"
WORKFLOW_SHA = "1d98f1e868d7c0a820eb628098954a51ed15e9fccf94bc61ccb9ac6ea41c0be1"
PARSER = "ci/markdown-local-preview-draft/MarkdownPreview.swift"
PARSER_SHA = "e6a23928eae7da1772e00381217f61f98760534fe173d3d3c5e3aeed4ac6fd20"
OLD_SHA = "8c46c60f14cd22eeb4adf65c0bafb4c051f1a179f2721a193bb2afc58bc96a1b"
NEW_SHA = "3423cf4bf8c2f6cbb3ead2355d62fec08d024ee02c7e870f7f20cf86831f5bc6"
BEFORE = b"        guard !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return .emptyContent }\n"
AFTER = b"""        guard text.unicodeScalars.contains(where: {
            !CharacterSet.whitespacesAndNewlines.contains($0) && $0.value != 0xFEFF
        }) else { return .emptyContent }
"""
START = b"          cat > MarkdownSnapshotAdmission.swift <<'SWIFT_SOURCE'\n"
END = b"\n          SWIFT_SOURCE\n"
def need(ok, why):
    if not ok:
        raise ValueError(why)
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def git(repo, *args):
    return sp.check_output(["git", "--no-replace-objects", "-C", str(repo), *args], timeout=30)
def exact(repo, path, digest):
    row = git(repo, "ls-tree", REF, "--", path)
    need(row.startswith(b"100644 blob ") and row.endswith(b"\t" + path.encode() + b"\n"), "exact source mode/path")
    raw = git(repo, "show", REF + ":" + path)
    need(sha(raw) == digest, "exact frozen source bytes")
    return raw
def derive(repo):
    repo = Path(repo).resolve()
    need(git(repo, "rev-parse", REF + "^{commit}").decode().strip() == REF, "exact workflow commit")
    workflow = exact(repo, WORKFLOW, WORKFLOW_SHA)
    parser = exact(repo, PARSER, PARSER_SHA)
    need(workflow.count(START) == 1 and workflow.count(END) == 1, "unique embedded source")
    lines = workflow.split(START, 1)[1].split(END, 1)[0].split(b"\n")
    need(all(line.startswith(b"          ") or line == b"" for line in lines), "exact embedded indentation")
    old = b"\n".join(line[10:] for line in lines) + b"\n"
    need(sha(old) == OLD_SHA and old.count(BEFORE) == 1 and AFTER not in old, "exact actual helper and unique rule")
    needle = b"!CharacterSet.whitespacesAndNewlines.contains($0) && $0.value != 0xFEFF"
    need(parser.count(needle) == 1 and AFTER.count(needle) == 1, "same mature scalar non-empty rule")
    new = old.replace(BEFORE, AFTER, 1)
    need(sha(new) == NEW_SHA and new.count(AFTER) == 1 and new.replace(AFTER, BEFORE, 1) == old, "exact reversible successor")
    return {"MarkdownSnapshotAdmission.swift": new, "MarkdownPreview.swift": parser}
if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("repo", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    repo, out = a.repo.resolve(), a.out.resolve()
    need(not out.exists() and out.parent.is_dir() and not out.is_relative_to(repo) and not repo.is_relative_to(out), "fresh disjoint synthetic source folder")
    files = derive(repo)
    out.mkdir(mode=0o700)
    for name, raw in files.items():
        with (out / name).open("xb") as f:
            f.write(raw)
    print("MARKDOWN FEFF SOURCE ONLY EXACT REVERSIBLE")
