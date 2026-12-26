import base64
import hashlib
import io
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from verify import AB, D09, DOCX_PROVENANCE, DUO_TRANSITION, START_B, ReceiptError, check_bundle, check_probe, validate_zip, verify

RUN = "987"
COMMIT = "a" * 40
REPO = "jinzhx2026/duo-reader"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def probe():
    payload = b"synthetic-only!" * 256
    payload = (payload + b"x" * 4096)[:4096]
    return dict(kind="random-probe-v1", repo=REPO, run=RUN, commit=COMMIT,
                payload=base64.b64encode(payload).decode(), sha256=sha(payload))

def data(obj):
    return json.dumps(obj).encode()

def tar(files, manifest, extras=()):
    result = io.BytesIO()
    with tarfile.open(fileobj=result, mode="w") as ar:
        for name, raw in [*files.items(), ("manifest.json", data(manifest)), *extras]:
            item = tarfile.TarInfo(name)
            item.size = len(raw)
            ar.addfile(item, io.BytesIO(raw))
    result.seek(0)
    return result

def manifest(files, permitted, outcome="pass"):
    return dict(version="D09-1", run=RUN, commit=COMMIT, result=outcome,
                files={name: dict(bytes=len(raw), sha256=sha(raw)) for name, raw in files.items()},
                missing=sorted(permitted-set(files)))

class ReceiptTests(unittest.TestCase):
    def test_probe(self):
        p = probe()
        check_probe(io.BytesIO(data(p)), RUN, COMMIT, REPO, p["sha256"])

    def test_probe_different_run(self):
        with self.assertRaises(ReceiptError):
            check_probe(io.BytesIO(data(probe())), "988", COMMIT, REPO, None)

    def test_probe_source_digest(self):
        with self.assertRaises(ReceiptError):
            check_probe(io.BytesIO(data(probe())), RUN, COMMIT, REPO, "f"*64)

    def test_duplicate_json_key(self):
        p = data(probe()).replace(b'"run":', b'"run":"x","run":')
        with self.assertRaises(ReceiptError):
            check_probe(io.BytesIO(p), RUN, COMMIT, REPO, None)

    def test_two_bundle_types(self):
        for permitted in (D09, AB, DUO_TRANSITION, DOCX_PROVENANCE):
            files = {name: b"fake proof" for name in permitted}
            self.assertEqual(check_bundle(tar(files, manifest(files, permitted)), RUN, COMMIT, permitted), "pass")

    def test_single_b_never_counts_as_pair(self):
        files = {name: b"synthetic test only" for name in START_B}
        own = manifest(files, START_B)
        self.assertEqual(check_bundle(tar(files,own), RUN, COMMIT, START_B), "pass")
        with self.assertRaises(ReceiptError):
            check_bundle(tar(files,own), RUN, COMMIT, AB)
        fail={"B.json":b"synthetic failed diagnostic"}
        self.assertEqual(check_bundle(tar(fail,manifest(fail,START_B,"fail")),RUN,COMMIT,START_B),"fail")
        with self.assertRaises(ReceiptError):
            check_bundle(tar(fail,manifest(fail,START_B,"fail"),[("A.json",b"other arm")]),RUN,COMMIT,START_B)

    def test_docx_provenance_distinct_allowlist(self):
        files = {name: b"synthetic fixture" for name in DOCX_PROVENANCE}
        own = manifest(files, DOCX_PROVENANCE)
        self.assertEqual(check_bundle(tar(files, own), RUN, COMMIT, DOCX_PROVENANCE), "pass")
        for other in (D09, DUO_TRANSITION, AB, START_B):
            with self.assertRaises(ReceiptError):
                check_bundle(tar(files, own), RUN, COMMIT, other)
        transition = {name: b"synthetic transition" for name in DUO_TRANSITION}
        with self.assertRaises(ReceiptError):
            check_bundle(tar(transition, manifest(transition, DUO_TRANSITION)), RUN, COMMIT, DOCX_PROVENANCE)

    def test_docx_provenance_verify_kind_route(self):
        # Synthetic authentication response tests exact kind routing without an
        # actual key, plaintext file export, or age invocation.
        files = {name: b"synthetic fixture" for name in DOCX_PROVENANCE}
        raw = tar(files, manifest(files, DOCX_PROVENANCE)).read()
        cipher = b"age-encryption.org/v1\n-> X25519 dummy"
        def fake_decrypt(args, **kwargs):
            kwargs["stdout"].write(raw)
            return subprocess.CompletedProcess(args, 0)
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d) / "test.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("object.age", cipher)
            args = (archive, sha(archive.read_bytes()), sha(cipher))
            with patch("verify.subprocess.run", side_effect=fake_decrypt):
                self.assertEqual(verify(*args, "docx-provenance", RUN, COMMIT,
                                        "synthetic-no-key", "age", REPO), "pass")
                with self.assertRaises(ReceiptError):
                    verify(*args, "duo-transition", RUN, COMMIT,
                           "synthetic-no-key", "age", REPO)

    def test_docx_provenance_partial_failure_only(self):
        files = {"run.log": b"synthetic failure"}
        self.assertEqual(check_bundle(tar(files, manifest(files, DOCX_PROVENANCE, "fail")),
                                      RUN, COMMIT, DOCX_PROVENANCE), "fail")
        with self.assertRaises(ReceiptError):
            check_bundle(tar(files, manifest(files, DOCX_PROVENANCE)), RUN, COMMIT, DOCX_PROVENANCE)
        with self.assertRaises(ReceiptError):
            check_bundle(tar(files, manifest(files, DOCX_PROVENANCE, "fail"),
                             [("Phone.xcresult", b"not permitted")]), RUN, COMMIT, DOCX_PROVENANCE)

    def test_failed_receipt_preserves_outcome(self):
        files = {"run.log": b"synthetic"}
        self.assertEqual(check_bundle(tar(files, manifest(files, D09, "fail")), RUN, COMMIT, D09), "fail")

    def test_pass_with_missing_file(self):
        files = {"run.log": b"synthetic"}
        with self.assertRaises(ReceiptError):
            check_bundle(tar(files, manifest(files, D09)), RUN, COMMIT, D09)

    def test_wrong_file_hash(self):
        files = {"run.log": b"synthetic"}
        m = manifest(files, D09, "fail")
        m["files"]["run.log"]["sha256"] = "0"*64
        with self.assertRaises(ReceiptError):
            check_bundle(tar(files, m), RUN, COMMIT, D09)

    def test_unexpected_or_duplicate_member(self):
        files = {"run.log": b"synthetic"}
        for extra in ("../private", "run.log"):
            with self.assertRaises(ReceiptError):
                check_bundle(tar(files, manifest(files, D09, "fail"), [(extra,b"oops")]), RUN, COMMIT, D09)

    def test_wrong_commit(self):
        files = {"run.log": b"synthetic"}
        with self.assertRaises(ReceiptError):
            check_bundle(tar(files, manifest(files, D09, "fail")), RUN, "b"*40, D09)

    def test_zip_checks(self):
        cipher = b"age-encryption.org/v1\n-> X25519 dummy"
        with tempfile.TemporaryDirectory() as d:
            filepath = Path(d)/"proof.zip"
            for entries in ([("object.age", cipher)], [("object.age", cipher), ("extra", b"x")],
                            [("../object.age", cipher)]):
                with zipfile.ZipFile(filepath,"w") as ar:
                    for name, raw in entries:
                        ar.writestr(name, raw)
                outer = sha(filepath.read_bytes())
                if len(entries)==1 and entries[0][0]=="object.age":
                    out=io.BytesIO()
                    validate_zip(filepath,outer,sha(cipher),"object.age",out)
                    for bad_outer,bad_cipher in (("0"*64, sha(cipher)),(outer,"0"*64)):
                        with self.assertRaises(ReceiptError):
                            validate_zip(filepath,bad_outer,bad_cipher,"object.age",io.BytesIO())
                else:
                    with self.assertRaises(ReceiptError):
                        validate_zip(filepath,outer,sha(cipher),"object.age",io.BytesIO())

    @unittest.skipUnless(os.environ.get("AGE_BIN") and os.environ.get("AGE_KEYGEN"), "age tools not provided")
    def test_actual_age_synthetic_round_trip(self):
        age, keygen = os.environ["AGE_BIN"], os.environ["AGE_KEYGEN"]
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d); ident=folder/"receiver.key"; other=folder/"wrong.key"
            for key in (ident,other):
                subprocess.run([keygen,"-o",str(key)],check=True,stderr=subprocess.DEVNULL)
            recipient=subprocess.check_output([keygen,"-y",str(ident)],text=True).strip()
            p=probe()
            cipher=subprocess.check_output([age,"--encrypt","-r",recipient],input=data(p))
            archive=folder/"probe.zip"
            with zipfile.ZipFile(archive,"w") as ar:
                ar.writestr("probe.age",cipher)
            args=(archive,sha(archive.read_bytes()),sha(cipher),"probe",RUN,COMMIT)
            self.assertEqual(verify(*args,ident,age,REPO,p["sha256"]),"synthetic")
            with self.assertRaises(ReceiptError):
                verify(*args,other,age,REPO,p["sha256"])

    @unittest.skipUnless(os.environ.get("AGE_BIN") and os.environ.get("AGE_KEYGEN"), "age tools not provided")
    def test_existing_d09_sealer_round_trip(self):
        age, keygen = os.environ["AGE_BIN"], os.environ["AGE_KEYGEN"]
        spec = importlib.util.spec_from_file_location("d09_seal", Path(__file__).resolve().parents[1] / "d09" / "seal.py")
        sealer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sealer)
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            ident = folder / "receiver.key"
            subprocess.run([keygen,"-o",str(ident)],check=True,stderr=subprocess.DEVNULL)
            recipient = subprocess.check_output([keygen,"-y",str(ident)],text=True).strip()
            for kind, allowed in (("d09", D09), ("start-ab", AB), ("duo-transition", DUO_TRANSITION), ("docx-provenance", DOCX_PROVENANCE)):
                fixture = folder / kind
                fixture.mkdir()
                for name in allowed:
                    (fixture / name).write_bytes(b"synthetic, not a project recording")
                sealer.ALLOWED = tuple(sorted(allowed))
                raw = io.BytesIO()
                sealer.pack(fixture, raw, "pass", RUN, COMMIT)
                cipher = subprocess.check_output([age,"--encrypt","-r",recipient],input=raw.getvalue())
                archive = folder / (kind + ".zip")
                with zipfile.ZipFile(archive,"w") as ar:
                    ar.writestr("object.age",cipher)
                self.assertEqual(verify(archive,sha(archive.read_bytes()),sha(cipher),kind,
                                        RUN,COMMIT,ident,age,REPO),"pass")

if __name__ == "__main__":
    unittest.main()
