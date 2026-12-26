"""Offline structure and digest/timeout tests. No actual compiler, device or native media."""
import json
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile
import unittest
from unittest.mock import Mock
import decoder as d


class DecoderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "decoder"
        self.folder.mkdir(mode=0o700)
        self.repo = Path(__file__).resolve().parents[2]
        source = self.root / d.SOURCE
        source.parent.mkdir()
        text=(self.repo/d.SOURCE).read_text()
        text=text.replace('["01-categories", "02-tools"]', '["01-export", "02-import"]')
        text=text.replace("kCVPixelFormatType_32BGRA", "kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange")
        source.write_text(text)
        toolchain=self.root/d.TOOLCHAIN
        toolchain.parent.mkdir()
        toolchain.write_text("\n".join(d.TOOLCHAIN_LINES)+"\n")

    def compile_stub(self, command, cwd, timeout):
        self.assertEqual(command, ["xcrun","swiftc","-O",str(d.SOURCE),"-o",str(self.folder/"decode")])
        self.assertEqual(cwd,self.root)
        self.assertEqual(timeout,300)
        binary=Path(command[-1])
        binary.write_bytes(b"synthetic binary not native")
        binary.chmod(0o700)

    def decode_stub(self, command, cwd, stdout, check, timeout):
        self.assertEqual(command,[str(self.folder/"decode")])
        self.assertEqual(cwd,self.root)
        self.assertTrue(check)
        self.assertEqual(timeout,420)
        stdout.write(b"synthetic pts only")

    def test_exact_native_command_binding_and_exclusive_unmodified_pts(self):
        receipt=d.compile_decoder(self.root,self.folder,self.compile_stub)
        self.assertEqual(receipt["source_sha256"],d.SOURCE_SHA)
        d.decode_originals(self.root,self.folder,self.decode_stub)
        self.assertEqual((self.root/"citation-proof/pts.txt").read_bytes(),b"synthetic pts only")
        with self.assertRaises(FileExistsError):
            d.decode_originals(self.root,self.folder,self.decode_stub)
        with self.assertRaisesRegex(RuntimeError,"not fresh"):
            d.compile_decoder(self.root,self.folder,self.compile_stub)

    def test_timeout_or_compiler_failure_never_creates_binding(self):
        for failure in (sp.TimeoutExpired("swiftc",300),sp.CalledProcessError(1,"swiftc")):
            stub=Mock(side_effect=failure)
            with self.assertRaises(type(failure)):
                d.compile_decoder(self.root,self.folder,stub)
            stub.assert_called_once()
            self.assertFalse((self.folder/"binding.json").exists())
        with self.assertRaises(OSError):
            d.decode_originals(self.root,self.folder,self.decode_stub)
        self.assertFalse((self.root/"citation-proof/pts.txt").exists())

    def test_changed_binary_source_toolchain_and_receipt_reject_before_decode(self):
        d.compile_decoder(self.root,self.folder,self.compile_stub)
        for path in (self.folder/"decode",self.root/d.SOURCE,self.root/d.TOOLCHAIN,self.folder/"binding.json"):
            original=path.read_bytes()
            path.write_bytes(original+b"changed")
            with self.assertRaises((RuntimeError,ValueError)):
                d.decode_originals(self.root,self.folder,self.decode_stub)
            self.assertFalse((self.root/"citation-proof/pts.txt").exists())
            path.write_bytes(original)

    def test_exact_transformation_preserves_capture_and_decoder_gates(self):
        raw=(self.repo/d.RUNNER).read_bytes()
        output=d.transform(raw)
        self.assertEqual(hashlib.sha256(output).hexdigest(),d.RUNNER_POST)
        body=output.decode()
        self.assertLess(body.index("capture-hevc"),body.index("decoder.py compile"))
        self.assertLess(body.index("decoder.py compile"),body.index("PHONE_UDID=$(python3"))
        self.assertLess(body.index('record$suffix'),body.index("decoder.py decode"))
        self.assertLess(body.index("decoder.py decode"),body.index("validate${suffix}-hevc"))
        self.assertEqual(body.replace(d.PREFLIGHT,"").replace(d.NEW,d.OLD).encode(),raw)
        sp.run(["bash","-n"],input=output,check=True)
        with self.assertRaisesRegex(RuntimeError,"runner drift"):
            d.transform(raw+b"\n")

    def test_log_must_bind_one_compile_before_real_ui_and_decode_after_return(self):
        receipt=d.compile_decoder(self.root,self.folder,self.compile_stub)
        payload=json.dumps(receipt)
        log=self.root/"citation-proof/run.log"
        rows=["D09 DECODER_PREFLIGHT_BEGIN","D09 DECODER_PREFLIGHT_OK "+payload,
              "D09 cancel-open-1 123.0","D09 cancel-return-2 234.0",
              "D09 PREFLIGHT_DECODER_EXECUTED "+payload]
        log.write_text("\n".join(rows))
        d.verify_log(self.root)
        for invalid in (rows[1:],rows+[rows[1]], [rows[0],rows[2],rows[1],rows[3],rows[4]],
                        [*rows[:-1],"D09 PREFLIGHT_DECODER_EXECUTED "+json.dumps(dict(receipt,binary_sha256="0"*64))]):
            log.write_text("\n".join(invalid))
            with self.assertRaises(RuntimeError):
                d.verify_log(self.root)

    def test_wrapper_keeps_generic_encoded_sample_gate_after_new_runner(self):
        shell=(self.repo/"ci/cancel-decoder-preflight-draft/run.sh").read_text()
        checks=["set -euo pipefail","prepare.py apply-disposable",
                "unittest discover -s ci/d09","decoder.py run-disposable",
                "decoder.py verify-log","ci/d09_original_gate.py --case "+d.D09_CASE]
        pos=0
        for value in checks:
            pos=shell.index(value,pos)+len(value)
        self.assertNotIn("|| true",shell)
        self.assertNotIn("git push",shell)
        sp.run(["bash","-n"],input=shell.encode(),check=True)


if __name__=="__main__":unittest.main()
