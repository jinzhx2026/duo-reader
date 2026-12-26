"""Offline metadata-only fixtures; not an actual native recording."""
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

CI=Path(__file__).resolve().parent
sys.path.insert(0,str(CI))
import d09_original_gate as gate


def box(kind,payload):
    return struct.pack(">I4s",len(payload)+8,kind)+payload


def full(kind,payload):
    return box(kind,b"\0\0\0\0"+payload)


def make_fixture(path,pts,pixels,codec=b"hvc1",*,order=None):
    # Synthetic MP4 timing table only, never a real decodable recording.
    ticks=[round(v*600) for v in pts]
    decode_order=list(ticks if order is None else order)
    count=len(decode_order);step=150
    offsets=[p-i*step for i,p in enumerate(decode_order)]
    visual=bytearray(78)
    struct.pack_into(">HH",visual,24,*pixels)
    stsd=full(b"stsd",struct.pack(">I",1)+box(codec,visual))
    stsz=full(b"stsz",struct.pack(">II",1,count))
    stts=full(b"stts",struct.pack(">III",1,count,step))
    ctts=full(b"ctts",struct.pack(">I",count)+b"".join(struct.pack(">Ii",1,x) for x in offsets))
    mdhd=full(b"mdhd",struct.pack(">IIII",0,0,600,count*step)+b"\0"*4)
    hdlr=full(b"hdlr",struct.pack(">I4s",0,b"vide")+b"\0"*12)
    stbl=box(b"stbl",stsd+stsz+stts+ctts)
    mdia=box(b"mdia",mdhd+hdlr+box(b"minf",stbl))
    path.write_bytes(box(b"mdat",b"x"*count)+box(b"moov",box(b"trak",mdia)))

TXT="DuoReaderUITests/FilesRootTests/testExportPickAndRead"
SHARE="DuoReaderUITests/NativeShareTests/testFilesShareTXTAndRead"
UDID="AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA"
MAP="""    (1) LCD:
        Screen ID: 1
        Screen Type: Integrated
        Pixel Size: {1206, 2622}
"""


class NativeOriginalGateTest(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out=Path(folder.name)

    def put(self,name,obj):
        (self.out/name).write_text(obj if isinstance(obj,str) else json.dumps(obj))

    def get(self,name):
        return json.loads((self.out/name).read_text())

    def fixture(self,case=TXT):
        self.put("toolchain.txt","\n".join(gate.TOOLCHAIN)+"\n")
        self.put("phone.json",dict(case=case,model="iPhone18,3",kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",
            runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",ios="27.3",state="Booted",
            pixels=gate.PIXELS,display="1",udid=UDID))
        self.put("displays.txt",MAP)
        self.put("summary.json",dict(result="Passed",totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0,
            devicesAndConfigurations=[dict(device=dict(deviceId=UDID,osVersion="27.3",platform="iOS Simulator"))]))
        self.put("checks.json",{"synthetic":True})
        self.put("run.log","synthetic metadata tests only\n")
        rows=[];pts=[]
        for i,name in enumerate(gate.CLIPS):
            movie=self.out/(name+".mp4")
            make_fixture(movie,[0,.25,.5],gate.PIXELS,order=[0,300,150])
            base=100+i*10
            rows.extend(dict(clip=name,phase=phase,epoch=base+index,**fields)
                for index,(phase,fields) in enumerate([
                    ("request",dict(runner=base-.1,display="1",codec="hevc")),
                    ("ready",{}),("released",{}),("result",dict(runner=base+2.9)),
                    ("stop",dict(alive=True,exit=0,size=movie.stat().st_size)),
                    ("original",dict(sha256=gate.d09.movie_digest(movie))),
                ]))
            pts.extend([f"{name} 0 0.0",f"{name} 1 0.25",f"{name} 2 0.5",f"DECODED {name} 3 maxGap 0.25"])
        self.put("clips.jsonl","\n".join(json.dumps(row) for row in rows))
        self.put("pts.txt","\n".join(pts))

    def refresh_event_digest(self,name):
        movie=self.out/(name+".mp4")
        rows=[json.loads(line) for line in (self.out/"clips.jsonl").read_text().splitlines()]
        for row in rows:
            if row["clip"]==name:
                if row["phase"]=="stop":row["size"]=movie.stat().st_size
                if row["phase"]=="original":row["sha256"]=gate.d09.movie_digest(movie)
        self.put("clips.jsonl","\n".join(json.dumps(row) for row in rows))

    def manifest(self):
        files={name:{"bytes":(self.out/name).stat().st_size,"sha256":gate.d09.movie_digest(self.out/name)}
               for name in gate.MEMBERS}
        self.put("manifest.json",dict(version="D09-1",result="pass",run="123",commit="a"*40,missing=[],files=files))

    def test_default_txt_two_named_originals(self):
        self.fixture()
        result=gate.verify(self.out,case=TXT)
        self.assertEqual(result["mode"],"pre-seal")
        self.assertEqual([result["originals"][n]["count"] for n in gate.CLIPS],[3,3])

    def test_default_share_and_authenticated_manifest(self):
        self.fixture(SHARE);self.manifest()
        result=gate.verify(self.out,case=SHARE,manifest_run="123",manifest_commit="a"*40)
        self.assertEqual(result["mode"],"manifest-bound-replay")

    def test_silent_duplicate_and_decoder_omission_rejected(self):
        self.fixture()
        name="02-import"
        make_fixture(self.out/(name+".mp4"),[0,.25,.25],gate.PIXELS)
        self.refresh_event_digest(name)
        path=self.out/"pts.txt"
        path.write_text(path.read_text().replace("02-import 2 0.5\n","").replace("DECODED 02-import 3","DECODED 02-import 2"))
        with self.assertRaisesRegex(RuntimeError,"duplicate original encoded"):
            gate.verify(self.out,case=TXT)

    def test_missing_or_extra_original_file(self):
        self.fixture();(self.out/"01-export.mp4").unlink()
        with self.assertRaisesRegex(RuntimeError,"exactly both"):gate.verify(self.out,case=TXT)
        self.fixture();(self.out/"extra.MP4").write_bytes(b"x")
        with self.assertRaisesRegex(RuntimeError,"exactly both"):gate.verify(self.out,case=TXT)

    def test_missing_sample_even_when_decoder_count_self_consistent(self):
        self.fixture()
        p=self.out/"pts.txt"
        p.write_text(p.read_text().replace("02-import 2 0.5\n","").replace("DECODED 02-import 3","DECODED 02-import 2"))
        with self.assertRaisesRegex(RuntimeError,"omitted"):gate.verify(self.out,case=TXT)

    def test_mismatched_and_extra_decoder_rows(self):
        for a,b in [("02-import 2 0.5","02-import 3 0.5"),
                    ("02-import 2 0.5","02-import 2 0.25"),
                    ("DECODED 02-import 3 maxGap 0.25","DECODED 02-import 3 maxGap 0.5"),
                    ("02-import 2 0.5","02-import 2 0.6"),
                    ("DECODED 01-export 3","DECODED 01-export 4")]:
            self.fixture()
            p=self.out/"pts.txt";p.write_text(p.read_text().replace(a,b))
            with self.subTest(a=a,b=b):
                with self.assertRaises(RuntimeError):gate.verify(self.out,case=TXT)
        self.fixture();p=self.out/"pts.txt";p.write_text(p.read_text()+"\n03-extra 0 0.0")
        with self.assertRaisesRegex(RuntimeError,"additional"):gate.verify(self.out,case=TXT)
        self.fixture();p=self.out/"pts.txt";p.write_text(p.read_text()+"\nNon-increasing PTS 02-import 0.25 0.25")
        with self.assertRaises(RuntimeError):gate.verify(self.out,case=TXT)

    def test_encoded_dimension_codec_digest_and_case_not_substitutable(self):
        self.fixture()
        with self.assertRaisesRegex(RuntimeError,"identity"):gate.verify(self.out,case=SHARE)
        path=self.out/"02-import.mp4"
        make_fixture(path,[0,.25,.5],[1398,2034])
        self.refresh_event_digest("02-import")
        with self.assertRaisesRegex(RuntimeError,"dimensions"):gate.verify(self.out,case=TXT)
        make_fixture(path,[0,.25,.5],gate.PIXELS,codec=b"avc1")
        self.refresh_event_digest("02-import")
        with self.assertRaisesRegex(RuntimeError,"codec"):gate.verify(self.out,case=TXT)
        self.fixture();path.write_bytes(b"changed")
        with self.assertRaisesRegex(RuntimeError,"hash mismatch"):gate.verify(self.out,case=TXT)

    def test_manifest_absent_or_failed_or_wrong_identity_or_hash(self):
        self.fixture()
        with self.assertRaisesRegex(RuntimeError,"not present"):gate.verify(self.out,case=TXT,manifest_run="1",manifest_commit="a"*40)
        self.manifest()
        with self.assertRaisesRegex(RuntimeError,"identity"):gate.verify(self.out,case=TXT)
        with self.assertRaisesRegex(RuntimeError,"identity"):gate.verify(self.out,case=TXT,manifest_run="456",manifest_commit="a"*40)
        m=self.get("manifest.json");m["result"]="fail";self.put("manifest.json",m)
        with self.assertRaisesRegex(RuntimeError,"historical receipt"):gate.verify(self.out,case=TXT,manifest_run="123",manifest_commit="a"*40)
        self.manifest();self.put("checks.json",{"changed":True})
        with self.assertRaisesRegex(RuntimeError,"manifest byte/hash"):gate.verify(self.out,case=TXT,manifest_run="123",manifest_commit="a"*40)

    def test_exact_single_phone_id_and_native_pass_required(self):
        self.fixture()
        phone=self.get("phone.json");phone["model"]="iPhone19,4";self.put("phone.json",phone)
        with self.assertRaisesRegex(RuntimeError,"single-phone"):gate.verify(self.out,case=TXT)
        self.fixture()
        summary=self.get("summary.json");summary["result"]="Failed";self.put("summary.json",summary)
        with self.assertRaisesRegex(RuntimeError,"did not pass"):gate.verify(self.out,case=TXT)

if __name__=="__main__":unittest.main()
