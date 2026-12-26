"""Entirely synthetic native command route / cleanup / failed receipt tests."""
import importlib.util
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
import host
import probe
sys.path.insert(0,str(Path("ci/duo-devicectl-cap-probe-draft").resolve()))
import test_probe

U=test_probe.U
class TestHost(unittest.TestCase):
    def simulate(self,*,break_help=False,break_boot=False,break_cleanup=False,fail_json=False,create_failure=False):
        calls=[];owned=False;boots=[];cleans=[]
        def execute(argv,limit):
            nonlocal owned
            calls.append(argv)
            if argv[-1]=="--help" and break_help and "screen-record" in argv:return 0,"no supported flags",""
            if argv[-3:]==["list","devicetypes","-j"]:
                return 0,json.dumps({"devicetypes":[{"identifier":probe.TYPE,"name":"iPhone Duo"}]}),""
            if argv[-3:]==["list","devices","-j"] and not owned:
                return 0,json.dumps({"devices":{probe.RUNTIME:[]}}),""
            if "create" in argv:
                self.assertEqual(argv,["xcrun","simctl","create",probe.NAME,probe.TYPE,probe.RUNTIME])
                if create_failure:return 1,"","create failed"
                owned=True
                return 0,U,""
            if "--json-output" in argv and fail_json:return 1,"","unavailable"
            return test_probe.cmd(argv,limit)
        def boot(r,label,argv,timeout):
            self.assertTrue(owned);self.assertIn(U,argv);boots.append((label,timeout))
            if break_boot:raise RuntimeError("boot failed")
            r.setdefault("bootSteps",[]).append({"step":label,"status":"ok"})
        def cleanup(udid,r):
            self.assertEqual(udid,U);cleans.append(udid)
            r["cleanupConfirmed"]=not break_cleanup
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/"citation-proof"
            report=host.run(out=out,execute=execute,boot=boot,cleanup=cleanup,system="Darwin",arch="arm64")
            self.assertEqual(report,json.loads((out/"checks.json").read_text()))
            self.assertFalse(report["fullEvidencePass"])
            self.assertFalse(report["recordingAttempted"])
            self.assertFalse(report["nativeHingeVerified"])
            self.assertFalse(report["sameCaseEvidence"])
            self.assertTrue({p.name for p in out.iterdir()}<=host.FILES)
            self.assertEqual({p.name for p in Path(td).iterdir()},{"citation-proof"})
            spec=importlib.util.spec_from_file_location("seal",Path("ci/d09/seal.py"))
            seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
            data=io.BytesIO();seal.pack(out,data,"fail","123","a"*40)
            with tarfile.open(fileobj=io.BytesIO(data.getvalue()),mode="r:") as archive:
                manifest=json.load(archive.extractfile("manifest.json"))
                self.assertEqual(manifest["result"],"fail")
                self.assertEqual(set(manifest["files"]),{p.name for p in out.iterdir()})
                self.assertTrue({"01-export.mp4","02-import.mp4"}<=set(manifest["missing"]))
            self.assertTrue(all("recordVideo" not in c and ("screen-record" not in c or c[-1]=="--help") for c in calls))
            self.assertTrue(all("install" not in c and "build" not in c for c in calls))
            return report,calls,boots,cleans
    def test_exact_success_is_blocked_and_clean(self):
        r,c,b,x=self.simulate()
        self.assertEqual(r["stage"],"schema-review-required")
        self.assertTrue(r["cleanupConfirmed"]);self.assertEqual(x,[U]);self.assertEqual(b,[("command",90),("status",180)])
        self.assertEqual(sum(c1[-1]=="--help" for c1 in c),3)
        self.assertEqual(sum("--json-output" in c1 for c1 in c),2)
    def test_failed_help_no_device(self):
        r,c,b,x=self.simulate(break_help=True)
        self.assertFalse(r["deviceCreated"]);self.assertFalse(b);self.assertFalse(x);self.assertIsNone(r["cleanupConfirmed"])
    def test_failed_boot_cleanup(self):
        r,c,b,x=self.simulate(break_boot=True)
        self.assertTrue(r["cleanupConfirmed"]);self.assertEqual(x,[U]);self.assertFalse(any("--json-output" in c1 for c1 in c))
    def test_failed_create_no_guess_cleanup(self):
        r,c,b,x=self.simulate(create_failure=True)
        self.assertFalse(r["cleanupConfirmed"]);self.assertFalse(x);self.assertFalse(b)
    def test_json_failure_and_cleanup_failure(self):
        r,c,b,x=self.simulate(fail_json=True,break_cleanup=True)
        self.assertFalse(r["cleanupConfirmed"]);self.assertEqual(x,[U]);self.assertEqual(sum("--json-output" in c1 for c1 in c),1)

if __name__=="__main__":unittest.main()
