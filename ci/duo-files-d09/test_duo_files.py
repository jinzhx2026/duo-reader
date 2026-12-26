import unittest
import duo_files as d
from test_sample_table import make_fixture, command_line


class DuoIdentity(unittest.TestCase):
    def test_selection_exact_model_and_runtime(self):
        inventory=[dict(identifier=d.KIND,name="iPhone Duo")]
        good=[dict(identifier=d.RUNTIME,version="27.3",isAvailable=True,supportedDeviceTypes=[dict(identifier=d.KIND)])]
        self.assertEqual(d.select(inventory,good),d.KIND)
        for changed in [dict(good[0],version="27.2"),dict(good[0],isAvailable=False),
                        dict(good[0],supportedDeviceTypes=[])]:
            with self.assertRaises(RuntimeError): d.select(inventory,[changed])
        with self.assertRaises(RuntimeError): d.select([dict(identifier="other",name="iPhone Duo")],good)

    def test_boot_identity(self):
        row=dict(udid="u",state="Booted",isAvailable=True,deviceTypeIdentifier=d.KIND,name=d.DEVICE_NAME)
        self.assertEqual(d.confirm({d.RUNTIME:[row]},"u",d.KIND,d.MODEL,"27.3"),row)
        for model,version in (("iPhone18,3","27.3"),(d.MODEL,"27.2")):
            with self.assertRaises(RuntimeError): d.confirm({d.RUNTIME:[row]},"u",d.KIND,model,version)
        with self.assertRaises(RuntimeError):
            d.confirm({d.RUNTIME:[dict(row,state="Shutdown")]},"u",d.KIND,d.MODEL,"27.3")

    def test_distinct_outer_mapping(self):
        outer="(1) LCD:\n Screen ID: 1\n Pixel Size: {1398, 2034}\n"
        inner="(3) LCD-1:\n Screen ID: 3\n Pixel Size: {2007, 2853}\n"
        self.assertEqual(d.panel(outer),("1",[1398,2034]))
        self.assertEqual(d.panel(outer+inner),("1",[1398,2034]))
        for bad in (inner,outer+outer,outer.replace("1398","1206"),outer+inner.replace("3)","1)").replace("ID: 3","ID: 1")):
            with self.assertRaises(RuntimeError): d.panel(bad)


import hashlib
import json
from pathlib import Path
import tempfile
from unittest.mock import patch, Mock


UDID="AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA"
OUTER="(1) LCD:\n Screen ID: 1\n Pixel Size: {1398, 2034}\n"
INNER="(3) LCD-1:\n Screen ID: 3\n Pixel Size: {2007, 2853}\n"


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path=Path(t.name)

    def put(self,name,obj):
        p=self.path/name
        if isinstance(obj,str):
            p.write_text(obj)
        else:
            p.write_text(json.dumps(obj))

    def get(self,name):
        return json.loads((self.path/name).read_text())

    def fixture(self):
        self.put("toolchain.txt","\n".join(d.TOOLCHAIN)+"\n")
        self.put("phone.json",dict(udid=UDID,case=d.d09.CASE,runtime=d.RUNTIME,
            ios="27.3",model=d.MODEL,kind=d.KIND,state="Booted",display="1",
            pixels=d.PIXELS,verifiedAt=10,testStarted=20,closed=dict(epoch=22.0,angle=0.02)))
        device=dict(deviceId=UDID,modelName="iPhone Duo",deviceName=d.DEVICE_NAME,architecture=d.ARCH,osBuildNumber=d.OS_BUILD,osVersion="27.3",platform="iOS Simulator")
        self.put("summary.json",dict(result="Passed",totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0,
                                    expectedFailures=0,startTime=20.5,finishTime=58,devicesAndConfigurations=[dict(device=device,passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)]))
        self.put("checks.json",dict(callback=True,byte_match=True,catalog=True, lifecycle=dict(
            handoff=True,created=True,cancelled=False,dismissed=True,selected=True)))
        maps=[dict(raw=OUTER+INNER,display="1",pixels=d.PIXELS,epoch=t,clip=n)
              for n,t in zip(d.d09.CLIPS,(24,41))]
        self.put("displays.txt",dict(version="duo-cover-v1",clips=maps,
                          final=dict(raw=OUTER,display="1",pixels=d.PIXELS,epoch=59)))
        events=[]
        pts=[]
        for name,(start,mapped,request,ready,released,done,result,stop) in zip(
                d.d09.CLIPS,((23,24,25,26,27,34,35,36),(40,41,42,43,44,55,56,57))):
            movie=(self.path/(name+".mp4")); make_fixture(movie,[0,.25,.5])
            digest=hashlib.sha256(movie.read_bytes()).hexdigest()
            for phase,t,fields in (
                    ("request",request,dict(runner=start,codec="hevc",display="1")),
                    ("ready",ready,{}),("released",released,{}),("result",result,dict(runner=done)),
                    ("stop",stop,dict(alive=True,exit=0,size=movie.stat().st_size)),
                    ("original",60,dict(sha256=digest))):
                events.append(dict(clip=name,phase=phase,epoch=t,**fields))
            pts.extend([f"{name} 0 0.0",f"{name} 1 0.25",f"{name} 2 0.5",f"DECODED {name} 3 maxGap 0.25"])
        self.put("clips.jsonl","\n".join(json.dumps(x) for x in events))
        self.put("pts.txt","\n".join(pts))
        self.put("run.log",command_line(UDID,d.d09.CASE)+"\n"+"\n".join(f"D09 {name} {stamp}" for name,stamp in
                    zip(d.MARKS,(21.0,45.0,51.0,52.0,53.0))))

    def mutate_event(self,predicate,changes):
        p=self.path/"clips.jsonl"; rows=[json.loads(x) for x in p.read_text().splitlines()]
        row=next(r for r in rows if predicate(r))
        row.update(changes)
        p.write_text("\n".join(json.dumps(x) for x in rows))

    def test_capture_span_review(self):
        parsed=d.check_pts(["sample 0 0.0","sample 1 0.25","sample 2 0.5",
                            "DECODED sample 3 maxGap 0.25"],["sample"])["sample"]
        self.assertTrue(d.capture_span_review(parsed,25,27,34,36)["reviewRequired"])
        good=dict(parsed,span=10.,maxGap=5.)
        self.assertFalse(d.capture_span_review(good,25,27,34,36)["reviewRequired"])
        sparse=dict(parsed,span=194.,maxGap=19.356667)
        self.assertFalse(d.capture_span_review(sparse,0,2,214,217)["reviewRequired"])
        for bad in [dict(parsed,first=1000.),dict(parsed,span=20.)]:
            with self.assertRaises(RuntimeError):
                d.capture_span_review(bad,25,27,34,36)

    def test_complete_strict_receipt(self):
        self.fixture()
        d.validate(self.path)

    def generic_fixture(self):
        self.fixture()
        s=self.get("summary.json");s["devicesAndConfigurations"][0]["device"]["modelName"]="iPhone"
        self.put("summary.json",s)
        m=self.get("displays.txt");m["final"]["raw"]=OUTER+INNER;self.put("displays.txt",m)

    def test_exact_generic_xcresult_with_native_corroboration(self):
        self.generic_fixture();d.validate(self.path)

    def test_generic_imitation_or_missing_binding_rejected(self):
        for field,bad in (("deviceName","iPhone"),("architecture","x86_64"),
             ("osBuildNumber","24C63"),("modelName","iPhone 17"),
             ("deviceId","BBBBBBBB-BBBB-BBBB-BBBB-BBBBBBBBBBBB")):
            self.generic_fixture()
            s=self.get("summary.json");s["devicesAndConfigurations"][0]["device"][field]=bad
            self.put("summary.json",s)
            with self.subTest(field=field):
                with self.assertRaises(RuntimeError):d.validate(self.path)
        for mkey,bad in (("model","iPhone18,3"),("kind","com.apple.CoreSimulator.SimDeviceType.iPhone-17"),
                         ("runtime","com.apple.CoreSimulator.SimRuntime.iOS-27-2")):
            self.generic_fixture();s=self.get("phone.json");s[mkey]=bad;self.put("phone.json",s)
            with self.assertRaises(RuntimeError):d.validate(self.path)
        self.generic_fixture()
        m=self.get("displays.txt");m["final"]["raw"]=OUTER;self.put("displays.txt",m)
        with self.assertRaisesRegex(RuntimeError,"dual LCD"):d.validate(self.path)
        self.generic_fixture()
        m=self.get("displays.txt");m["clips"][0]["raw"]=OUTER+INNER.replace("(3)","(9)").replace("ID: 3","ID: 9")
        self.put("displays.txt",m)
        with self.assertRaisesRegex(RuntimeError,"dual LCD"):d.validate(self.path)
        self.generic_fixture();p=self.path/"run.log"
        p.write_text(p.read_text().replace("-only-testing:"+d.d09.CASE,"-only-testing:wrong"))
        with self.assertRaisesRegex(RuntimeError,"case"):d.validate(self.path)
        self.generic_fixture();s=self.get("summary.json");s["finishTime"]=56;self.put("summary.json",s)
        with self.assertRaisesRegex(RuntimeError,"time binding"):d.validate(self.path)

    def test_wrong_core_simulator_and_test_identity(self):
        mutations=[
            ("phone.json","model","iPhone18,3"),
            ("phone.json","ios","27.2"),
            ("phone.json","udid","BBBBBBBB-BBBB-BBBB-BBBB-BBBBBBBBBBBB"),
            ("summary.json","devicesAndConfigurations",[
                dict(device=dict(deviceId=UDID,modelName="iPhone 17",osVersion="27.3",platform="iOS Simulator"),
                     passedTests=1,failedTests=0)]),
        ]
        for name,key,value in mutations:
            self.fixture(); data=self.get(name); data[key]=value; self.put(name,data)
            with self.assertRaises(RuntimeError): d.validate(self.path)

    def test_malformed_capture_or_stop_rejected(self):
        for phase,changes in [
                ("request",dict(codec="h264")),
                ("request",dict(display="3")),
                ("request",dict(epoch=23)), # before mapping
                ("result",dict(runner=26)),  # before released
                ("stop",dict(alive=False)),
                ("stop",dict(exit=1)),
                ("stop",dict(size=999)),
                ("original",dict(sha256="0"*64))]:
            self.fixture();self.mutate_event(lambda x:x["clip"]==d.d09.CLIPS[0] and x["phase"]==phase,changes)
            with self.assertRaises(RuntimeError): d.validate(self.path)

    def test_wrong_mapping_and_mark_window_rejected(self):
        self.fixture(); maps=self.get("displays.txt");maps["clips"][1]["raw"]=INNER;self.put("displays.txt",maps)
        with self.assertRaises(RuntimeError): d.validate(self.path)
        self.fixture(); maps=self.get("displays.txt");maps["final"]["epoch"]=56;self.put("displays.txt",maps)
        with self.assertRaises(RuntimeError): d.validate(self.path)
        self.fixture(); phone=self.get("phone.json");phone["closed"]["epoch"]=24;self.put("phone.json",phone)
        with self.assertRaises(RuntimeError): d.validate(self.path)
        self.fixture(); self.put("run.log",(self.path/"run.log").read_text().replace("duo-outer-frame 45.0","duo-outer-frame 43.0"))
        with self.assertRaises(RuntimeError): d.validate(self.path)

    def test_pts_bad_count_nonmonotonic_and_extra(self):
        for before,after in (
            ("DECODED 01-export 3","DECODED 01-export 4"),
            ("01-export 2 0.5","01-export 2 0.25"),
            ("maxGap 0.25","maxGap 0.1"),
            ("DECODED 02-import 3","DECODED 02-import 3 extra")):
            self.fixture(); self.put("pts.txt",(self.path/"pts.txt").read_text().replace(before,after,1))
            with self.assertRaises(RuntimeError): d.validate(self.path)

    def test_toolchain_and_marker_reject_stale_or_wrong(self):
        self.fixture();self.put("toolchain.txt","Xcode 27.2\n27.2\n")
        with self.assertRaises(RuntimeError): d.validate(self.path)
        p=self.path/"marker.json";self.put("marker.json",dict(epoch=22,angle=0.01))
        self.assertEqual(d.closed_marker(p,20,23),dict(epoch=22.0,angle=0.01))
        for value in (dict(epoch=19,angle=0),dict(epoch=24,angle=0),dict(epoch=22,angle=1)):
            self.put("marker.json",value)
            with self.assertRaises(RuntimeError): d.closed_marker(p,20,23)


class RecorderOrder(unittest.TestCase):
    def test_no_mapping_before_marker_or_duplicate_device_enumeration(self):
        with tempfile.TemporaryDirectory() as name:
            import os
            from time import time
            root=Path(name); out=root/"proof"; out.mkdir()
            bundle=root/"one.xctestrun";bundle.touch()
            first=root/"01-export.start"; first.write_text(str(time()))
            second=root/"02-import.start"; second.write_text(str(time()))
            calls=[]
            test=Mock();test.wait.return_value=0;test.poll.return_value=0
            def wait_for(_,__,pattern,___):
                calls.append("wait:"+pattern)
                return second if pattern=="02-import.start" else first
            def marker(*_):
                calls.append("native-closed-marker")
                return dict(epoch=time(),angle=0)
            def mapped(*_):
                calls.append("mapping")
                return dict(epoch=time(),raw=OUTER,display="1",pixels=d.PIXELS.copy())
            def clip(name,*_):
                calls.append("clip:"+name)
            data=dict(udid=UDID,kind=d.KIND,runtime=d.RUNTIME,model=d.MODEL,ios="27.3",state="Booted",verifiedAt=1)
            with patch.object(d,"OUT",out), patch.dict(os.environ,PHONE_UDID=UDID), \
                    patch.object(d,"check_toolchain"),patch.object(d,"boot_record",return_value=(data,root)),\
                    patch.object(d.sp,"Popen",return_value=test),patch.object(d.rec,"wait_for",side_effect=wait_for),\
                    patch.object(d,"closed_marker",side_effect=marker),patch.object(d,"mapping",side_effect=mapped),\
                    patch.object(d.rec,"clip",side_effect=clip),patch.object(d,"query") as query:
                d.record(str(bundle))
                query.assert_not_called()
            self.assertEqual(calls,["wait:*/Documents/phone-layout-*/01-export.start","native-closed-marker",
                "wait:01-export.start","mapping","clip:01-export","wait:02-import.start","mapping",
                "clip:02-import","mapping"])
