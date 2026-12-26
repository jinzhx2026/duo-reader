"""Synthetic timing/MP4-metadata and source contract tests; NO native evidence."""
import json,struct,subprocess,tempfile,unittest,uuid,sys
from pathlib import Path
from unittest.mock import patch
import gate as g
REPO=Path(sys.argv.pop(1)).resolve()
def box(kind,raw):return struct.pack(">I4s",len(raw)+8,kind)+raw
def full(kind,raw):return box(kind,b"\0\0\0\0"+raw)
def metadata_only(path,pts,*,pixels=g.PIXELS,codec=b"hvc1"):
    scale=600;step=3000;ticks=[round(t*scale) for t in pts];n=len(ticks)
    visual=bytearray(78);struct.pack_into(">HH",visual,24,*pixels)
    stsd=full(b"stsd",struct.pack(">I",1)+box(codec,visual))
    stsz=full(b"stsz",struct.pack(">II",1,n))
    stts=full(b"stts",struct.pack(">III",1,n,step))
    ctts=full(b"ctts",struct.pack(">I",n)+b"".join(struct.pack(">Ii",1,t-i*step) for i,t in enumerate(ticks)))
    mdhd=full(b"mdhd",struct.pack(">IIII",0,0,scale,n*step)+b"\0"*4)
    hdlr=full(b"hdlr",b"\0"*4+b"vide"+b"\0"*12)
    stbl=box(b"stbl",stsd+stsz+stts+ctts)
    mdia=box(b"mdia",mdhd+hdlr+box(b"minf",stbl))
    path.write_bytes(box(b"mdat",b"x"*n)+box(b"moov",box(b"trak",mdia)))
class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.commit=subprocess.check_output(["git","-C",str(REPO),"rev-parse","HEAD"],text=True).strip()
        prep=g.module(REPO,"ci/knowledge-two-files-lifecycle-draft/prepare_build.py")
        rows=prep.source_rows(REPO,cls.commit)
        cls.manifest=dict(sourceCommit=cls.commit,trees=prep.TREES,sourceSHA256={k:g.sha(v) for k,v in rows.items()},case=g.CASE,scope="diagnostic source only")
        cls.pins=dict(apps={b:"a"*64 for b in (prep.BUNDLE,prep.RUNNER,*prep.DONORS)},xctestPluginSHA256="b"*64,xctestrunSHA256="c"*64)
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name).resolve()
        self.udid=str(uuid.uuid4()).upper();self.name="DuoKnowledge-"+str(uuid.uuid4())
        self.phone=dict(udid=self.udid,name=self.name,ios="27.3",model="iPhone18,3",kind=g.TYPE,display="0",pixels=g.PIXELS,case=g.CASE)
        self.put("source-manifest.json",self.manifest);self.put("binary-pins.json",self.pins);self.put("phone.json",self.phone)
        self.put("displays.txt","(0) LCD:\n Screen Type: Integrated\n Screen ID: 0\n Pixel Size: {1206,2622}\n")
        self.summary=dict(result="Passed",totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0,startTime=103.1,finishTime=130,
            devicesAndConfigurations=[dict(device=dict(deviceId=self.udid,deviceName=self.name,modelName="iPhone 17",architecture="arm64",osVersion="27.3",osBuildNumber="24C64",platform="iOS Simulator"),passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)])
        self.put("summary.json",self.summary);self.put("cleanup.json",dict(udid=self.udid,created=True,cleanupConfirmed=True))
        self.events=[dict(event="device-created",epoch=1,udid=self.udid,name=self.name),
                     dict(event="record-request",epoch=101,codec="hevc",display="0"),dict(event="record-ready",epoch=102),dict(event="test-start",epoch=103)]
        self.log=["/Applications/Xcode.app/Contents/Developer/usr/bin/xcodebuild test-without-building -xctestrun /build/DuoReader_iphonesimulator27.3-arm64.xctestrun -destination 'platform=iOS Simulator,id="+self.udid+"' -parallel-testing-enabled NO -resultBundlePath /private/Phone.xcresult -only-testing:"+g.CASE,
                  "Test Case '-[DuoReaderUITests.KnowledgeTwoFilesTests testTwoFilesKnowledgeReturn]' started."]
        for i,s in enumerate(g.STAGES):
            t=104+i*2
            self.events.extend([dict(event="checkpoint",epoch=t+.1,stage=s,requestEpoch=t),dict(event="ack",epoch=t+.2,stage=s)])
            self.log.append("D09 "+s+" "+str(t+.25))
        self.log.append("Test Case '-[DuoReaderUITests.KnowledgeTwoFilesTests testTwoFilesKnowledgeReturn]' passed (26 seconds).")
        self.put("xctest.log","\n".join(self.log))
        self.put("record.log","Recording started\n")
        self.events.extend([dict(event="record-stop",epoch=132),dict(event="diagnostic-complete",epoch=133,state="state checkpoints only; native original recording and receipt still required",acceptance="unverified-original-sample-and-visual-gates")])
        self.encoded([0,5,10,15,20,25,30]);self.decoded([0,5,10,15,20,25,30])
    def put(self,name,value):
        (self.out/name).write_text(value if isinstance(value,str) else json.dumps(value))
    def event_rows(self):
        self.put("events.jsonl","\n".join(json.dumps(x) for x in self.events))
    def encoded(self,pts,**kw):
        metadata_only(self.out/(g.STEM+".mp4"),pts,**kw)
        self.events[-2].update(g.movie_identity(self.out));self.event_rows()
    def decoded(self,pts):
        gap=max(b-a for a,b in zip(pts,pts[1:]))
        raw=("".join(f"{g.STEM} {i} {t}\n" for i,t in enumerate(pts))+f"DECODED {g.STEM} {len(pts)} maxGap {gap} codec hevc\n").encode()
        (self.out/"pts.txt").write_bytes(raw)
        self.put("decoder.json",dict(sourceSHA256=g.sha(g.decoder_source(REPO)),original=g.movie_identity(self.out),ledgerSHA256=g.sha(raw),
                  toolchain=["Xcode 27.3","Build version 27C47","27.3"],architecture="arm64"))
    def verify(self):return g.evaluate(REPO,self.out,commit=self.commit,expected_udid=self.udid)
    def rejects(self,pattern):
        with self.assertRaisesRegex((RuntimeError,ValueError),pattern):self.verify()
    def test_positive_synthetic_metadata_only(self):
        r=self.verify();self.assertEqual(r["samples"],7)
        self.assertEqual(r["nativeVisualAcceptance"],"not-evaluated")
        self.assertEqual(r["receipt"],"not-created")
    def test_duplicate_encoded_pts_omitted_by_decoder(self):
        self.encoded([0,5,5,10,15,20,25,30]);self.decoded([0,5,10,15,20,25,30])
        self.rejects("duplicate original encoded")
    def test_unique_omission(self):
        self.encoded([0,2.5,5,10,15,20,25,30]);self.decoded([0,5,10,15,20,25,30])
        self.rejects("omitted original encoded")
    def test_same_count_wrong_pts(self):
        self.encoded([0,4,10,15,20,25,30]);self.decoded([0,5,10,15,20,25,30])
        self.rejects("differ from original")
    def test_bframe_metadata_reordered_exact(self):
        self.encoded([0,10,5,15,20,25,30]);self.decoded([0,5,10,15,20,25,30]);self.verify()
    def test_wrong_codec(self):
        self.encoded([0,5,10,15,20,25,30],codec=b"avc1");self.decoded([0,5,10,15,20,25,30]);self.rejects("codec")
    def test_wrong_pixels(self):
        self.encoded([0,5,10,15,20,25,30],pixels=(100,200));self.decoded([0,5,10,15,20,25,30]);self.rejects("dimensions")
    def test_decoder_duplicate_rows(self):
        self.decoded([0,5,5,10,15,20,25,30]);self.rejects("non-increasing decoded")
    def test_short_original(self):
        self.encoded([0,5,10]);self.decoded([0,5,10]);self.rejects("duration")
    def test_other_movie(self):
        (self.out/"other.mov").write_bytes(b"x");self.rejects("exact one")
    def test_wrong_uuid(self):
        self.summary["devicesAndConfigurations"][0]["device"]["deviceId"]=str(uuid.uuid4()).upper()
        self.put("summary.json",self.summary);self.rejects("device identity")
    def test_wrong_model(self):
        self.summary["devicesAndConfigurations"][0]["device"]["modelName"]="iPhone"
        self.put("summary.json",self.summary);self.rejects("device identity")
    def test_failed_summary(self):
        self.summary["result"]="Failed";self.put("summary.json",self.summary);self.rejects("XCTest result")
    def test_wrong_case_invocation(self):
        self.log[0]=self.log[0].replace(g.CASE,"DuoReaderUITests/Other/test")
        self.put("xctest.log","\n".join(self.log));self.rejects("wrong actual XCTest case")
    def test_duplicate_marker(self):
        self.log.insert(3,self.log[2]);self.put("xctest.log","\n".join(self.log));self.rejects("checkpoint marks")
    def test_missing_ack(self):
        self.events.pop(5);self.event_rows();self.rejects("lifecycle event")
    def test_wrong_stage_order(self):
        self.events[4]["stage"]=g.STAGES[1];self.event_rows();self.rejects("checkpoint route order")
    def test_outside_capture(self):
        self.events[4]["requestEpoch"]=50;self.event_rows();self.rejects("request/ACK")
    def test_cleanup_wrong_id(self):
        self.put("cleanup.json",dict(udid=str(uuid.uuid4()).upper(),created=True,cleanupConfirmed=True));self.rejects("cleanup")
    def test_changed_original(self):
        (self.out/(g.STEM+".mp4")).write_bytes(b"changed");self.rejects("hash/size")
    def test_wrong_ledger_hash(self):
        d=json.loads((self.out/"decoder.json").read_text());d["ledgerSHA256"]="e"*64;self.put("decoder.json",d);self.rejects("decoder provenance")
    def test_source_manifest_drift(self):
        m=json.loads((self.out/"source-manifest.json").read_text());m["sourceSHA256"]["project.yml"]="e"*64;self.put("source-manifest.json",m);self.rejects("source manifest")
    def test_duplicate_json_key(self):
        (self.out/"phone.json").write_text(json.dumps(self.phone)[:-1]+',"display":"0"}');self.rejects("duplicate JSON")
if __name__=="__main__":unittest.main()
