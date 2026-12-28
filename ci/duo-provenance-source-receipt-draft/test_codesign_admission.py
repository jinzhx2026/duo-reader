"""Offline real-POSIX identity negatives. Never executes any codesign command."""
from dataclasses import replace
from pathlib import Path
import os, sys
from tempfile import TemporaryDirectory
import time, types
from unittest import main, TestCase
from unittest.mock import patch
import source_receipt as receipt
from test_app_artifact_admission import files

HERE=Path(__file__).resolve().parent
parts=tuple((HERE/n).read_bytes() for n in ("source_receipt.py","app_artifact_admission.py","codesign_admission.py"))
body=b"\n".join(parts)
receipt.capsule(parts,body)
mod=types.ModuleType("_static_codesign_admission_test")
sys.modules[mod.__name__]=mod
exec(compile(body,"<static-inputs-only>","exec"),mod.__dict__)
def until():return time.monotonic()+10

class AdmissionTests(TestCase):
    def test_exact_candidate_argv_stays_unbound_after_prepost(self):
        with TemporaryDirectory() as tmp:
            l=Path(tmp).resolve();app=files(l);tool=l/"fixture-tool"
            tool.write_bytes(b"synthetic tool identity, not run");tool.chmod(0o755)
            def observed_fixture_only(end):
                with mod.rootfd(l,True) as fd:
                    return mod.stable_tool(fd,tool.name,os.getuid(),end,1024)
            with patch.object(mod,"system_codesign_identity",observed_fixture_only),patch.object(mod.subprocess,"Popen",side_effect=AssertionError("must not launch")):
                r=mod.codesign_app_command(l,until())
                self.assertEqual(r.argv,("/usr/bin/codesign","--verify","--strict",str(app)))
                self.assertEqual(r.cwd,str(l/"build"/"Derived"))
                self.assertFalse(r.signature_verified or r.executed_producer_bound or r.execution_authorized)
                self.assertEqual(mod.recheck_codesign_inputs(l,r,until()),"UNBOUND")
                with self.assertRaisesRegex(mod.ReceiptError,"unbound-input"):
                    mod.recheck_codesign_inputs(l,replace(r,execution_authorized=True),until())
                tool.rename(l/"previous-tool")
                tool.write_bytes((l/"previous-tool").read_bytes());tool.chmod(0o755)
                with self.assertRaisesRegex(mod.ReceiptError,"input-drift"):
                    mod.recheck_codesign_inputs(l,r,until())
    def test_replacement_app_file_same_bytes_detected(self):
        with TemporaryDirectory() as tmp:
            l=Path(tmp).resolve();app=files(l)
            with patch.object(mod,"system_codesign_identity",return_value=(("fixture",),"fixture")):
                r=mod.codesign_app_command(l,until())
                f=app/"DuoReader";b=f.read_bytes();f.rename(app/"old");f.write_bytes(b);f.chmod(0o755)
                with self.assertRaisesRegex(mod.ReceiptError,"input-drift"):
                    mod.recheck_codesign_inputs(l,r,until())
    def test_no_role_override_symbolic_tool_or_noncanonical_owner(self):
        with TemporaryDirectory() as tmp:
            l=Path(tmp).resolve();tool=l/"fixture";tool.write_bytes(b"data");tool.chmod(0o755)
            (l/"alias").symlink_to(tool)
            with mod.rootfd(l,True) as fd:
                with self.assertRaises(OSError):mod.stable_tool(fd,"alias",os.getuid(),until(),1024)
                with self.assertRaisesRegex(mod.ReceiptError,"owner-mode"):
                    mod.stable_tool(fd,"fixture",os.getuid()+1,until(),1024)
                tool.chmod(0o777)
                with self.assertRaisesRegex(mod.ReceiptError,"owner-mode"):
                    mod.stable_tool(fd,"fixture",os.getuid(),until(),1024)
            files(l,"DuoReaderUITests-Runner.app","DuoReaderUITests-Runner")
            with patch.object(mod,"system_codesign_identity",side_effect=AssertionError("must not reach selected tool")):
                with self.assertRaises(FileNotFoundError):mod.codesign_app_command(l,until())
    def test_same_fd_tool_mutation_and_size_limit(self):
        with TemporaryDirectory() as tmp:
            l=Path(tmp).resolve();tool=l/"fixture";tool.write_bytes(b"data");tool.chmod(0o755)
            with mod.rootfd(l,True) as fd:
                with self.assertRaisesRegex(mod.ReceiptError,"owner-mode"):
                    mod.stable_tool(fd,"fixture",os.getuid(),until(),3)
                old=os.read
                def mutate(n,z):
                    b=old(n,z)
                    if b:tool.write_bytes(b"xata")
                    return b
                with patch.object(os,"read",mutate),self.assertRaisesRegex(mod.ReceiptError,"tool-drift"):
                    mod.stable_tool(fd,"fixture",os.getuid(),until(),1024)
    def test_aggregate_bound(self):
        self.assertEqual(sum(map(len,parts))+2,len(body))
        print("source+shape+static codesign raw bytes:",sum(map(len,parts)),"transport:",len(body))

if __name__=="__main__":main()
