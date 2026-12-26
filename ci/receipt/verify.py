"""Offline receipt validation; no network, plaintext output or archive extraction."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tarfile
import tempfile
import zipfile

MIB = 1024 * 1024
MAX_CIPHER = 4 * 1024 * MIB
MAX_MEMBER = 1024 * MIB
MAX_MANIFEST = 64 * 1024
D09 = {"01-export.mp4", "02-import.mp4", "run.log", "toolchain.txt", "phone.json",
       "displays.txt", "clips.jsonl", "checks.json", "summary.json", "pts.txt"}
DUO_TRANSITION = D09 | {
    "03-transition-inner.mp4", "03-transition-cover.mp4", "cover-attachment.json", "media.json",
    "transition-outer-ready.json", "transition-outer-before.json", "transition-inner.json",
    "transition-inner-controls.json", "transition-outer-after.json", "transition-outer-controls.json",
    "transition-outer-final.json", "transition-unfold-request.json", "transition-fold-request.json"
}
DOCX_PROVENANCE = {
    "01-provenance.mp4", "run.log", "toolchain.txt", "phone.json", "displays.txt",
    "clips.jsonl", "stages.jsonl", "summary.json", "pts.txt", "cleanup.json",
    "recorder.log"
}
AB = {a + s for a in ("A", "B") for s in (".json", ".mp4", ".pts")}
START_B = {"B.json", "B.mp4", "B.pts"}


class ReceiptError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise ReceiptError(message)


def sha_ok(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def parse_json(raw):
    return json.loads(raw, object_pairs_hook=unique_pairs)


def hash_stream(stream, maximum, target=None):
    digest = hashlib.sha256()
    total = 0
    while True:
        chunk = stream.read(MIB)
        if not chunk:
            break
        total += len(chunk)
        require(total <= maximum, "size bound")
        digest.update(chunk)
        if target is not None:
            target.write(chunk)
    return total, digest.hexdigest()


def validate_zip(path, zip_sha, cipher_sha, member, cipher):
    require(sha_ok(zip_sha) and sha_ok(cipher_sha), "invalid expected digest")
    with Path(path).open("rb") as f:
        _, actual = hash_stream(f, MAX_CIPHER + MIB)
        require(actual == zip_sha, "outer archive digest mismatch")
        f.seek(0)
        with zipfile.ZipFile(f) as archive:
            infos = archive.infolist()
            require(len(infos) == 1, "expected exactly one ZIP entry")
            info = infos[0]
            mode = info.external_attr >> 16
            require(info.filename == member and not info.is_dir() and
                    stat.S_IFMT(mode) in (0, stat.S_IFREG) and not info.flag_bits & 1,
                    "unexpected ZIP entry")
            require(0 < info.file_size <= MAX_CIPHER, "cipher size bound")
            with archive.open(info) as source:
                n, actual = hash_stream(source, MAX_CIPHER, cipher)
            require(n == info.file_size and actual == cipher_sha, "cipher digest mismatch")
    cipher.seek(0)
    require(cipher.read(31) == b"age-encryption.org/v1\n-> X25519", "not an age X25519 object")
    cipher.seek(0)


def check_probe(stream, run, commit, repo, expected_payload):
    raw = stream.read(64 * 1024 + 1)
    require(len(raw) <= 64 * 1024, "probe size bound")
    obj = parse_json(raw)
    require(isinstance(obj, dict) and set(obj) == {"kind", "repo", "run", "commit", "sha256", "payload"},
            "unexpected probe schema")
    require((obj["kind"], obj["repo"], obj["run"], obj["commit"]) ==
            ("random-probe-v1", repo, run, commit), "probe identity mismatch")
    payload = base64.b64decode(obj["payload"], validate=True)
    require(len(payload) == 4096 and sha_ok(obj["sha256"]), "invalid probe payload")
    actual = hashlib.sha256(payload).hexdigest()
    require(actual == obj["sha256"] and
            (expected_payload is None or actual == expected_payload), "probe payload digest mismatch")


def check_bundle(stream, run, commit, allowed):
    files = {}
    manifest = None
    seen = set()
    total = 0
    with tarfile.open(fileobj=stream, mode="r|") as archive:
        for entry in archive:
            name = entry.name
            require(name in allowed or name == "manifest.json", "unexpected TAR entry")
            require(name not in seen and entry.type == tarfile.REGTYPE and not entry.linkname,
                    "duplicate or unsafe TAR entry")
            seen.add(name)
            require(0 < entry.size <= (MAX_MANIFEST if name == "manifest.json" else MAX_MEMBER),
                    "member size bound")
            total += entry.size
            require(total <= MAX_CIPHER, "bundle size bound")
            f = archive.extractfile(entry)
            require(f is not None, "unreadable member")
            if name == "manifest.json":
                raw = f.read(MAX_MANIFEST + 1)
                require(len(raw) == entry.size, "truncated manifest")
                manifest = parse_json(raw)
            else:
                count, digest = hash_stream(f, MAX_MEMBER)
                require(count == entry.size, "truncated member")
                files[name] = {"bytes": count, "sha256": digest}
    require(isinstance(manifest, dict) and files, "missing manifest or evidence")
    require(set(manifest) == {"version", "result", "run", "commit", "files", "missing"},
            "unexpected manifest schema")
    require((manifest["version"], manifest["run"], manifest["commit"]) ==
            ("D09-1", run, commit), "manifest identity mismatch")
    require(manifest["result"] in ("pass", "fail"), "unknown outcome")
    missing = manifest["missing"]
    require(isinstance(missing, list) and all(isinstance(x, str) for x in missing)
            and len(set(missing)) == len(missing), "invalid missing list")
    require(set(missing) == allowed - set(files), "incomplete coverage declaration")
    require(manifest["result"] != "pass" or not missing, "pass receipt missing evidence")
    require(manifest["files"] == files, "manifest content digest mismatch")
    return manifest["result"]


def verify(path, zip_sha, cipher_sha, kind, run, commit, identity, age, repo, expected_payload=None):
    require(re.fullmatch(r"[0-9]{1,20}", run) and re.fullmatch(r"[0-9a-f]{40}", commit),
            "invalid run or commit")
    require(kind in ("probe", "d09", "start-ab", "start-b", "duo-transition", "docx-provenance"), "unknown receipt kind")
    require(expected_payload is None or (kind == "probe" and sha_ok(expected_payload)),
            "invalid expected probe digest")
    member = "probe.age" if kind == "probe" else "object.age"
    # Cipher and plaintext live only in anonymous temporary files. They are
    # never extracted to an output path, printed, or placed in the repository.
    with tempfile.TemporaryFile(buffering=0) as cipher, tempfile.TemporaryFile(buffering=0) as plain:
        validate_zip(path, zip_sha, cipher_sha, member, cipher)
        p = subprocess.run([age, "--decrypt", "-i", str(identity)], stdin=cipher,
                           stdout=plain, stderr=subprocess.DEVNULL, timeout=180)
        require(p.returncode == 0, "decryption/authentication failed")
        require(0 < plain.tell() <= MAX_CIPHER, "plaintext size bound")
        plain.seek(0)
        if kind == "probe":
            check_probe(plain, run, commit, repo, expected_payload)
            return "synthetic"
        return check_bundle(plain, run, commit, {"d09": D09, "start-ab": AB, "start-b": START_B, "duo-transition": DUO_TRANSITION, "docx-provenance": DOCX_PROVENANCE}[kind])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    for flag in ("zip-sha", "cipher-sha", "run", "commit", "identity"):
        parser.add_argument("--" + flag, required=True)
    parser.add_argument("--kind", required=True, choices=("probe", "d09", "start-ab", "start-b", "duo-transition", "docx-provenance"))
    parser.add_argument("--repo", default="jinzhx2026/duo-reader")
    parser.add_argument("--age", default="age")
    parser.add_argument("--expected-payload-sha")
    args = parser.parse_args(argv)
    try:
        outcome = verify(args.archive, args.zip_sha, args.cipher_sha, args.kind,
                         args.run, args.commit, args.identity, args.age, args.repo,
                         args.expected_payload_sha)
    except (ReceiptError, OSError, ValueError, TypeError, KeyError, EOFError,
            tarfile.TarError, zipfile.BadZipFile, subprocess.SubprocessError):
        # No subprocess stderr, archive filenames, plaintext or secrets in logs.
        print("PRIVATE RECEIPT REJECTED")
        return 1
    print("PRIVATE RECEIPT VERIFIED", args.kind, outcome)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
