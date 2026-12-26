"""Strict per-clip real LCD native mapping and MP4 presentation metadata.
No alternate capture, remux, frame sorting, or transform applied to originals.
"""
import math,os,re,stat,struct,subprocess as sp,time
from pathlib import Path
PORTRAIT=(1206,2622);LANDSCAPE=(2622,1206)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def finite(v):
    need(type(v) in (int,float) and math.isfinite(v),'finite original orientation metadata');return float(v)
def mapping(text):
    need(type(text) is str and 0<len(text.encode())<=65536,'bounded native display mapping')
    sections=re.split(r'(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$',text)
    native=[(n,label.strip(),body) for n,label,body in zip(sections[1::3],sections[2::3],sections[3::3]) if re.search(r'(?m)^\s*Screen Type:\s*Integrated\s*$',body)]
    need(len(native)==1,'expected one actual integrated LCD')
    n,label,body=native[0]
    ids=re.findall(r'(?m)^\s*Screen ID:\s*(\d+)\s*$',body)
    sizes=re.findall(r'(?m)^\s*Pixel Size:\s*\{(\d+),\s*(\d+)\}\s*$',body)
    need(re.fullmatch(r'LCD(?:-\d+)?',label) is not None and ids==[n] and len(sizes)==1,'exact native LCD identity/geometry')
    pixels=tuple(map(int,sizes[0]));need(pixels in (PORTRAIT,LANDSCAPE),'wrong native LCD pixels')
    return n,label,pixels
def native_map(uid):
    text=sp.check_output(['xcrun','simctl','io',uid,'enumerate'],text=True,stderr=sp.STDOUT,timeout=8)
    return text,mapping(text)
def track(path,raw):
    # Independently read original ISO-BMFF tkhd matrix using pinned table
    # parser's bounds and unique-child helpers. No original file modification.
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=512<<20,'unsafe orientation original')
        moov=raw.unique_child(f,0,a.st_size,b'moov');tracks=[]
        for kind,start,end in raw.boxes(f,*moov):
            if kind!=b'trak':continue
            mdia=raw.unique_child(f,start,end,b'mdia')
            h=raw.payload(f,raw.unique_child(f,*mdia,b'hdlr'))
            need(len(h)>=12,'invalid original track handler')
            if h[8:12]!=b'vide':continue
            tracks.append(raw.payload(f,raw.unique_child(f,start,end,b'tkhd')))
        need(len(tracks)==1,'exact one original video track header')
        header=tracks[0];need(header[0] in (0,1),'unsupported track header version')
        offset=52 if header[0]==1 else 40
        need(len(header)==offset+44,'invalid exact video track header size')
        a0,b0,u,c,d,v,x,y,w,width,height=struct.unpack_from('>9i2I',header,offset)
        need(u==v==0 and w==1<<30 and width%65536==height%65536==0,'unsupported projective/fractional original track transform')
        result=dict(matrix=[a0/65536,b0/65536,c/65536,d/65536,x/65536,y/65536],trackSize=[width//65536,height//65536])
        z=os.fstat(f.fileno());need((a.st_ino,a.st_dev,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_ino,z.st_dev,z.st_size,z.st_mtime_ns,z.st_ctime_ns),'original changed across track read')
        return result
def presentation(encoded,matrix,track_size,landscape):
    need(type(encoded) in (list,tuple) and len(encoded)==2 and all(type(v) is int for v in encoded),'exact encoded pixels')
    encoded=tuple(encoded);need(encoded in (PORTRAIT,LANDSCAPE),'unexpected encoded LCD dimensions')
    need(type(matrix) is list and len(matrix)==6,'exact native track affine matrix')
    m=list(map(finite,matrix));w,h=encoded
    need(type(track_size) is list and len(track_size)==2 and all(type(v) is int for v in track_size),'exact original track dimensions')
    # Track header width/height is untransformed presentation track extent.
    need(tuple(track_size)==encoded,'original track/sample extent mismatch')
    if m==[1,0,0,1,0,0]:presented=encoded
    elif m in ([0,1,-1,0,h,0],[0,-1,1,0,0,w]):presented=(h,w)
    else:raise ValueError('unsupported original track rotation or origin; no fallback')
    need(presented==(LANDSCAPE if landscape else PORTRAIT),'actual original presentation orientation mismatch')
    # Portrait initial/native clips must be natural upright orientation.
    if not landscape:need(encoded==PORTRAIT and m==[1,0,0,1,0,0],'portrait native original not upright')
    return list(presented)
def decoder_rows(raw,clips,gate):
    # Extract exactly one independent AVFoundation header before each clip's
    # original native decoder rows, then use the unchanged strict row parser.
    rows=raw.decode('ascii','strict').splitlines();cursor=0;out={};plain=[]
    for clip in clips:
        need(cursor<len(rows),'missing native orientation header')
        f=rows[cursor].split();need(len(f)==10 and f[:2]==['A01_TRACK',clip],'malformed/duplicate native orientation header')
        dims=[int(v) for v in f[2:4]];need([str(v) for v in dims]==f[2:4],'exact native decoded dimensions')
        out[clip]=dict(encoded=dims,matrix=[finite(float(v)) for v in f[4:]])
        cursor+=1
        while cursor<len(rows):
            line=rows[cursor];plain.append(line);cursor+=1
            if line.startswith('DECODED '):break
    need(cursor==len(rows),'extra native decoder orientation/sample rows')
    gate.CLIPS=clips
    return out,gate.decoder_rows(('\n'.join(plain)+'\n').encode())
def verify(path,decoded,track_native,map_pixels,landscape,raw):
    table=raw.read(path);meta=track(path,raw)
    encoded=table['pixels'];need(encoded==track_native['encoded'] and meta['matrix']==track_native['matrix'],'raw track/native AVFoundation orientation mismatch')
    need(tuple(map_pixels) in (PORTRAIT,LANDSCAPE) and sorted(map_pixels)==sorted(encoded),'original not bound to actual native LCD pixel inventory')
    shown=presentation(encoded,meta['matrix'],meta['trackSize'],landscape)
    return dict(raw.verify(path,decoded,encoded,hevc=True),encodedPixels=encoded,presentationPixels=shown,matrix=meta['matrix'])
