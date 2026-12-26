"""Static draft-only Share and OS URL type routing gate; no Swift or native UI."""
from pathlib import Path
import argparse
import hashlib
import subprocess
import tempfile

PATCH_SHA = "03b95d493238d00ba55bb4283a0d84c32925eae6c9f555efa5a7ad2e35114762"
PRE = {
    'Config/Inbox.swift': 'c11e77d3ce51188c86ffce43358a404d9793eaab15be811c7998fc3278f4a0c7',
    'DuoReader/PersonalShelf.swift': 'baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89',
    'Share/ShareViewController.swift': '0f5c604dd93a336bda2ee0c583dfd573f0858de324ea23cdb29b764f6ec8462f',
    'project.yml': '2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82',
}
POST = {
    'Config/Inbox.swift': '50a9a6363b6ac680131f91105a9dafc9e591e15e978f82c4eeb240d6ef015c6f',
    'DuoReader/PersonalShelf.swift': '8da7fd6e518acd403e32346abd1b5502801328211a457e08affdf977fe38662b',
    'Share/ShareViewController.swift': '43df75b0dae8374166f3bdaef059715b7e3d64185a44144c3c008a4fb9d585f1',
    'project.yml': '07e488bbd76515d3b5b94f37ab8b09970585468bd79a998194aef586265ac6b1',
}
TYPES = ("org.idpf.epub-container", "public.plain-text", "com.adobe.pdf",
         "org.openxmlformats.wordprocessingml.document")
ALIASES = ("public.utf8-plain-text", "public.utf16-plain-text", "public.utf16-external-plain-text")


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
        require("UTI-CONFORMS-TO" not in config and all(('ANY $attachment.registeredTypeIdentifiers == "' + item + '"') in config for item in TYPES + ALIASES), "share declaration drift")
        require("extensionItems.@count == 1" in config and "$item.attachments.@count == 1" in config,
                "share attachment limit")
    print("SHARE ROUTE STATIC DRAFT ONLY")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--patch", default=Path(__file__).with_name("route.patch"), type=Path)
    args = parser.parse_args()
    verify(args.root.resolve(), args.patch.resolve())
