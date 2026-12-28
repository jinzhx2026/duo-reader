"""Actual formal byte reconstruction, synthetic build metadata only. No Apple."""
import os
from pathlib import Path
import plistlib
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import scope as s
import build as b
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seam,cls.prior,cls.g,cls.fl,cls.owned=s.modules(REPO)
        cls.rows,cls.m=s.source(REPO)
    def test_exact_source_map(self):
        self.assertEqual(len(self.m),122)
        self.assertEqual(s.sha(s.canon(self.m)),s.POSTMAP)
        self.assertEqual({k:self.m[k] for k in s.DELTA},s.DELTA)
        self.assertEqual({k:len(v) for k,v in self.prior.targets(self.m).items()},{"DuoReader":73,"BookShare":2,"DuoReaderUITests":16})
    def test_prepare_and_generated_metadata_no_created_event(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"source"
            m=s.prepare(REPO,root);self.assertEqual(m,self.m)
            audit=self.g.load_audit(REPO)
            for name,val in audit.EXPECTED.items():(root/name).write_bytes(audit.canonical(val))
            pbx=root/"DuoReader.xcodeproj/project.pbxproj";pbx.parent.mkdir()
            pbx.write_text('INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;')
            report=s.generated(REPO,root,m)
            self.assertEqual(set(report),{"sourceMapSHA256","plists","pbx"})
            pbx.write_text('/* INFOPLIST_FILE = Config/Reader.plist; */ INFOPLIST_FILE = Config/Share.plist;')
            with self.assertRaises(ValueError):s.generated(REPO,root,m)
            (root/"DuoReader/SpineProfile.swift").write_bytes(b"changed")
            with self.assertRaises(ValueError):s.generated(REPO,root,m)
    def test_full_filelist_duplicate_unknown_missing(self):
        root=Path("/private/build-root");derived=Path("/private/derived")
        for target,paths in self.prior.targets(self.m).items():
            lines=[os.fsencode(str(root/n)) for n in paths]
            base=b"\n".join(lines)+b"\n"
            self.assertEqual(s.list_records(self.prior,self.fl,base,root,derived,target,paths),len(paths))
            for raw in (base+lines[0]+b"\n",base+b"/other/unexpected.swift\n",b"\n".join(lines[1:])+b"\n"):
                with self.assertRaises(ValueError):s.list_records(self.prior,self.fl,raw,root,derived,target,paths)
            generated=derived/(f"Build/Intermediates.noindex/{target}.build/DerivedSources/Generated.swift")
            self.assertEqual(s.list_records(self.prior,self.fl,base+os.fsencode(str(generated))+b"\n",root,derived,target,paths),len(paths)+1)
    def test_signed_command_inventory_no_device(self):
        r=Path("/private/root");w=Path("/private/work");d=w/"derived"
        commands=b.commands(r,w,w/"archive.zip",d,30)+b.audit_commands(self.prior,d,30)
        allargs=[a for row in commands for a in row[2]]
        self.assertNotIn("simctl",allargs);self.assertNotIn("test-without-building",allargs)
        build=[row for row in commands if row[0]=="build"][0]
        self.assertEqual(build[1],1200)
        for x in ("generic/platform=iOS Simulator","CODE_SIGNING_ALLOWED=YES","CODE_SIGN_IDENTITY=-","DUO_HINGE_FLAG=HAS_XCUI_HINGE SHELF76"):
            self.assertIn(x,build[2])
        self.assertNotIn("CODE_SIGNING_ALLOWED=NO",allargs)
        self.assertEqual(sum(row[0].startswith("verify-") for row in commands),4)
        with self.assertRaises(ValueError):b.commands(r,w,w/"archive.zip",d,None)
    def test_absolute_no_clamp_and_unknown_reserves(self):
        plan=[("one",300,[],Path("/tmp")),("two",420,[],Path("/tmp"))]
        total=300+420+4+50+100
        c=b.Clock(0,total,plan,audit_reserve=50,transfer_reserve=100)
        c.reserve(0);row,cutoff=c.next("one",0);self.assertEqual((row[1],cutoff),(300,302))
        row,cutoff=c.next("two",302);self.assertEqual((row[1],cutoff),(420,724))
        c.finish(774)
        for bad in (None,0,-1):
            with self.assertRaises(ValueError):b.Clock(0,7200,plan,audit_reserve=50,transfer_reserve=bad)
        c=b.Clock(0,total,plan,audit_reserve=50,transfer_reserve=100)
        with self.assertRaises(ValueError):c.next("one",.01)
        c=b.Clock(0,total+1,plan,audit_reserve=50,transfer_reserve=100);c.reserve(.5)
        with self.assertRaises(ValueError):c.reserve(.4)
    def test_signature_entitlements(self):
        for k,(_,bid,_) in self.prior.BUNDLES.items():
            display=f"Identifier={bid}\nSignature=adhoc\nTeamIdentifier=not set\n".encode()
            ent=plistlib.dumps({s.GROUP:["group.com.jin.duoreader"]}) if k in ("app","share") else b""
            self.assertEqual(s.signature(k,bid,display,ent)["entitlementsSHA256"],s.sha(ent))
            for fake in (display.replace(b"adhoc",b"authority"),display+b"Signature=adhoc\n",display.replace(b"not set",b"OTHER")):
                with self.assertRaises(ValueError):s.signature(k,bid,fake,ent)
            for fake in (plistlib.dumps({"unknown":True}),plistlib.dumps({s.GROUP:["wrong"]})):
                with self.assertRaises(ValueError):s.signature(k,bid,display,fake)
    def test_fake_binary_headers_and_plan_negative(self):
        # Inert local metadata files, never actual executable or native proof.
        with tempfile.TemporaryDirectory() as d:
            derived=Path(d)
            for k,(bundle,bid,exe) in self.prior.BUNDLES.items():
                p=derived/bundle;p.mkdir(parents=True,exist_ok=True)
                (p/"Info.plist").write_bytes(plistlib.dumps(dict(CFBundleIdentifier=bid,CFBundleExecutable=exe)))
                q=p/exe;q.write_bytes(struct.pack("<IIIIIIII",0xfeedfacf,0x0100000c,0,8 if k=="xctest" else 2,0,0,0,0));q.chmod(0o700)
            plan=derived/self.prior.PLAN
            t=dict(TestHostPath="__TESTROOT__/Debug-iphonesimulator/DuoReaderUITests-Runner.app",UITargetAppPath="__TESTROOT__/Debug-iphonesimulator/DuoReader.app",TestBundlePath="__TESTHOST__/PlugIns/DuoReaderUITests.xctest")
            plan.write_bytes(plistlib.dumps(dict(TestConfigurations=[dict(IsEnabled=True,TestTargets=[t])])))
            self.assertEqual(len(s.artifacts(REPO,derived)["binaries"]),4)
            plan.write_bytes(plistlib.dumps(dict(TestConfigurations=[dict(IsEnabled=True,TestTargets=[t]),dict(IsEnabled=False,TestTargets=[t])])))
            with self.assertRaises(ValueError):s.artifacts(REPO,derived)
            plan.write_bytes(plistlib.dumps(dict(TestConfigurations=[dict(IsEnabled=True,TestTargets=[t])])))
            bundle,_,exe=self.prior.BUNDLES["app"];q=derived/bundle/exe;q.write_bytes(struct.pack("<IIIIIIII",0xfeedfacf,0x01000007,0,2,0,0,0,0))
            with self.assertRaises(ValueError):s.artifacts(REPO,derived)
    def test_no_native_entry_on_linux(self):
        with patch.object(b.platform,"system",return_value="Linux"),self.assertRaisesRegex(ValueError,"native host"):
            b.run(REPO,Path("/tmp/no"),Path("/tmp/no"),Path("/tmp/no"),Path("/tmp/no"),origin=0,deadline=7200,signature_seconds=30,audit_reserve=100,transfer_reserve=100)
if __name__=="__main__":unittest.main()
