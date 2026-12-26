"""Synthetic schema/allowlist tests; no native receipt, movie or keys."""
import io,json,sys,tarfile,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import receipt as r
import harness as h
sys.path.insert(0,str(Path("ci").resolve()))
MARKS=["provenance-capture-start","docx-all-11","provenance-baseline","provenance-original","provenance-positive","provenance-tamper","provenance-stale-hit","provenance-unavailable","provenance-rejected","provenance-restore","provenance-retry","provenance-recovered-hit","provenance-original","provenance-restored"]
class Receipt(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.out=Path(self.tmp.name)
  self.write("toolchain.txt","Xcode 27.3\nBuild version 27C47\n27.3\n")
  self.obj("phone.json",dict(runtime=h.RUNTIME,ios="27.3",model="iPhone18,3",kind=h.DEVICE_TYPE,state="Booted",case=h.CASE,display="0",pixels=[100,200]))
  self.write("displays.txt","synthetic mapping")
  (self.out/"01-provenance.mp4").write_bytes(b"synthetic byte string, not native footage")
  digest,size=h.digest_movie(self.out/"01-provenance.mp4")
  self.clips=[dict(clip="01-provenance",phase=p,epoch=t) for p,t in zip(("request","ready","released","result","stop","original"),(1,2,3,12,13,14))]
  self.clips[0].update(codec="hevc",display="0")
  self.clips[4].update(alive=True,completed=True,exit=0)
  self.clips[5].update(sha256=digest,size=size);self.rows("clips.jsonl",self.clips)
  self.stages=[dict(stage=s,epoch=4+i,digest=d,length=34090,record_sha="a"*64,paragraph=3,same_progress=True) for i,(s,d) in enumerate(zip(h.STAGES,[h.ORIGINAL,h.ORIGINAL,h.ALTERED,h.ALTERED,h.ORIGINAL,h.ORIGINAL]))]
  self.rows("stages.jsonl",self.stages)
  self.obj("summary.json",dict(result="Passed",totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0))
  self.obj("cleanup.json",dict(cleanupConfirmed=True,missing={}))
  self.write("run.log","".join("D09 "+m+" 0\n" for m in MARKS))
  self.write("recorder.log","Recording started")
  self.write("pts.txt","01-provenance 0 0.0\n01-provenance 1 10.0\nDECODED 01-provenance 2 maxGap 10.0 codec hevc\n")
  self.mock=patch("record_phone_layout.panel",return_value=("0",[100,200]));self.mock.start()
 def tearDown(self):self.mock.stop();self.tmp.cleanup()
 def write(self,n,s):self.out.joinpath(n).write_text(s)
 def obj(self,n,v):self.write(n,json.dumps(v))
 def rows(self,n,v):self.write(n,"".join(json.dumps(x)+"\n" for x in v))
 def test_valid_schema(self):r.validate(self.out)
 def test_digest(self):
  self.write("01-provenance.mp4","wrong")
  with self.assertRaises(RuntimeError):r.validate(self.out)
 def test_progress(self):
  self.stages[4]["record_sha"]="b"*64;self.rows("stages.jsonl",self.stages)
  with self.assertRaises(RuntimeError):r.validate(self.out)
 def test_source(self):
  self.stages[2]["digest"]=h.ORIGINAL;self.rows("stages.jsonl",self.stages)
  with self.assertRaises(RuntimeError):r.validate(self.out)
 def test_codec(self):
  self.clips[0]["codec"]="h264";self.rows("clips.jsonl",self.clips)
  with self.assertRaises(RuntimeError):r.validate(self.out)
 def test_cleanup(self):
  self.obj("cleanup.json",dict(cleanupConfirmed=False))
  with self.assertRaises(RuntimeError):r.validate(self.out)
 def test_mark(self):
  self.write("run.log","".join("D09 "+m+" 0\n" for m in MARKS[:-1]))
  with self.assertRaises(RuntimeError):r.validate(self.out)
 def test_pts(self):
  self.write("pts.txt","01-provenance 0 0\n01-provenance 1 0\nDECODED 01-provenance 2 maxGap 0 codec hevc\n")
  with self.assertRaises(RuntimeError):r.validate(self.out)
 def test_missing_pass(self):
  (self.out/"pts.txt").unlink()
  with self.assertRaises(OSError):r.seal(self.out,"pass","1","a"*40,io.BytesIO())
 def test_allowlist(self):
  self.write("unexpected","synthetic denied");(self.out/"pts.txt").unlink()
  b=io.BytesIO();r.seal(self.out,"fail","1","a"*40,b);b.seek(0)
  with tarfile.open(fileobj=b) as z:
   self.assertNotIn("unexpected",z.getnames()); m=json.load(z.extractfile("manifest.json"))
   self.assertEqual(m["missing"],["pts.txt"]);self.assertEqual(m["result"],"fail")
 def test_duplicate(self):
  self.write("cleanup.json",'{"cleanupConfirmed":false,"cleanupConfirmed":true}')
  with self.assertRaises(RuntimeError):r.validate(self.out)
if __name__=="__main__":unittest.main()
