import io
import json
import plistlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path("ci/duo-transition-d09").resolve()))
import transition_host as host
from test_sample_table import make_fixture, command_line
sys.path.insert(0,str(Path("ci/receipt").resolve()))
import verify

UDID="A067D601-F6FD-426C-9832-0BAEC78CDC2A"
MAPPING="""(1) LCD:
    Screen ID: 1
    Pixel Size: {1398, 2034}
(3) LCD-1:
    Screen ID: 3
    Pixel Size: {2007, 2853}
"""

class NativeHostTest(unittest.TestCase):
    def manifest(self, timestamp=101.0):
        return [dict(testIdentifier="FilesRootTests/testDuoTXTTransition()",attachments=[
            dict(deviceName="iPhone Duo",deviceId=UDID,exportedFileName="native.mp4",timestamp=timestamp)])]

    def test_exact_attachment(self):
        self.assertEqual(host.attachment_record(self.manifest(),UDID)["epoch"],101.0)
        iso=self.manifest("1970-01-01T00:01:41Z")
        self.assertEqual(host.attachment_record(iso,UDID)["epoch"],101.0)

    def test_wrong_attachment(self):
        for field,value in (("deviceName","iPhone 17"),("deviceId","B067D601-F6FD-426C-9832-0BAEC78CDC2A"),
                            ("exportedFileName","../native.mp4"),("timestamp",None),
                            ("timestamp","1970-01-01T00:01:41")):
            with self.subTest(field=field):
                manifest=self.manifest();manifest[0]["attachments"][0][field]=value
                with self.assertRaises((RuntimeError,ValueError)): host.attachment_record(manifest,UDID)
        manifest=self.manifest()
        manifest[0]["attachments"]*=2
        with self.assertRaises(RuntimeError): host.attachment_record(manifest,UDID)
        manifest=self.manifest()
        manifest[0]["testIdentifier"]="WrongClass/testDuoTXTTransition()"
        with self.assertRaises(RuntimeError): host.attachment_record(manifest,UDID)

    def test_mapping(self):
        row=dict(raw=MAPPING,display="1",pixels=[1398,2034],epoch=100.0)
        with patch.object(host.closed,"mapping",return_value=row.copy()):
            pair=host.pair_mapping(UDID)
        self.assertEqual(pair["inner"],"3")
        self.assertEqual(host.check_pair(pair,"1","3"),100.0)
        with patch.object(host.closed,"mapping",return_value=dict(row,raw=MAPPING.split("(3)")[0])):
            with self.assertRaises(RuntimeError):host.pair_mapping(UDID)
        with self.assertRaises(RuntimeError):host.check_pair(pair,"1","1")

    def test_exact_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan=Path(tmp)/"DuoReader.xctestrun"
            obj={"TestConfigurations":[{"TestTargets":[{"TestBundlePath":"__TESTROOT__/DuoReaderUITests.xctest"}]}]}
            plan.write_bytes(plistlib.dumps(obj))
            with patch.object(Path,"glob",return_value=[plan]):
                host.enable_cover(plan)
            target=plistlib.loads(plan.read_bytes())["TestConfigurations"][0]["TestTargets"][0]
            self.assertEqual(target["SystemAttachmentLifetime"],"keepAlways")
            self.assertEqual(target["PreferredScreenCaptureFormat"],"screenRecording")
            obj["TestConfigurations"][0]["TestTargets"]*=2
            plan.write_bytes(plistlib.dumps(obj))
            with patch.object(Path,"glob",return_value=[plan]):
                with self.assertRaises(RuntimeError):host.enable_cover(plan)

    def test_overlap(self):
        inner=dict(request=120.,ready=122.,released=123.,end=145.,stop=148.)
        marks=dict(firstNativeRequest=124.,lastStableRecordedEndpoint=140.)
        first=dict(start=105.)
        args=[101.,50.,inner,22.,first,100.,151.,marks]
        self.assertEqual(host.overlap(*args)["stableRecorded"],140.)
        for index,value in [(0,145.),(1,30.),(3,15.),(5,110.),(6,145.)]:
            bad=args.copy();bad[index]=value
            with self.subTest(index=index,value=value):
                with self.assertRaises(RuntimeError):host.overlap(*bad)

    def full_receipt(self,root):
        def put(name,obj):
            (root/name).write_text(obj if isinstance(obj,str) else json.dumps(obj))
        put("toolchain.txt","\n".join(host.closed.TOOLCHAIN)+"\n")
        put("phone.json",dict(udid=UDID,case=host.CASE,runtime=host.closed.RUNTIME,
            ios="27.3",model=host.closed.MODEL,kind=host.closed.KIND,state="Booted",display="1",
            pixels=host.closed.PIXELS,verifiedAt=10,testStarted=20,closed=dict(epoch=22.,angle=0.),
            coverRetention=True))
        device=dict(deviceId=UDID,modelName="iPhone",deviceName=host.closed.DEVICE_NAME,architecture=host.closed.ARCH,osBuildNumber=host.closed.OS_BUILD,osVersion="27.3",platform="iOS Simulator")
        put("summary.json",dict(result="Passed",totalTestCount=1,passedTests=1,failedTests=0,
            skippedTests=0,expectedFailures=0,startTime=20.5,finishTime=103.5,devicesAndConfigurations=[dict(device=device,passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)]))
        put("checks.json",dict(callback=True,byte_match=True,catalog=True,lifecycle=dict(
            handoff=True,created=True,cancelled=False,dismissed=True,selected=True)))
        maps=[];events=[];pts=[];media={};logs=[command_line(UDID,host.CASE)]
        durations=dict(zip(host.ALL,(10.,14.,38.,82.)))
        stamps=((23,24,25,26,27,34,35,36),(40,41,42,43,44,55,56,57),
                (61,62,63,64,65,99,100,101))
        for name,t in zip(host.SIM_CLIPS,stamps):
            start,mapped,request,ready,released,done,result,stop=t
            row=dict(raw=MAPPING,display="1",pixels=host.closed.PIXELS,epoch=mapped,clip=name)
            if name==host.INNER:row.update(inner="3",innerPixels=host.INNER_PIXELS)
            maps.append(row)
            movie=root/(name+".mp4");make_fixture(movie,[i/2 for i in range(int(durations[name]*2)+1)],host.INNER_PIXELS if name==host.INNER else host.closed.PIXELS)
            for phase,epoch,fields in (
                ("request",request,dict(runner=start,codec="hevc",display="3" if name==host.INNER else "1")),
                ("ready",ready,{}),("released",released,{}),("result",result,dict(runner=done)),
                ("stop",stop,dict(alive=True,exit=0,size=movie.stat().st_size)),
                ("original",106,dict(sha256=host.d09.movie_digest(movie)))):
                events.append(dict(clip=name,phase=phase,epoch=epoch,**fields))
        final=dict(maps[-1],epoch=105);final.pop("clip")
        put("displays.txt",dict(version="duo-transition-v1",clips=maps,final=final,testFinished=104))
        attachment=host.attachment_record(self.manifest(21.5),UDID)
        movie=root/(host.COVER+".mp4");make_fixture(movie,[i/2 for i in range(int(durations[host.COVER]*2)+1)],host.closed.PIXELS,codec=b"avc1")
        attachment.update(sha256=host.d09.movie_digest(movie),bytes=movie.stat().st_size,exportedAt=107)
        put("cover-attachment.json",attachment)
        events.append(dict(clip=host.COVER,phase="attachment",epoch=108,case=attachment["case"],
            deviceId=UDID,timestamp=21.5,sha256=attachment["sha256"],size=attachment["bytes"]))
        put("clips.jsonl","\n".join(json.dumps(x) for x in events))
        for name,duration in zip(host.ALL,(10.,14.,38.,82.)):
            values=[i/2 for i in range(int(duration*2)+1)]
            pts.extend(f"{name} {i} {value}" for i,value in enumerate(values))
            pts.append(f"DECODED {name} {len(values)} maxGap 0.5")
            w,h=host.INNER_PIXELS if name==host.INNER else host.closed.PIXELS
            media[name]=dict(width=w,height=h,trackStart=0,trackDuration=duration,assetDuration=duration)
        put("pts.txt","\n".join(pts));put("media.json",media)
        logs.extend(f"D09 {name} {stamp}" for name,stamp in
            zip(host.closed.MARKS,(21.,45.,51.,52.,53.)))
        def mark(phase,t):logs.append(f"D09 transition-{phase} {t}")
        def sample(phase,t):
            opened=phase.startswith("inner")
            width,height=(951,669) if opened else (466,678)
            rows=[]
            for stamp in (t,t+.1):
                rows.append(dict(epoch=stamp,nativeRadians=host.math.pi if opened else 0.,
                    viewport=f"source=api status={'open' if opened else 'closed'} deg={180 if opened else 0} size={width}x{height} axis={'vertical' if opened else 'none'} seam={width/2 if opened else 0} title=OrbitHarbor",
                    appFrame=[0,0,width,height],
                    ink=[dict(index=i,text=text,frame=[20,30+i*35,200,30]) for i,text in enumerate(host.endpoint.TEXT)]))
            put(f"transition-{phase}.json",rows);mark(phase,t+.2)
        def request(phase,t,opened):
            put(f"transition-{phase}-request.json",dict(epoch=t,fromRadians=0 if opened else host.math.pi,
                toRadians=host.math.pi if opened else 0))
            mark(phase+"-request",t+.1);mark(phase+"-returned",t+.2)
        def controls(phase,t):
            for i,suffix in enumerate(("tools","listen","listen-enabled","hide")):
                mark(phase+"-"+suffix,t+i*.1)
        sample("outer-ready",59.);sample("outer-before",66.);request("unfold",68.,True)
        sample("inner",72.);controls("inner",74.);sample("inner-controls",76.)
        request("fold",80.,False);sample("outer-after",86.);controls("outer",88.)
        sample("outer-controls",94.);sample("outer-final",102.)
        put("run.log","\n".join(logs))

    def test_outer_metadata_review_is_not_optical_proof(self):
        span=dict(first=0.,span=.5,maxGap=.25)
        report=host.closed.capture_span_review(span,25.,27.,34.,36.)
        self.assertTrue(report["reviewRequired"])
        for bad in [dict(span,first=1000.),dict(span,span=20.)]:
            with self.assertRaises(RuntimeError):
                host.closed.capture_span_review(bad,25.,27.,34.,36.)

    def test_sparse_active_panel_rejected(self):
        sparse=dict(first=0.,stamps=[0.,38.])
        with self.assertRaises(RuntimeError):host.active_samples(sparse,63.,64.,72.,80.)
        dense=dict(first=0.,stamps=[0.,10.,12.,14.,38.])
        self.assertEqual(host.active_samples(dense,63.,64.,72.,80.),3)

    def test_full_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.full_receipt(root);host.validate(root)
            for name,key,value in [
                ("media.json",host.COVER,dict(width=2007,height=2853,trackStart=0,trackDuration=82,assetDuration=82)),
                ("cover-attachment.json","sha256","0"*64),
                ("phone.json","model","iPhone17,1"),
                ("displays.txt","testFinished",90),
            ]:
                self.full_receipt(root)
                path=root/name;obj=json.loads(path.read_text());obj[key]=value;path.write_text(json.dumps(obj))
                with self.subTest(name=name):
                    with self.assertRaises((RuntimeError,ValueError)):host.validate(root)

    def test_seal_allowlist(self):
        self.assertEqual(set(host.EVIDENCE),verify.DUO_TRANSITION)
        import seal
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            for name in host.EVIDENCE:
                (out/name).write_bytes(name.encode())
            s=io.BytesIO()
            with patch.object(seal,"ALLOWED",host.EVIDENCE):
                seal.pack(out,s,"pass","1","a"*40)
            s.seek(0)
            self.assertEqual(verify.check_bundle(s,"1","a"*40,verify.DUO_TRANSITION),"pass")
            s.seek(0)
            with self.assertRaises(verify.ReceiptError):verify.check_bundle(s,"1","a"*40,verify.D09)

if __name__=="__main__": unittest.main()
