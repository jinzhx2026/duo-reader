"""Offline drift gate for the two separately built 27.3 import candidates.

Reads pinned Git objects, never the working tree. Applies each candidate to its own
temporary directory. Does not combine patches, run Swift, or claim UI validation.
"""
import argparse
import base64
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

PDF_BASE = "fbc0e775c05521dbcf2e34fbdea294fbe5fb4008"
DOCX_BASE = "0b7bc3c796b09d9c8ba4d0db48192e56ad5e8d05"
SCOPE = ("DuoReader", "Config", "DuoReaderUITests", "Share", "project.yml")
PDF = {
    "base": PDF_BASE,
    "patch": "ci/pdf-sdk273/PDF-76b6087.patch",
    "patch_sha": "1de49ad0b239b6571b70287f623720776dc0b531532e0eca4248c9cc603fd1ae",
    "files": {"Config/Inbox.swift", "DuoReader/CollectionStore.swift", "DuoReader/PDFVolume.swift",
              "DuoReader/PersonalShelf.swift", "DuoReader/ShelfView.swift"},
    "new": {"DuoReader/PDFVolume.swift"},
    "fix": {
        "ci/pdf-sdk273/Harbor-text.pdf.b64": "44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2",
        "ci/pdf-sdk273/Harbor-image.pdf.b64": "dcecc5d59705c32a3e84977ed75a716a196e79b97823b71c874b6d867e92aee7",
    },
}
DOCX = {
    "base": DOCX_BASE,
    "patch": "ci/docx-sdk273/DOCX.patch",
    "patch_sha": "68886821335fe174836334b12928bae447abee964837f2d3c3a97b3ad3d20c48",
    "files": {"Config/Inbox.swift", "DuoReader/CollectionStore.swift", "DuoReader/ImportedBook.swift",
              "DuoReader/PersonalShelf.swift"},
    "new": set(),
    "fix": {"ci/docx-sdk273/Harbor.b64": "8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"},
}

class Drift(ValueError):
    pass

def require(ok, message):
    if not ok:
        raise Drift(message)

def git(repo, *args):
    p = sp.run(["git", "-C", str(repo), *args], capture_output=True, timeout=60)
    require(p.returncode == 0, "Git object or check unavailable")
    return p.stdout

def resolve(repo, ref):
    return git(repo, "rev-parse", "--verify", "--end-of-options", ref+"^{commit}").decode().strip()

def blob(repo, ref, path):
    # A single regular tracked object, not a working-tree link.
    row = git(repo, "ls-tree", "-z", ref, "--", path).decode().rstrip("\0")
    require(row.split("\t")[-1] == path and row.startswith(("100644 blob ", "100755 blob ")),
            "missing or nonregular tracked input: "+path)
    return git(repo, "show", ref+":"+path)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def verify_candidate(repo, ref, spec, root):
    base = spec["base"]
    git(repo, "merge-base", "--is-ancestor", base, ref)
    drift = git(repo, "diff", "--name-only", base, ref, "--", *SCOPE)
    require(not drift, "product source differs from compiled baseline; review and recompile")
    patch = blob(repo, ref, spec["patch"])
    require(digest(patch) == spec["patch_sha"], "uncompiled patch bytes")
    for path, expected in spec["fix"].items():
        payload = base64.b64decode(b"".join(blob(repo,ref,path).splitlines()), validate=True)
        require(digest(payload) == expected, "fixture digest mismatch: "+path)
    root.mkdir()
    for path in sorted(spec["files"]-spec["new"]):
        dest = root/path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(blob(repo,ref,path))
    # Patch is known by digest. Verify exact affected path list before applying.
    p = root.parent/(root.name+".patch")
    p.write_bytes(patch)
    rows = git(root,"apply","--numstat","-z",str(p)).split(b"\0")
    touched = {row.split(b"\t",2)[-1].decode() for row in rows if row}
    require(touched == spec["files"], "candidate path set changed")
    git(root, "apply", "--check", "--whitespace=error", str(p))
    git(root, "apply", "--whitespace=error", str(p))
    actual = {str(x.relative_to(root)) for x in root.rglob("*") if x.is_file()}
    require(actual == spec["files"], "unexpected output paths")
    return {path:digest((root/path).read_bytes()) for path in sorted(actual)}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--ref", required=True, help="Explicit commit or ref to verify")
    args=parser.parse_args(argv)
    repo=Path(args.repo).resolve()
    try:
        ref=resolve(repo,args.ref)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            pdf=verify_candidate(repo,ref,PDF,root/"pdf")
            docx=verify_candidate(repo,ref,DOCX,root/"docx")
            shared=sorted(set(pdf)&set(docx))
            require(all(pdf[f]!=docx[f] for f in shared), "unexpected overlapping postimage")
        print("PINNED PRODUCT",ref)
        print("PDF independent patch and 2 fixtures verified")
        print("DOCX independent patch and fixture verified")
        print("SHARED PATHS REQUIRE EXPLICIT MERGE",", ".join(shared))
        print("STATIC ONLY; no product build, launch or UI verification")
        return 0
    except (Drift, OSError, ValueError, sp.SubprocessError) as e:
        print("CANDIDATE DRIFT GATE FAILED:",str(e))
        return 1

if __name__=="__main__":
    raise SystemExit(main())
