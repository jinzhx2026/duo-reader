"""Dormant controlled original native H264 experiment on the exact passed
Duo picker readiness UI. Only mutate disposable recorder/decoder/validator.
"""
import hashlib
from pathlib import Path
import sys

CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"duo-files-picker-draft"))
import picker_prepare as picker

EXPERIMENT="duo-picker-h264-v1"
CASE="DuoReaderUITests/FilesRootTests/testExportPickAndRead"
UI_SHA="b3f2812768cfa3505967bb05243ff6577dfd31ccaa326255f36f8f8166940edb"
REVIEWED={
    "ci/record_shelf76.py":"e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02",
    "ci/phone_decode.swift":"8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5",
    "ci/duo-files-d09/duo_files.py":"ba9685885ca35c44145c333340dc1b848b2f76770d4f91394e70abd5db0ab114",
}
POST={
    "ci/record_shelf76.py":"8fabceac00a456dd7ad259d786c1e001e10f842a6123c02168c24217be5ea4d0",
    "ci/phone_decode.swift":"81c7ead8faed6acddbc8ebebff1a4a7a98735d8c1dec6cfea3942bb8b39fc8cf",
    "ci/duo-files-d09/duo_files.py":"0fb031c48a20ca5e85c6a3a47433189d7f712781919442539f6120b7486c1518",
}
RECORDER="ci/record_shelf76.py"
DECODER="ci/phone_decode.swift"
VALIDATOR="ci/duo-files-d09/duo_files.py"

# All changes are deliberate exact source anchors. NV12 full sample decode,
# strict PTS/count/dimensions, hashes, native case, and all other gates
# retain their previous byte-identical code.
CHANGES={
    RECORDER:(
        ('codec="hevc", runner=float(start.read_text())','codec="h264", runner=float(start.read_text())'),
        ('"--codec=hevc"','"--codec=h264"'),
    ),
    DECODER:(
        ("import CoreVideo\n","import CoreVideo\nimport CoreMedia\n"),
        ("struct Device: Decodable { let pixels: [Int] }",
         "struct Device: Decodable { let pixels: [Int]; let captureCodec: String; let captureExperiment: String }"),
        ('for stem in ["01-export", "02-import"] {',
         '''guard phone.captureCodec == "h264", phone.captureExperiment == "duo-picker-h264-v1" else {
    fatalError("Unexpected native H264 capture identity")
}
for stem in ["01-export", "02-import"] {'''),
        ('    let reader = try AVAssetReader(asset: asset)',
         '''    let formats = tracks[0].formatDescriptions
    guard formats.count == 1 else { fatalError("Missing or ambiguous original AVC format: \\(stem)") }
    let format = formats[0] as! CMFormatDescription
    guard CMFormatDescriptionGetMediaSubType(format) == kCMVideoCodecType_H264 else {
        fatalError("Expected original native H264 track: \\(stem)")
    }
    let reader = try AVAssetReader(asset: asset)'''),
    ),
    VALIDATOR:(
        ("verifiedAt=data[\"verifiedAt\"],testStarted=since,closed=observed)",
         'verifiedAt=data["verifiedAt"],testStarted=since,closed=observed,\n'
         '                                captureCodec="h264",captureExperiment="duo-picker-h264-v1")'),
        ('kind=KIND,state="Booted",pixels=PIXELS)',
         'kind=KIND,state="Booted",pixels=PIXELS,\n'
         '                    captureCodec="h264",captureExperiment="duo-picker-h264-v1")'),
        ('request.get("codec")=="hevc"','request.get("codec")=="h264"'),
        ('        raw_table.verify(out/(name+".mp4"),spans[name]["stamps"],PIXELS,hevc=True)',
         '''        original=raw_table.verify(out/(name+".mp4"),spans[name]["stamps"],PIXELS,hevc=False)
        d09.require(original["codec"] in ("avc1","avc3"),"expected H264 original, not HEVC")
        print("D09_H264_ORIGINAL_LEDGER",name,json.dumps(original,sort_keys=True),flush=True)'''),
    ),
}

def replace_once(body,old,new):
    if body.count(old)!=1:
        raise RuntimeError("H264 exact source anchor drift")
    return body.replace(old,new)


def apply(root=Path(".")):
    test=root/"DuoReaderUITests/FilesRootTests.swift"
    if hashlib.sha256(test.read_bytes()).hexdigest()!=UI_SHA:
        raise RuntimeError("exact successful native picker prepared UI required")
    outputs={}
    for path,sha in REVIEWED.items():
        source=root/path
        raw=source.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:
            raise RuntimeError("exact prepared H264 experiment source required: "+path)
        text=raw.decode()
        for old,new in CHANGES[path]:
            text=replace_once(text,old,new)
        if hashlib.sha256(text.encode()).hexdigest()!=POST[path]:
            raise RuntimeError("H264 experiment exact output drift: "+path)
        outputs[path]=text
    # All input digests/anchors validated before writing any output.
    for path,text in outputs.items():
        (root/path).write_text(text)


def main():
    if sys.argv[1:]==["prepare"]:
        picker.closed.prepare()
        picker.apply()
        apply()
    elif sys.argv[1:]==["apply"]:
        apply()
    else:
        raise RuntimeError("use prepare or apply in disposable native source checkout")


if __name__=="__main__":
    main()
