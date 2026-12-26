"""Synthetic metadata-only MP4 fixtures: never decoded actual video evidence."""
import os
import struct
from pathlib import Path
import tempfile
import unittest

import duo_files as closed
import original_sample_table as table


def box(kind, payload):
    return struct.pack(">I4s",len(payload)+8,kind)+payload


def full(kind,payload):
    return box(kind,b"\0\0\0\0"+payload)


def make_fixture(path, pts, pixels=(1398,2034), codec=b"hvc1", *, order=None):
    ticks=[round(v*600) for v in pts]
    decode_order=list(ticks if order is None else order)
    count=len(decode_order);step=150
    # Metadata-only synthetic fixture with one byte per encoded sample.
    # Never use it as a real decodable video, actual native receipt or R&D result.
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


def command_line(udid,case):
    return ('    /Applications/Xcode_27.3.app/Contents/Developer/usr/bin/xcodebuild test-without-building '
        '-xctestrun build/Build/Products/DuoReader_iphonesimulator27.3-arm64.xctestrun '
        f'-destination "platform=iOS Simulator,id={udid}" -parallel-testing-enabled NO '
        f'-resultBundlePath citation-proof/Phone.xcresult "-only-testing:{case}"')


class SampleTable(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/"fixture.mp4"

    def test_exact_original_presentation_and_b_reordering(self):
        make_fixture(self.path,[0,.25,.5],order=[0,300,150])
        self.assertEqual(table.read(self.path)["compositionPTS"],[0,300,150])
        self.assertEqual(table.verify(self.path,[0,.25,.5],[1398,2034],hevc=True)["count"],3)

    def test_silent_duplicate_decoder_suppression_rejected(self):
        make_fixture(self.path,[0,.25,.25])
        with self.assertRaisesRegex(RuntimeError,"duplicate original encoded"):
            table.verify(self.path,[0,.25],[1398,2034],hevc=True)

    def test_missing_decoder_sample_rejected(self):
        make_fixture(self.path,[0,.25,.5])
        with self.assertRaisesRegex(RuntimeError,"omitted"):
            table.verify(self.path,[0,.5],[1398,2034],hevc=True)

    def test_changed_presentation_timestamp_rejected(self):
        make_fixture(self.path,[0,.25,.5])
        with self.assertRaisesRegex(RuntimeError,"differ"):
            table.verify(self.path,[0,.25,.75],[1398,2034],hevc=True)

    def test_wrong_codec_or_dimensions_rejected(self):
        make_fixture(self.path,[0,.25],pixels=(1206,2622),codec=b"avc1")
        with self.assertRaises(RuntimeError):table.verify(self.path,[0,.25],[1398,2034],hevc=False)
        with self.assertRaises(RuntimeError):table.verify(self.path,[0,.25],[1206,2622],hevc=True)

    @unittest.skipUnless(os.environ.get("DUO_AUTHENTIC_RECEIPT"),"private original receipt not provided")
    def test_authentic_readonly_replay_rejects_historical_recording(self):
        out=Path(os.environ["DUO_AUTHENTIC_RECEIPT"])
        summary=closed.d09.read_json(out/"summary.json")
        phone=closed.d09.read_json(out/"phone.json")
        maps=closed.d09.read_json(out/"displays.txt",256<<10)
        logs=closed.d09.evidence_file(out/"run.log",8<<20).decode()
        events=[__import__("json").loads(line) for line in (out/"clips.jsonl").read_text().splitlines()]
        last_stop=max(r["epoch"] for r in events if r["phase"]=="stop")
        self.assertEqual(closed.check_summary(summary,phone["udid"],phone=phone,maps=maps,
                         logs=logs,last_stop=last_stop),"iPhone")
        spans=closed.check_pts(closed.d09.evidence_file(out/"pts.txt",4<<20).decode().splitlines(),closed.d09.CLIPS)
        self.assertEqual(table.verify(out/"01-export.mp4",spans["01-export"]["stamps"],closed.PIXELS,
                                     hevc=True)["count"],397)
        bad=table.read(out/"02-import.mp4")
        self.assertEqual((bad["count"],len(set(bad["compositionPTS"])),len(spans["02-import"]["stamps"])),
                         (2103,2101,2101))
        with self.assertRaisesRegex(RuntimeError,"duplicate original encoded"):
            closed.validate(out)
