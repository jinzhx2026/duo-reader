"""Static draft-only Share and OS URL type routing gate; no Swift or native UI."""
from pathlib import Path
import argparse
import hashlib
import subprocess
import tempfile

PATCH_SHA = "e1b8a8468ff22b9c3410a2358a1df9c9c322a959c98c9b97490d88c5f7dd1a5d"
PRE = {
    "Config/Inbox.swift": "c11e77d3ce51188c86ffce43358a404d9793eaab15be811c7998fc3278f4a0c7",
    "DuoReader/PersonalShelf.swift": "baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89",
    "Share/ShareViewController.swift": "0f5c604dd93a336bda2ee0c583dfd573f0858de324ea23cdb29b764f6ec8462f",
    "project.yml": "2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82",
}
POST = {
    "Config/Inbox.swift": "7174eedeeb0b5937f428c1efe3bc88e1df60ffb37595894fa4ecc0a493878881",
    "DuoReader/PersonalShelf.swift": "8da7fd6e518acd403e32346abd1b5502801328211a457e08affdf977fe38662b",
    "Share/ShareViewController.swift": "afe0780758a26671fbacc0c2723eb91b1d5c906b8161e3d7a92df168aa8a59e8",
    "project.yml": "1428d5e2c67034d6ade1dc04667c409841f2f0185833878b05a605b0c49d9850",
}
TYPES = ("org.idpf.epub-container", "public.plain-text", "com.adobe.pdf",
         "org.openxmlformats.wordprocessingml.document")


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def verify_paths(root, pins):
    for name, sha in pins.items():
        path = root / name
        require(path.is_file() and not path.is_symlink() and
                hashlib.sha256(path.read_bytes()).hexdigest() == sha, "route input/output drift: " + name)


def verify(root, patch):
    verify_paths(root, PRE)
    require(hashlib.sha256(patch.read_bytes()).hexdigest() == PATCH_SHA, "route patch drift")
    with tempfile.TemporaryDirectory() as td:
        target = Path(td)
        for name in PRE:
            output = target / name
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes((root / name).read_bytes())
        def git(*args):
            return subprocess.check_output(["git", "-C", str(target), *args], timeout=20)
        rows = git("apply", "--numstat", "-z", str(patch)).split(b"\0")
        require({r.split(b"\t", 2)[-1].decode() for r in rows if r} == set(POST), "route patch path drift")
        git("apply", "--check", "--whitespace=error", str(patch))
        git("apply", "--whitespace=error", str(patch))
        verify_paths(target, POST)
        require({str(p.relative_to(target)) for p in target.rglob("*") if p.is_file()} == set(POST),
                "extra route output")
        config = (target / "project.yml").read_text()
        require("LSItemContentTypes: [" + ", ".join(TYPES) + "]" in config, "OS declaration drift")
        require(all(('UTI-CONFORMS-TO "' + item + '"') in config for item in TYPES), "share declaration drift")
        require("extensionItems.@count == 1" in config and "$item.attachments.@count == 1" in config,
                "share attachment limit")
    print("SHARE ROUTE STATIC DRAFT ONLY")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--patch", default=Path(__file__).with_name("route.patch"), type=Path)
    args = parser.parse_args()
    verify(args.root.resolve(), args.patch.resolve())
