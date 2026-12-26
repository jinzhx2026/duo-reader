import json
import os
from pathlib import Path
import tempfile
import unittest
import probe

U="B115E1A0-1142-40AB-812D-116B16A97123"
HELP=" ".join(sorted(probe.FLAGS))+" h264 ignored"
INFO_HELP="--device --json-output"
PORT="(1) LCD:\n Screen ID: 1\n Pixel Size: {1398, 2034}\n(3) LCD-1:\n Screen ID: 3\n Pixel Size: {2007, 2853}\n"
def cmd(argv,timeout):
    s=" ".join(argv)
    if s=="xcodebuild -version": raw="Xcode 27.3\nBuild version 27C47\n"
    elif s.endswith("--show-sdk-version"): raw="27.3\n"
    elif s.endswith("--help"): raw=HELP if "screen-record" in argv else INFO_HELP
    elif s.endswith("list devices -j"): raw=json.dumps({"devices":{probe.RUNTIME:[
        {"udid":U,"state":"Booted","name":probe.NAME,"isAvailable":True,"deviceTypeIdentifier":probe.TYPE}]}})
    elif s.endswith("list runtimes -j"): raw=json.dumps({"runtimes":[{"identifier":probe.RUNTIME,
        "version":"27.3","buildversion":probe.BUILD,"isAvailable":True}]})
    elif s.endswith("SIMULATOR_MODEL_IDENTIFIER"): raw=probe.MODEL
    elif s.endswith("SIMULATOR_RUNTIME_VERSION"): raw="27.3"
    elif s.endswith("enumerate"): raw=PORT
    elif "--json-output" in argv:
        target=Path(argv[-1])
        assert target.is_absolute() and not target.exists() and not target.is_symlink()
        assert target.parent.stat().st_mode & 0o077 == 0
        target.write_text('{"fixtureOnly":true}')
        raw="stdout not JSON"

    else: raise AssertionError("unexpected command: "+s)
    return 0,raw,""

class Tests(unittest.TestCase):
    def test_readonly_success_mandatorily_blocked(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/"citation-proof"
            calls=[]
            def execute(argv,timeout):
                self.assertNotIn("recordVideo",argv)
                self.assertTrue("screen-record" not in argv or argv[-1]=="--help")
                calls.append(argv)
                return cmd(argv,timeout)
            result=probe.run_discovery(U,out,execute,"Darwin","arm64")
            self.assertEqual(result["stage"],"schema-review-required")
            self.assertFalse(result["recordingAttempted"])
            self.assertFalse(result["fullEvidencePass"])
            self.assertFalse(result["nativeHingeVerified"])
            self.assertEqual(len(calls),12)
            files=[Path(c[-1]) for c in calls if "--json-output" in c]
            self.assertEqual(len(files),2)
            self.assertNotEqual(files[0].parent,files[1].parent)
            self.assertTrue(all(not f.parent.exists() for f in files))
            log=(out/"run.log").read_text()
            self.assertEqual(sum(1 for line in log.splitlines() if "-json-file" in line),2)
            self.assertEqual({f.name for f in out.iterdir()},{"run.log","toolchain.txt","checks.json"})
            self.assertEqual(json.loads((out/"checks.json").read_text()),result)
            with self.assertRaises(FileExistsError):
                probe.run_discovery(U,out,execute,"Darwin","arm64")
    def test_help_missing_flag_fails_before_device_queries(self):
        with tempfile.TemporaryDirectory() as t:
            calls=[]
            def execute(a,b):
                calls.append(a)
                if "screen-record" in a and a[-1]=="--help": return 0,HELP.replace("--display-unique-id","--display-unique-id-other"),""
                return cmd(a,b)
            r=probe.run_discovery(U,Path(t)/"citation-proof",execute,"Darwin","arm64")
            self.assertEqual(len(calls),5)
            self.assertIn("required flags",r["blocker"])
    def test_wrong_runtime_build_stops_before_capture(self):
        with tempfile.TemporaryDirectory() as t:
            def execute(a,b):
                rc,raw,err=cmd(a,b)
                return rc,raw.replace(probe.BUILD,"wrong"),err
            r=probe.run_discovery(U,Path(t)/"citation-proof",execute,"Darwin","arm64")
            self.assertIn("runtime identity",r["blocker"])
            self.assertFalse(r["recordingAttempted"])
    def test_duplicate_json_and_geometry(self):
        with self.assertRaises(RuntimeError): probe.parse('{"id":1,"id":2}')
        with self.assertRaises(RuntimeError): probe.mapping(PORT.replace("1398","1400"))
        with self.assertRaises(RuntimeError): probe.mapping(PORT+PORT)
        self.assertEqual(probe.mapping(PORT),{"LCD":"1","LCD-1":"3"})
    def test_wrong_platform_and_wrong_udid(self):
        with tempfile.TemporaryDirectory() as t:
            for u,sys,arch in [(U,"Linux","arm64"),(U,"Darwin","x86_64"),(U.lower(),"Darwin","arm64")]:
                with self.assertRaises(RuntimeError):
                    probe.run_discovery(u,Path(t)/"citation-proof",cmd,sys,arch)
    def test_file_failures_stop_without_retry_or_temp_residue(self):
        cases={
            "missing":lambda p: None,
            "wrong-route":lambda p: (p.parent/"wrong.json").write_text("{}"),
            "extra-route":lambda p: (p.write_text("{}"),(p.parent/"extra.json").write_text("{}")),
            "oversized":lambda p: p.write_bytes(b"x"*(probe.MAX+1)),
            "duplicate":lambda p: p.write_text('{"a":1,"a":2}'),
            "linked":lambda p: p.symlink_to(p.parent/"unwritten"),
            "hardlink":lambda p: ((p.parent.parent/"linktarget").write_text("{}"),
                                    os.link(p.parent.parent/"linktarget",p)),
            "bad-encoding":lambda p:p.write_bytes(b"\xff"),
        }
        for name,make in cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as t:
                out=Path(t)/"citation-proof"
                calls=[]
                def execute(argv,timeout):
                    if "--json-output" in argv:
                        p=Path(argv[-1]); calls.append(p)
                        make(p)
                        # stdout alone valid JSON cannot satisfy expected route
                        return 0,'{"validButWrongRoute":true}',""
                    return cmd(argv,timeout)
                result=probe.run_discovery(U,out,execute,"Darwin","arm64")
                self.assertEqual(result["stage"],"coredevice-details")
                self.assertFalse(result["recordingAttempted"])
                self.assertNotEqual(result.get("blocker"),"Unverified 27.3 JSON schema / LCD-to-port association / native hinge and recorder clock semantics")
                self.assertEqual(len(calls),1)
                self.assertFalse(calls[0].parent.exists())
                self.assertEqual({p.name for p in out.iterdir()},{"run.log","toolchain.txt","checks.json"})
    def test_command_failure_not_parsed_and_cleaned(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/"citation-proof"
            paths=[]
            def execute(argv,timeout):
                if "--json-output" in argv:
                    p=Path(argv[-1]);paths.append(p);p.write_text('{"mustNotParse":true}')
                    return 9,"fail",""
                return cmd(argv,timeout)
            r=probe.run_discovery(U,out,execute,"Darwin","arm64")
            self.assertIn("command failed",r["blocker"])
            self.assertEqual(len(paths),1)
            self.assertFalse(paths[0].parent.exists())
            self.assertNotIn("mustNotParse",(out/"run.log").read_text())
    def test_wrong_device_name_stops(self):
        with tempfile.TemporaryDirectory() as t:
            def execute(a,b):
                rc,raw,err=cmd(a,b)
                return rc,raw.replace(probe.NAME,"DuoClosedFiles"),err
            r=probe.run_discovery(U,Path(t)/"citation-proof",execute,"Darwin","arm64")
            self.assertIn("dedicated exact",r["blocker"])
if __name__=="__main__": unittest.main()
