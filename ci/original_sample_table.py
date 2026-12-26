"""Strictly bind native decoded PTS to unchanged original Core Media MP4 tables.

No muxing, sorting of decoder output, repair or frame dropping. Sorting only
the encoded composition metadata converts decode-order table positions to
expected display order. Any duplicate raw timestamp is rejected first.
"""
import math
import os
from pathlib import Path
import stat
import struct

MAX_FILE=1024**3
MAX_ATOM=16<<20
MAX_SAMPLES=2_000_000


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def read_at(f,pos,length):
    f.seek(pos)
    value=f.read(length)
    require(len(value)==length,"truncated original MP4 table")
    return value


def boxes(f,start,end):
    pos=start
    while pos<end:
        require(end-pos>=8,"truncated original MP4 atom header")
        size,kind=struct.unpack(">I4s",read_at(f,pos,8))
        header=8
        if size==1:
            size=struct.unpack(">Q",read_at(f,pos+8,8))[0];header=16
        elif size==0:
            size=end-pos
        require(header<=size<=end-pos,"invalid original MP4 atom size")
        yield kind,pos+header,pos+size
        pos+=size


def unique_child(f,start,end,kind,required=True):
    values=[(a,b) for t,a,b in boxes(f,start,end) if t==kind]
    require(len(values)==1 or (not required and not values),"missing or duplicate MP4 "+kind.decode())
    return values[0] if values else None


def payload(f,box):
    a,b=box
    require(0<b-a<=MAX_ATOM,"original MP4 timing table size bound")
    return read_at(f,a,b-a)


def read_entries(data,fmt,version):
    require(len(data)>=8 and data[0]==version and data[1:4]==b"\0\0\0","invalid MP4 table version/flags")
    n=struct.unpack_from(">I",data,4)[0]
    width=struct.calcsize(fmt)
    require(0<n<=MAX_SAMPLES and len(data)==8+n*width,"invalid MP4 table entry count")
    return [struct.unpack_from(fmt,data,8+i*width) for i in range(n)]


def expanded(data,composition,media_duration):
    version=data[0]
    require(version==0 or (composition and version==1),"unsupported MP4 timing table version")
    # Core Media in observed original files writes negative composition
    # offsets as two's-complement words even in version 0. Interpret signed
    # bounded offsets (large unsigned offsets can't fit this short media).
    entries=read_entries(data,">Ii" if composition else ">II",version)
    count=sum(c for c,_ in entries)
    require(0<count<=MAX_SAMPLES and all(c>0 for c,_ in entries),"MP4 sample count bound")
    if composition:
        require(all(abs(v)<=media_duration for _,v in entries),"invalid original composition offset")
    else:
        require(all(v>0 for _,v in entries),"non-increasing original decode timestamp")
    return [v for c,v in entries for _ in range(c)]


def samples(f,table):
    mdhd,stbl,edts=table
    header=payload(f,mdhd)
    version=header[0]
    require(version in (0,1),"unsupported MP4 media header")
    fmt=">QQIQ" if version==1 else ">IIII"
    require(len(header)>=4+struct.calcsize(fmt),"truncated MP4 media header")
    _,_,scale,duration=struct.unpack_from(fmt,header,4)
    require(0<scale<=1_000_000_000 and 0<duration<2**31,"invalid media timeline")
    if edts is not None:
        edit=payload(f,unique_child(f,*edts,b"elst"))
        require(edit[0] in (0,1),"unsupported original edit list")
        entries=read_entries(edit,">Qqhh" if edit[0]==1 else ">Iihh",edit[0])
        require(len(entries)==1 and entries[0][0]>0 and entries[0][1:]==(0,1,0),
            "unsupported edit list; full unedited original evidence required")
    stsd=payload(f,unique_child(f,*stbl,b"stsd"))
    require(len(stsd)>=8+36 and stsd[:4]==b"\0\0\0\0" and struct.unpack_from(">I",stsd,4)[0]==1,
            "unexpected original sample description")
    entry_size,codec=struct.unpack_from(">I4s",stsd,8)
    require(entry_size==len(stsd)-8 and entry_size>=36,"invalid original video sample description")
    width,height=struct.unpack_from(">HH",stsd,40)
    stsz=payload(f,unique_child(f,*stbl,b"stsz"))
    require(len(stsz)>=12 and stsz[:4]==b"\0\0\0\0","invalid original stsz table")
    constant,count=struct.unpack_from(">II",stsz,4)
    require(1<count<=MAX_SAMPLES,"invalid declared original sample count")
    require(len(stsz)==12+(0 if constant else 4*count),"truncated original stsz table")
    if not constant:
        sample_sizes=struct.unpack_from(">"+str(count)+"I",stsz,12)
        require(all(v>0 for v in sample_sizes),"empty original encoded sample")
        total_bytes=sum(sample_sizes)
    else:
        total_bytes=constant*count
    require(total_bytes<=os.fstat(f.fileno()).st_size,"encoded sample byte count exceeds original")
    dt=expanded(payload(f,unique_child(f,*stbl,b"stts")),False,duration)
    comp_box=unique_child(f,*stbl,b"ctts",required=False)
    offsets=expanded(payload(f,comp_box),True,duration) if comp_box else [0]*len(dt)
    require(count==len(dt)==len(offsets) and sum(dt)==duration,"incomplete original timing/sample tables")
    pts=[];t=0
    for delta,offset in zip(dt,offsets):
        pts.append(t+offset);t+=delta
    return dict(codec=codec.decode("ascii"),pixels=[width,height],timescale=scale,count=count,
                compositionPTS=pts)


def read(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<before.st_size<=MAX_FILE,
                "unsafe original MP4")
        root=tuple(boxes(f,0,before.st_size))
        require(not any(kind==b"moof" for kind,_,_ in root),"fragmented MP4 unsupported by exact original table check")
        moov=unique_child(f,0,before.st_size,b"moov")
        require(unique_child(f,*moov,b"mvex",required=False) is None,"fragmented video track unsupported")
        tracks=[]
        for kind,a,b in boxes(f,*moov):
            if kind!=b"trak":continue
            mdia=unique_child(f,a,b,b"mdia")
            handler=payload(f,unique_child(f,*mdia,b"hdlr"))
            require(len(handler)>=12,"invalid MP4 track handler")
            if handler[8:12]!=b"vide":continue
            mdhd=unique_child(f,*mdia,b"mdhd")
            minf=unique_child(f,*mdia,b"minf")
            stbl=unique_child(f,*minf,b"stbl")
            edts=unique_child(f,a,b,b"edts",required=False)
            tracks.append((mdhd,stbl,edts))
        require(len(tracks)==1,"missing or ambiguous original video track")
        result=samples(f,tracks[0])
        after=os.fstat(fd)
        require((before.st_ino,before.st_size,before.st_mtime_ns)==
                (after.st_ino,after.st_size,after.st_mtime_ns),"original video changed")
        return result


def verify(path,decoded,pixels,*,hevc):
    table=read(Path(path))
    require(table["pixels"]==pixels,"original encoded LCD dimensions mismatch")
    allowed=("hvc1","hev1") if hevc else ("avc1","avc3","hvc1","hev1")
    require(table["codec"] in allowed,"unexpected original video codec")
    raw=table["compositionPTS"]
    require(len(raw)==table["count"] and len(set(raw))==table["count"],
            "duplicate original encoded presentation timestamps")
    require(len(decoded)==table["count"],"native decode omitted original encoded samples")
    scale=table["timescale"]
    ticks=[]
    for timestamp in decoded:
        require(type(timestamp) in (int,float) and math.isfinite(timestamp),"invalid decoded original PTS")
        value=timestamp*scale
        tick=round(value)
        require(abs(value-tick)<=1e-5,"native PTS cannot bind to original media clock")
        ticks.append(tick)
    require(all(a<b for a,b in zip(ticks,ticks[1:])),"non-increasing native decoded PTS")
    # This does not alter the original file or decoder order. It compares
    # exact display-order metadata to every actual decoded time.
    require(ticks==sorted(raw),"native decoded timestamps differ from original composition table")
    return dict(count=table["count"],timescale=scale,codec=table["codec"])
