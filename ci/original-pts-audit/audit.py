"""Read-only native simctl MP4 timestamp diagnostic. Never writes or repairs a movie."""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import subprocess


def require(ok, why):
    if not ok:
        raise ValueError(why)


def identity(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        first = os.fstat(fd)
        require(stat.S_ISREG(first.st_mode) and first.st_nlink == 1 and 0 < first.st_size <= 1024**3,
                "need bounded regular original")
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1<<20), b""):
            digest.update(block)
        last = os.fstat(fd)
        require((first.st_ino, first.st_size, first.st_mtime_ns) ==
                (last.st_ino, last.st_size, last.st_mtime_ns), "original changed")
        return (first.st_ino, first.st_size, first.st_mtime_ns, digest.hexdigest())


def integer(row, name, optional=False):
    value = row.get(name)
    if optional and value is None:
        return None
    require(type(value) is int or (isinstance(value,str) and value.lstrip("-").isdigit()),
            "missing/noninteger original " + name)
    return int(value)


def nonincreasing(values):
    return [{"index":i,"prior":a,"actual":b,"delta":b-a}
            for i,(a,b) in enumerate(zip(values,values[1:]),1) if a is not None and b is not None and b<=a]


def audit_rows(stream, packets, frames):
    # Packet order is decode order, not presentation order. B-frame packet
    # PTS reversals are reported but never interpreted as frame timeline failure.
    scale = Fraction(stream["time_base"])
    require(scale > 0, "invalid time base")
    declared = integer(stream,"nb_frames")
    require(declared > 1 and len(packets)==len(frames)==declared, "packet/frame count mismatch")
    packet_pts = [integer(p,"pts") for p in packets]
    dts = [integer(p,"dts") for p in packets]
    original = [integer(f,"pts") for f in frames]
    best = [integer(f,"best_effort_timestamp",optional=True) for f in frames]
    frame_dts = [integer(f,"pkt_dts",optional=True) for f in frames]
    offsets = [a-b for a,b in zip(packet_pts,dts)]
    original_bad = nonincreasing(original)
    best_bad = nonincreasing(best)
    packet_bad = nonincreasing(packet_pts)
    dts_bad = nonincreasing(dts)
    # The raw timestamps should survive decoding. No "best effort", sorting,
    # deduplication, setpts, dropping or estimate may replace missing original PTS.
    require(Counter(packet_pts)==Counter(original), "decoded/catalogue PTS multiset mismatch")
    mismatches = [i for i,(a,b) in enumerate(zip(original,best)) if b is not None and a!=b]
    gap = max(b-a for a,b in zip(original,original[1:]))
    # Digest binding to original is added by audit(), not a synthetic row test.
    return dict(codec=stream.get("codec_name"),size=[integer(stream,"width"),integer(stream,"height")],
        bFrameDelay=integer(stream,"has_b_frames"),timeBase=str(scale),declaredSamples=declared,
        packetCount=len(packets),decodedSamples=len(frames),
        frameTypes=dict(Counter(f.get("pict_type","?") for f in frames)),
        packetPTSNonIncreasingCount=len(packet_bad),
        packetPTSRepeatedCount=len(packet_pts)-len(set(packet_pts)),
        packetDTSNonIncreasing=dts_bad,
        packetCompositionOffsetMin=min(offsets),packetCompositionOffsetMax=max(offsets),
        packetTail=[{"pts":p,"dts":d} for p,d in zip(packet_pts[-5:],dts[-5:])],
        frameOriginalPTSNonIncreasing=original_bad,
        frameOriginalPTSSpanSeconds=float((original[-1]-original[0])*scale),
        frameOriginalPTSMaxGapSeconds=float(gap*scale),
        frameBestEffortNonIncreasing=best_bad,frameBestEffortDiffersCount=len(mismatches),
        firstBestEffortDiffers=mismatches[0] if mismatches else None,
        frameBestEffortMissing=sum(t is None for t in best),
        frameReportedDTSNonIncreasing=nonincreasing(frame_dts),
        frameReportedDTSMissing=sum(t is None for t in frame_dts),
        packetDTSStrict=not dts_bad,
        originalPresentationTimelineStrict=not original_bad and not dts_bad,
        bestEffortIsOriginal=not mismatches and all(x is not None for x in best))


def scan_atoms(path):
    """Inspect only MP4 timing-table metadata; diagnostic, never rebuild tables."""
    with path.open("rb") as stream:
        size=os.fstat(stream.fileno()).st_size
        tracks=[]
        def scan(start,end,entry=None,depth=0):
            require(depth<=8,"atom hierarchy bound")
            pos=start
            while pos+8<=end:
                stream.seek(pos); header=stream.read(8)
                require(len(header)==8,"truncated atom")
                length,typ=struct.unpack(">I4s",header); head=8
                if length==1:
                    length=struct.unpack(">Q",stream.read(8))[0];head=16
                elif length==0:length=end-pos
                require(head<=length<=end-pos,"invalid atom size")
                if typ==b"trak":
                    track={};tracks.append(track);scan(pos+head,pos+length,track,depth+1)
                elif typ in (b"moov",b"mdia",b"minf",b"stbl",b"edts"):
                    scan(pos+head,pos+length,entry,depth+1)
                elif entry is not None and typ in (b"stts",b"ctts",b"mdhd",b"elst"):
                    require(length-head<=16<<20,"timing table size bound")
                    stream.seek(pos+head);data=stream.read(length-head)
                    kind=typ.decode();require(kind not in entry,"duplicate timing atom")
                    require(len(data)>=8,"truncated timing atom")
                    version=data[0]
                    if typ in (b"stts",b"ctts"):
                        require(version in (0,1),"unknown timestamp table version")
                        n=struct.unpack_from(">I",data,4)[0]
                        require(0<n<=1_000_000 and len(data)==8+8*n,"bad timing table count")
                        fmt=">Ii" if typ==b"ctts" and version==1 else ">II"
                        pairs=[struct.unpack_from(fmt,data,8+8*i) for i in range(n)]
                        count=sum(c for c,_ in pairs);require(0<count<=2_000_000,"sample bound")
                        vals=[v for c,v in pairs for _ in range(c)]
                        entry[kind]=dict(version=version,sampleCount=count,minimum=min(vals),
                            maximum=max(vals),tail=vals[-5:],largeUnsignedWords=sum(x>=2**31 for x in vals))
                    elif typ==b"mdhd":
                        require(version in (0,1),"unknown media header")
                        fmt=">QQIQ" if version==1 else ">IIII"
                        _,_,scale,duration=struct.unpack_from(fmt,data,4)
                        require(scale>0,"invalid media timescale")
                        entry[kind]=dict(timeScale=scale,duration=duration)
                    else:
                        require(version in (0,1),"unknown edit list")
                        n=struct.unpack_from(">I",data,4)[0]
                        fmt=">Qqhh" if version==1 else ">Iihh"
                        length_item=struct.calcsize(fmt)
                        require(0<n<=1024 and len(data)==8+n*length_item,"bad edit list count")
                        entry[kind]=dict(version=version,entries=[struct.unpack_from(fmt,data,8+i*length_item) for i in range(n)])
                pos+=length
        scan(0,size)
        return tracks


def probe(path, timeout, mode, entries):
    command=["ffprobe","-v","error","-select_streams","v:0","-show_"+mode,
             "-show_entries",entries,"-of","json",str(path.resolve())]
    result=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    require(result.returncode==0 and not result.stderr and len(result.stdout)<=128<<20,
            "ffprobe read/strict decode diagnostic failure")
    return json.loads(result.stdout)


def audit(path,timeout=420):
    path=Path(path)
    before=identity(path)
    stream=probe(path,timeout,"streams","stream=codec_name,width,height,has_b_frames,time_base,nb_frames,duration_ts")["streams"]
    require(len(stream)==1,"wrong video track count")
    packets=probe(path,timeout,"packets","packet=pts,dts")["packets"]
    frames=probe(path,timeout,"frames","frame=pts,pkt_dts,best_effort_timestamp,pict_type")["frames"]
    result=audit_rows(stream[0],packets,frames)
    result["containerTiming"]=scan_atoms(path)
    require(before==identity(path),"original changed during audit")
    result["originalIdentity"]={"bytes":before[1],"sha256":before[3]}
    result["note"]="diagnostic only; no native XCTest or full receipt acceptance"
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original")
    parser.add_argument("--timeout",type=int,default=420)
    args=parser.parse_args(argv)
    result=audit(Path(args.original),args.timeout)
    print(json.dumps(result,sort_keys=True,indent=2))
    # A read-only diagnostic may reject the capture. No claim of receipt pass.
    return 0 if result["originalPresentationTimelineStrict"] and result["bestEffortIsOriginal"] else 1


if __name__=="__main__":
    raise SystemExit(main())
