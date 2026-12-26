"""Synthetic MP4 metadata only, no native decoder, video or receipt."""
import json,struct,sys,tempfile,unittest
from pathlib import Path
import original as o
import host as h
REPO=Path(sys.argv.pop(1)).resolve()
def box(k,v):return struct.pack(">I4s",len(v)+8,k)+v
def full(k,v):return box(k,b"\0"*4+v)
def metadata(path,pts,codec=b"hvc1",pixels=o.PIXELS):
    ticks=[round(t*600) for t in pts];n=len(ticks);step=150
    visual=bytearray(78);struct.pack_into(">HH",visual,24,*pixels)
    stsd=full(b"stsd",struct.pack(">I",1)+box(codec,visual))
    stsz=full(b"stsz",struct.pack(">II",1,n))
    stts=full(b"stts",struct.pack(">III",1,n,step))
    ctts=full(b"ctts",struct.pack(">I",n)+b"".join(struct.pack(">Ii",1,t-i*step) for i,t in enumerate(ticks)))
    mdhd=full(b"mdhd",struct.pack(">IIII",0,0,600,n*step)+b"\0"*4)
    hdlr=full(b"hdlr",b"\0"*4+b"vide"+b"\0"*12)
    path.write_bytes(box(b"mdat",b"x"*n)+box(b"moov",box(b"trak",box(b"mdia",mdhd+hdlr+box(b"minf",box(b"stbl",stsd+stsz+stts+ctts))))))
class Offline(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.out=Path(tmp.name).resolve()
    def fixture(self,encoded,decoded,**kw):
        metadata(self.out/(o.STEM+".mp4"),encoded,**kw)
        identity=o.identity(self.out)
        gap=max(b-a for a,b in zip(decoded,decoded[1:]))
        ledger=("".join(f"{o.STEM} {i} {t}\n" for i,t in enumerate(decoded))+f"DECODED {o.STEM} {len(decoded)} maxGap {gap} codec hevc\n").encode()
        (self.out/"pts.txt").write_bytes(ledger)
        (self.out/"decoder.json").write_text(json.dumps(dict(sourceSHA256=h.sha(o.decoder_source(REPO)),original=identity,ledgerSHA256=h.sha(ledger),
                      toolchain=["Xcode 27.3","Build version 27C47","27.3"],architecture="arm64")))
        return identity
    def test_exact_generic_decoder_source(self):
        raw=o.decoder_source(REPO)
        self.assertEqual(h.sha(raw),"8b15cdace92d86fc380db8b10fb01d580c42b4fb75258107b0ad747ab5f9fa52")
        self.assertNotIn(b"01-provenance",raw)
    def test_positive_synthetic_only(self):
        d=self.fixture([0,.5,.25],[0,.25,.5])
        r=o.verify_samples(REPO,self.out,recorded_identity=d)
        self.assertEqual(r["samples"]["count"],3);self.assertEqual(r["visual"],"not-evaluated")
    def test_duplicate_encoded_suppression(self):
        d=self.fixture([0,.25,.25,.5],[0,.25,.5])
        with self.assertRaisesRegex(RuntimeError,"duplicate original encoded"):o.verify_samples(REPO,self.out,recorded_identity=d)
    def test_unique_omission(self):
        d=self.fixture([0,.125,.25,.5],[0,.25,.5])
        with self.assertRaisesRegex(RuntimeError,"omitted original encoded"):o.verify_samples(REPO,self.out,recorded_identity=d)
    def test_wrong_codec_dimensions(self):
        d=self.fixture([0,.25,.5],[0,.25,.5],codec=b"avc1")
        with self.assertRaisesRegex(RuntimeError,"codec"):o.verify_samples(REPO,self.out,recorded_identity=d)
        d=self.fixture([0,.25,.5],[0,.25,.5],pixels=[100,200])
        with self.assertRaisesRegex(RuntimeError,"dimensions"):o.verify_samples(REPO,self.out,recorded_identity=d)
if __name__=="__main__":unittest.main()
