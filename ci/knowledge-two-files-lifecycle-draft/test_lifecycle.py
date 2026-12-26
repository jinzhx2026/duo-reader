"""Offline source/identity/lifecycle negatives. No native tools or receipt."""
import json,plistlib,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import prepare_build as p
import lifecycle as l
REPO=Path(sys.argv.pop(1)).resolve()

class Offline(unittest.TestCase):
    def test_exact_source_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/"candidate"
            manifest=p.prepare(REPO,out)
            self.assertEqual(manifest["case"],p.CASE)
            for f,h in p.POST.items():self.assertEqual(p.sha((out/f).read_bytes()),h)
            self.assertEqual(p.sha((out/"project.yml").read_bytes()),p.PINS["project.yml"])
            self.assertFalse((out/".git").exists())
            p.check_manifest(out,manifest)
            extra=out/"DuoReader/new.swift";extra.write_text("unreviewed")
            with self.assertRaises(ValueError):p.check_manifest(out,manifest)
            with self.assertRaises(ValueError):p.prepare(REPO,out)
    def test_pin_drift(self):
        with patch.dict(p.TREES,{"DuoReader":"bad"}):
            with self.assertRaises(ValueError):p.source_rows(REPO)
    def test_build_commands(self):
        u=str(uuid.uuid4()).upper()
        commands=p.build_commands(Path("/private/candidate"),u)
        self.assertEqual(len(commands),6)
        builds=[a for _,a in commands if a[0]=="xcodebuild"]
        self.assertEqual(len(builds),3);self.assertEqual(builds[-1][1],"build-for-testing")
        for args in builds:
            self.assertIn("platform=iOS Simulator,id="+u,args)
            self.assertIn("ARCHS=arm64",args)
            self.assertIn("CODE_SIGN_IDENTITY=-",args)
            self.assertNotIn("test-without-building",args)
    def fixtures(self,root):
        debug=root/"build/Build/Products/Debug-iphonesimulator"
        apps={p.BUNDLE:debug/"DuoReader.app",p.RUNNER:debug/"DuoReaderUITests-Runner.app",
              p.DONORS[0]:root/"Donors/txt/donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app",
              p.DONORS[1]:root/"Donors/epub/donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app"}
        for b,app in apps.items():
            app.mkdir(parents=True)
            (app/"Info.plist").write_bytes(plistlib.dumps(dict(CFBundleIdentifier=b,CFBundleExecutable="binary")))
            (app/"binary").write_bytes(b.encode())
        plugin=apps[p.RUNNER]/"PlugIns/DuoReaderUITests.xctest"
        plugin.mkdir(parents=True)
        (plugin/"Info.plist").write_bytes(plistlib.dumps(dict(CFBundleIdentifier=p.BUNDLE+".uitests",CFBundleExecutable="test-bin")))
        (plugin/"test-bin").write_bytes(b"synthetic-test")
        plan=root/"build/Build/Products/DuoReader_iphonesimulator27.3-arm64.xctestrun"
        obj={"TestConfigurations":[{"TestTargets":[dict(TestHostPath="__TESTROOT__/Debug-iphonesimulator/DuoReaderUITests-Runner.app",
                    UITargetAppPath="__TESTROOT__/Debug-iphonesimulator/DuoReader.app",
                    TestBundlePath="__TESTHOST__/PlugIns/DuoReaderUITests.xctest")]}]}
        plan.write_bytes(plistlib.dumps(obj))
        return apps,plan,obj
    def test_exact_artifact_identities(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();apps,plan,obj=self.fixtures(root)
            got,exes,xrun,pins=p.artifacts(root)
            self.assertEqual(got,apps);self.assertEqual(xrun,plan)
            self.assertEqual(pins,{b:p.sha(b.encode()) for b in apps})
            _,identity=p.test_identity(apps,plan,root)
            self.assertEqual(identity["xctestPluginSHA256"],p.sha(b"synthetic-test"))
            self.assertEqual(identity["xctestrunSHA256"],p.sha(plan.read_bytes()))
    def test_wrong_target_and_seed_args(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();_,plan,obj=self.fixtures(root)
            t=obj["TestConfigurations"][0]["TestTargets"][0]
            t["UITargetAppPath"]="__TESTROOT__/Other.app"
            plan.write_bytes(plistlib.dumps(obj))
            with self.assertRaises(ValueError):p.artifacts(root)
            t["UITargetAppPath"]="__TESTROOT__/Debug-iphonesimulator/DuoReader.app"
            t["UITargetAppCommandLineArguments"]=["-importProof"]
            plan.write_bytes(plistlib.dumps(obj))
            with self.assertRaises(ValueError):p.artifacts(root)
    def test_wrong_bundle_and_duplicate_plan(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();apps,plan,obj=self.fixtures(root)
            other=plan.with_name("other.xctestrun");other.write_bytes(plan.read_bytes())
            with self.assertRaises(ValueError):p.artifacts(root)
            other.unlink()
            (apps[p.DONORS[0]]/"Info.plist").write_bytes(plistlib.dumps(dict(CFBundleIdentifier="wrong",CFBundleExecutable="binary")))
            with self.assertRaises(ValueError):p.artifacts(root)
    def test_device_unrelated_refusal(self):
        name="DuoKnowledge-"+str(uuid.uuid4());u=str(uuid.uuid4()).upper()
        row=dict(name=name,udid=u,deviceTypeIdentifier=l.TYPE,state="Shutdown")
        self.assertEqual(l.own_row([(l.RUNTIME,row)],name,u),row)
        with self.assertRaises(ValueError):l.own_row([(l.RUNTIME,dict(row,name="unrelated"))],name,u)
        with self.assertRaises(ValueError):l.own_row([("wrongRuntime",row)],name,u)
        with self.assertRaises(ValueError):l.own_row([(l.RUNTIME,row)]*2,name,u)
    def test_cleanup_only_exact_device(self):
        d=l.Device();d.issued=True;d.udid=str(uuid.uuid4()).upper()
        row=dict(name=d.name,udid=d.udid,deviceTypeIdentifier=l.TYPE,state="Shutdown")
        with patch.object(l,"device_rows",side_effect=[[(l.RUNTIME,row)],[(l.RUNTIME,row)],[]]),patch.object(l,"cmd",return_value="") as call:
            self.assertTrue(d.cleanup()["cleanupConfirmed"])
            call.assert_called_once_with([*l.SIM,"delete",d.udid],90)
    def test_cleanup_unknown_create_is_not_confirmed(self):
        d=l.Device();d.issued=True
        with patch.object(l,"device_rows",return_value=[]),patch.object(l,"cmd") as call:
            with self.assertRaises(ValueError):d.cleanup()
            call.assert_not_called()
    def test_cleanup_refuses_unrelated(self):
        d=l.Device();d.issued=True;d.udid=str(uuid.uuid4()).upper()
        row=dict(name="other",udid=d.udid,deviceTypeIdentifier=l.TYPE,state="Shutdown")
        with patch.object(l,"device_rows",return_value=[(l.RUNTIME,row)]),patch.object(l,"cmd") as call:
            with self.assertRaises(ValueError):d.cleanup()
            call.assert_not_called()
    def test_display_mapping_strict(self):
        m="(0) LCD:\n Screen Type: Integrated\n Screen ID: 0\n Pixel Size: {1206,2622}\n"
        self.assertEqual(l.panel(m),("0",(1206,2622)))
        with self.assertRaises(ValueError):l.panel(m+m)
        with self.assertRaises(ValueError):l.panel(m.replace("1206,2622","2622,1206"))
    def test_one_case_command_and_summary(self):
        args=l.test_command(Path("/private/plan.xctestrun"),"U",Path("/private/out"))
        self.assertIn("-only-testing:"+p.CASE,args)
        self.assertIn("-parallel-testing-enabled",args)
        self.assertTrue(l.summary_ok(dict(result="Passed",totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0)))
        self.assertFalse(l.summary_ok(dict(result="Passed",totalTestCount=2,passedTests=2,failedTests=0)))
    def test_guarded_host_process_deadline(self):
        class Host:
            def __init__(self,n,s):pass
        class Module:pass
        Module.Host=Host
        class Proc:
            def __init__(self,status):self.status=status
            def poll(self):return self.status
        G=l.guarded_class(Module)
        with self.assertRaises(ValueError):G(None,None,Proc(0),Proc(None),None,float("inf")).guard()
        with self.assertRaises(ValueError):G(None,None,Proc(None),Proc(0),None,float("inf")).guard()
        with self.assertRaises(ValueError):G(None,None,Proc(None),Proc(None),None,0).guard()
if __name__=="__main__":unittest.main()
