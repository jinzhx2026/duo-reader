"""Synthetic schema/allowlist tests; no native receipt, movie or keys."""
import io,json,struct,sys,tarfile,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import receipt as r
import harness as h
sys.path.insert(0,str(Path("ci").resolve()))
MARKS=["provenance-capture-start","docx-all-11","provenance-baseline","provenance-original","provenance-positive","provenance-tamper","provenance-stale-hit","provenance-unavailable","provenance-rejected","provenance-restore","provenance-retry","provenance-recovered-hit","provenance-original","provenance-restored"]
def box(kind,payload):
 return struct.pack(">I4s",len(payload)+8,kind)+payload
def full(kind,payload):
 return box(kind,b"\0\0\0\0"+payload)
def metadata_only_movie(path,pts,*,pixels=(100,200),codec=b"hvc1",order=None):
 # No real compressed footage: exercise untouched encoded sample metadata.
 ticks=[round(v*600) for v in (pts if order is None else order)]
 count=len(ticks);step=3000
 visual=bytearray(78);struct.pack_into(">HH",visual,24,*pixels)
 stsd=full(b"stsd",struct.pack(">I",1)+box(codec,visual))
 stsz=full(b"stsz",struct.pack(">II",1,count))
 stts=full(b"stts",struct.pack(">III",1,count,step))
 ctts=full(b"ctts",struct.pack(">I",count)+b"".join(struct.pack(">Ii",1,p-i*step) for i,p in enumerate(ticks)))
 mdhd=full(b"mdhd",struct.pack(">IIII",0,0,600,count*step)+b"\0"*4)
 hdlr=full(b"hdlr",struct.pack(">I4s",0,b"vide")+b"\0"*12)
 stbl=box(b"stbl",stsd+stsz+stts+ctts)
 mdia=box(b"mdia",mdhd+hdlr+box(b"minf",stbl))
 path.write_bytes(box(b"mdat",b"x"*count)+box(b"moov",box(b"trak",mdia)))
class Receipt(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.out=Path(self.tmp.name)
  self.write("toolchain.txt","Xcode 27.3\nBuild version 27C47\n27.3\n")
  self.obj("phone.json",dict(runtime=h.RUNTIME,ios="27.3",model="iPhone18,3",kind=h.DEVICE_TYPE,state="Booted",case=h.CASE,display="0",pixels=[100,200]))
  self.write("displays.txt","synthetic mapping")
  metadata_only_movie(self.out/"01-provenance.mp4",[0,5,10])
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
  self.decoded([0,5,10])
  self.mock=patch("record_phone_layout.panel",return_value=("0",[100,200]));self.mock.start()
 def tearDown(self):self.mock.stop();self.tmp.cleanup()
 def write(self,n,s):self.out.joinpath(n).write_text(s)
 def obj(self,n,v):self.write(n,json.dumps(v))
 def rows(self,n,v):self.write(n,"".join(json.dumps(x)+"\n" for x in v))
 def encoded(self,pts,**kw):
  metadata_only_movie(self.out/"01-provenance.mp4",pts,**kw)
  digest,size=h.digest_movie(self.out/"01-provenance.mp4")
  self.clips[5].update(sha256=digest,size=size);self.rows("clips.jsonl",self.clips)
 def decoded(self,pts):
  gap=max(b-a for a,b in zip(pts,pts[1:]))
  self.write("pts.txt","".join(f"01-provenance {i} {p}\n" for i,p in enumerate(pts))+f"DECODED 01-provenance {len(pts)} maxGap {gap} codec hevc\n")
 def test_exact_b_frame_reorder(self):
  self.encoded([0,5,10],order=[0,10,5])
  r.validate(self.out)
 def test_duplicate_encoded_pts_silently_suppressed(self):
  self.encoded([0,5,5,10])
  # Strictly increasing native rows, valid summary and wall span,
  # but fewer rows because decoder dropped the duplicate.
  with self.assertRaisesRegex(RuntimeError,"duplicate original encoded"):r.validate(self.out)
 def test_omitted_unique_encoded_sample(self):
  self.encoded([0,2.5,5,10])
  with self.assertRaisesRegex(RuntimeError,"omitted original encoded"):r.validate(self.out)
 def test_same_count_wrong_decoded_pts(self):
  self.encoded([0,4,10])
  with self.assertRaisesRegex(RuntimeError,"differ from original"):r.validate(self.out)
 def test_native_reordered_rows_rejected(self):
  self.decoded([0,10,5])
  with self.assertRaisesRegex(RuntimeError,"PTS"):r.validate(self.out)
 def test_wrong_encoded_codec(self):
  self.encoded([0,5,10],codec=b"avc1")
  with self.assertRaisesRegex(RuntimeError,"unexpected original video codec"):r.validate(self.out)
 def test_wrong_encoded_dimensions(self):
  self.encoded([0,5,10],pixels=(101,200))
  with self.assertRaisesRegex(RuntimeError,"encoded LCD dimensions"):r.validate(self.out)
 def test_duplicate_cannot_seal_pass(self):
  self.encoded([0,5,5,10])
  stream=io.BytesIO()
  with self.assertRaisesRegex(RuntimeError,"duplicate original encoded"):
   r.seal(self.out,"pass","1","a"*40,stream)
  self.assertEqual(stream.getvalue(),b"")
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
