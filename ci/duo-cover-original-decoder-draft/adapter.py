"""Dormant exact one-stem decoder source and original metadata gate, no native execution."""
import hashlib
import types
import math
import os
from pathlib import Path
import re
import stat

SOURCE_SHA="b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5"
TABLE_SHA="85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5"
POST_SHA="32bf462d990bc99b35f5cc7ba0736eb409753dc0d60308fa5dca24156c6b53a8"
STEM="02-book"
PIXELS=(1398,2034)
AVC=("avc1","avc3")
MAX_SAMPLES=2_000_000
MAX_FILE=1024**3
MAX_ROWS=128<<20
# Historical command caps, not proof of this job budget or native behavior.
HISTORICAL_COMPILE_SECONDS=300
HISTORICAL_DECODE_SECONDS=420

def need(ok,why):
    if not ok:raise ValueError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(raw,old,new):
    need(raw.count(old)==1,"exact decoder anchor drift");return raw.replace(old,new,1)
OPS=(
    (b'struct Device: Decodable { let pixels: [Int] }\n', b'let pixels = [1398, 2034]\n'),
    (b'let phone = try JSONDecoder().decode(Device.self, from: Data(contentsOf: directory.appendingPathComponent("phone.json")))\nfor stem in ["01-categories", "02-tools"] {\n',
     b'guard CommandLine.arguments.count == 1 else { fatalError("Unexpected decoder arguments") }\nfor stem in ["02-book"] {\n'),
    (b'== phone.pixels', b'== pixels'),
    (b'            if t <= previous { print("Non-increasing PTS", stem, previous, t) }',
     b'            guard t > previous else { fatalError("Non-increasing PTS: \\(stem)") }'),
    (b'        print(stem, count, t)', b'        guard count < 2_000_000 else { fatalError("Decoded sample bound") }\n        print(stem, count, t)'),
)
def render(raw):
    need(sha(raw)==SOURCE_SHA,"exact historical native decoder source")
    for a,b in OPS:raw=once(raw,a,b)
    inverse=raw
    for a,b in reversed(OPS):inverse=once(inverse,b,a)
    need(sha(inverse)==SOURCE_SHA and sha(raw)==POST_SHA,"exact reversible one-stem postimage")
    return raw

def table_from(repo):
    path=Path(repo).resolve()/"ci/original_sample_table.py"
    need(path.is_file() and path.resolve()==path,"exact original table source")
    raw=path.read_bytes();need(sha(raw)==TABLE_SHA,"exact original table source")
    m=types.ModuleType("cover_original_table");m.__file__=str(path)
    exec(compile(raw,str(path),"exec"),m.__dict__)
    need(m.MAX_FILE==MAX_FILE and m.MAX_SAMPLES==MAX_SAMPLES,"exact table bounds")
    return m

def snapshot(path):
    """Unmodified original, same local file before/after decode; no writes."""
    path=Path(path);need(path.name==STEM+".mp4","wrong original stem")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(fd)
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=MAX_FILE,"unsafe original file")
        digest=hashlib.sha256();total=0
        while True:
            block=f.read(1<<20)
            if not block:break
            total+=len(block);need(total<=a.st_size,"original size changed");digest.update(block)
        b=os.fstat(fd);pathstat=path.lstat()
        def identity(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
        need(total==a.st_size and identity(a)==identity(b)==identity(pathstat),"original changed")
        return dict(identity=identity(a),sha256=digest.hexdigest(),bytes=total)

NUM=rb"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?"
ROW=re.compile(rb"02-book (0|[1-9][0-9]*) ("+NUM+rb")")
SUMMARY=re.compile(rb"DECODED 02-book ([1-9][0-9]*) maxGap ("+NUM+rb")")
def parse_rows(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_ROWS and raw.endswith(b"\n"),"bounded decoder rows")
    # Exact ASCII framing; no blank, noncanonical fields, unknown or repeated summary.
    need(3<=raw.count(b"\n")<=MAX_SAMPLES+1,"decoder row inventory")
    lines=raw[:-1].split(b"\n")
    pts=[];last=None;gap=0.0
    for i,line in enumerate(lines[:-1]):
        need(len(line)<=96,"decoder row too long")
        match=ROW.fullmatch(line)
        need(match is not None and match[1]==str(i).encode(),"exact decoder row identity")
        t=float(match[2])
        need(math.isfinite(t) and (last is None or t>last),"non-increasing or non-finite decoded PTS")
        if last is not None:gap=max(gap,t-last)
        pts.append(t);last=t
    need(len(lines[-1])<=96,"decoder summary too long")
    end=SUMMARY.fullmatch(lines[-1])
    need(end is not None and end[1]==str(len(pts)).encode(),"exact completed native row count")
    observed=float(end[2])
    need(math.isfinite(observed) and observed==gap,"native gap summary drift")
    return pts,gap

def verify(repo,path,rows,before,expected_sha):
    """Exact local file/decoded table consistency, not native origin/receipt/optics."""
    need(type(expected_sha) is str and re.fullmatch(r"[a-f0-9]{64}",expected_sha),"missing exact original SHA")
    need(snapshot(path)==before and before["sha256"]==expected_sha,"original before-decode identity mismatch")
    table=table_from(repo)
    pts,gap=parse_rows(rows)
    encoded=table.read(Path(path))
    need(encoded["codec"] in AVC and encoded["pixels"]==list(PIXELS),"wrong H264 outer original")
    # Historical hevc=False accepts HEVC too, so explicit H264 above and below.
    result=table.verify(path,pts,list(PIXELS),hevc=False)
    need(result["codec"]==encoded["codec"] and result["codec"] in AVC
         and result["count"]==encoded["count"]==len(pts)
         and result["timescale"]==encoded["timescale"],"original table identity drift")
    need(snapshot(path)==before,"original changed during replay")
    return dict(scope="original-sample-consistency-only",sha256=expected_sha,
                codec=result["codec"],pixels=list(PIXELS),count=result["count"],
                timescale=result["timescale"],first=pts[0],last=pts[-1],maxGap=gap,
                nativeProvenance=False,visual="not-evaluated")
