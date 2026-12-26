"""Dormant additional HEVC original-frame gate for single-phone two-clip D09.

After the pinned native runner returns success, BEFORE its unchanged seal:
    python3 -I -B ci/d09_original_gate.py --case <exact XCTest identifier>
Use --proof for a separate evidence directory. A private, already authenticated
extracted D09 manifest additionally needs --manifest-run and --manifest-commit.
Never substitutes this for the original native runner/receipt authentication,
does not edit any file or permit historical receipt relabeling.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import uuid

CI=Path(__file__).resolve().parent
sys.path[:0]=[str(CI/"d09"),str(CI)]
import d09
import original_sample_table as raw_table
import record_phone_layout as phone_layout

CLIPS=("01-export","02-import")
PIXELS=[1206,2622]
TOOLCHAIN=["Xcode 27.3","Build version 27C47","27.3"]
CASES={
    "DuoReaderUITests/FilesRootTests/testExportPickAndRead",
    "DuoReaderUITests/FilesRootTests/testExportPickSearchAndRead",
    "DuoReaderUITests/FilesRootTests/testExportCancelTwice",
    "DuoReaderUITests/PDFRootTests/testExportMixedAndReopen",
    "DuoReaderUITests/PDFDualRootTests/testTwoBooksRemainIndependent",
    "DuoReaderUITests/DOCXRootTests/testExportDOCXAndReopen",
    "DuoReaderUITests/EPUBRootTests/testExportEPUBSpineAndReopen",
    "DuoReaderUITests/NativeShareTests/testFilesShareTXTAndRead",
    "DuoReaderUITests/NativeShareTests/testFilesOpenTXTAndRead",
    "DuoReaderUITests/NativeShareTests/testFilesShareEPUBAndRead",
    "DuoReaderUITests/NativeShareTests/testFilesSharePDFAndRead",
    "DuoReaderUITests/NativeShareTests/testFilesShareDOCXAndRead",
    "DuoReaderUITests/NativeShareTests/testFilesOpenEPUBAndRead",
    "DuoReaderUITests/NativeShareTests/testFilesOpenPDFAndRead",
    "DuoReaderUITests/NativeShareTests/testFilesOpenDOCXAndRead",
}
MEMBERS={n+".mp4" for n in CLIPS}|{"run.log","toolchain.txt","phone.json",
    "displays.txt","clips.jsonl","checks.json","summary.json","pts.txt"}
require=d09.require


def num(value):
    require(type(value) in (int,float) and math.isfinite(value),"invalid finite original timing")
    return float(value)


def decoder_rows(raw):
    # Native phone_decode.swift emits one exact row per sample, then
    # DECODED <clip> <count> maxGap <computed maximum>. A warning, duplicate,
    # skipped index, extra row or mismatched count is always rejected.
    rows=raw.decode("ascii").splitlines()
    cursor=0
    result={}
    for name in CLIPS:
        timestamps=[]
        while cursor<len(rows):
            fields=rows[cursor].split()
            if fields and fields[0]=="DECODED":
                break
            require(len(fields)==3 and fields[0]==name and fields[1]==str(len(timestamps)),
                    "original decoder row sequence mismatch")
            t=num(float(fields[2]))
            require(not timestamps or t>timestamps[-1],"non-increasing decoded original PTS")
            timestamps.append(t);cursor+=1
        require(cursor<len(rows) and len(timestamps)>1,"missing completed original decoder sequence")
        fields=rows[cursor].split()
        require(len(fields)==5 and fields[:4]==["DECODED",name,str(len(timestamps)),"maxGap"],
                "original decoder count mismatch")
        gap=max(b-a for a,b in zip(timestamps,timestamps[1:]))
        require(math.isclose(num(float(fields[4])),gap,rel_tol=1e-7,abs_tol=1e-6),
                "original decoder maximum gap mismatch")
        result[name]=timestamps
        cursor+=1
    require(cursor==len(rows),"unexpected additional original decoder rows")
    return result


def read_phone(out,case):
    require(case in CASES,"unexpected single-phone D09 case")
    require(d09.evidence_file(out/"toolchain.txt",1024).decode().splitlines()==TOOLCHAIN,
            "wrong native D09 toolchain")
    phone=d09.read_json(out/"phone.json",4096)
    expected=dict(case=case,model="iPhone18,3",kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",
       runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",ios="27.3",state="Booted",pixels=PIXELS)
    require(all(phone.get(k)==v for k,v in expected.items()),"wrong single-phone original identity")
    udid=phone.get("udid")
    require(isinstance(udid,str) and re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",udid),
            "invalid native phone UUID")
    require(str(uuid.UUID(udid)).upper()==udid.upper(),"invalid phone identity")
    screen=phone.get("display")
    require(isinstance(screen,str) and re.fullmatch(r"[0-9]+",screen),"invalid native LCD ID")
    raw=d09.evidence_file(out/"displays.txt",256<<10).decode()
    require(phone_layout.panel(raw)==(screen,PIXELS),"original single-phone display mismatch")
    # Existing native runner is mandatory and handles app-specific storage
    # and route UI checks; this guards against using a failed native result.
    summary=d09.read_json(out/"summary.json")
    require(summary.get("result")=="Passed" and all(type(summary.get(k,0)) is int
           and summary.get(k,0)==v for k,v in dict(totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0).items())
           and "failedTests" in summary,"native D09 test did not pass")
    configs=summary.get("devicesAndConfigurations")
    require(type(configs) is list and len(configs)==1,"ambiguous native D09 test device")
    device=configs[0].get("device",{})
    require(device.get("deviceId","").upper()==udid.upper() and device.get("osVersion")=="27.3"
           and device.get("platform")=="iOS Simulator","native D09 summary device mismatch")
    return screen


def original_events(out,screen):
    rows=[json.loads(line,object_pairs_hook=d09.unique_pairs) for line in
          d09.evidence_file(out/"clips.jsonl",128<<10).decode().splitlines()]
    require(all(row.get("clip") in CLIPS for row in rows),"unexpected original clip event")
    last_stop=0.
    digests={}
    for name in CLIPS:
        events=[row for row in rows if row["clip"]==name]
        require([row.get("phase") for row in events]==["request","ready","released","result","stop","original"],
                "incomplete original recording handshake")
        request,ready,release,result,stop,original=events
        require(request.get("codec")=="hevc" and request.get("display")==screen,
                "wrong original HEVC recorder identity")
        stamps=[num(row["epoch"]) for row in events]
        start,end=num(request["runner"]),num(result["runner"])
        require(last_stop<=start<=stamps[0]<=stamps[1]<=stamps[2]<=end<=stamps[3]<=stamps[4]<=stamps[5],
                "original recorder time binding")
        movie=out/(name+".mp4")
        digest=d09.movie_digest(movie)
        require(stop.get("alive") is True and type(stop.get("exit")) is int and stop["exit"]==0
                and type(stop.get("size")) is int and 0<stop["size"]==movie.lstat().st_size
                and original.get("sha256")==digest,"original recorder stop/size/hash mismatch")
        digests[name]=(stop["size"],digest)
        last_stop=stamps[4]
    return digests


def manifest_check(out,run,commit):
    path=out/"manifest.json"
    if not path.exists() and not path.is_symlink():
        require(run is None and commit is None,"manifest not present")
        # At live pre-seal stage the existing packer creates the manifest
        # later. Never invent one, and retain independent authentication.
        return "pre-seal"
    require(isinstance(run,str) and re.fullmatch(r"[0-9]{1,20}",run) and isinstance(commit,str)
            and re.fullmatch(r"[0-9a-f]{40}",commit),"provide exact authenticated receipt identity")
    manifest=d09.read_json(path,64<<10)
    require(set(manifest)=={"version","result","run","commit","files","missing"} and
        (manifest["version"],manifest["result"],manifest["run"],manifest["commit"],manifest["missing"])==
        ("D09-1","pass",run,commit,[]),"historical receipt not a verified passed D09 identity")
    require(isinstance(manifest["files"],dict) and set(manifest["files"])==MEMBERS,
            "unexpected D09 manifest members")
    for name in sorted(MEMBERS):
        file=out/name
        digest=d09.movie_digest(file)
        expected={"bytes":file.lstat().st_size,"sha256":digest}
        item=manifest["files"][name]
        require(isinstance(item,dict) and type(item.get("bytes")) is int and item==expected,
                "existing D09 manifest byte/hash mismatch")
    # Manifest content binding is not itself age/authentication; caller
    # must have independently authenticated the original ciphertext first.
    return "manifest-bound-replay"


def verify(out=Path("citation-proof"), *, case, manifest_run=None, manifest_commit=None):
    out=Path(out)
    require(out.is_dir() and not out.is_symlink(),"need an authorized evidence directory")
    require({p.name for p in out.iterdir() if p.suffix.lower()==".mp4"}=={n+".mp4" for n in CLIPS},
            "expected exactly both named original movies")
    # Native runner still owns its format-specific checks; these files must
    # exist as the unchanged exact D09 sealer allowlist requires.
    for name in ("run.log","checks.json"):
        d09.movie_digest(out/name)
    screen=read_phone(out,case)
    # Both pre-seal request hashes and optional existing manifest are
    # independent of native decoder PTS; require their existing bindings.
    digests=original_events(out,screen)
    mode=manifest_check(out,manifest_run,manifest_commit)
    pts=decoder_rows(d09.evidence_file(out/"pts.txt",4<<20))
    info={}
    for name in CLIPS:
        movie=out/(name+".mp4")
        info[name]=raw_table.verify(movie,pts[name],PIXELS,hevc=True)
        require((movie.lstat().st_size,d09.movie_digest(movie))==digests[name],
                "original changed during sample ledger verification")
    return {"mode":mode,"originals":info}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proof",type=Path,default=Path("citation-proof"))
    parser.add_argument("--case",required=True,choices=sorted(CASES))
    parser.add_argument("--manifest-run")
    parser.add_argument("--manifest-commit")
    args=parser.parse_args(argv)
    try:
        result=verify(args.proof,case=args.case,manifest_run=args.manifest_run,manifest_commit=args.manifest_commit)
    except (RuntimeError,ValueError,TypeError,KeyError,OSError,AttributeError,IndexError,struct.error) as error:
        # Intended for existing private run.log. Do not print media or input
        # content (json/OS exceptions may contain paths); preserve gate status.
        print("D09 ORIGINAL SAMPLE GATE REJECTED:",type(error).__name__,
              str(error) if type(error) is RuntimeError else "invalid evidence")
        return 1
    print("D09 ORIGINAL SAMPLE GATE OK",json.dumps(result,sort_keys=True),flush=True)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
