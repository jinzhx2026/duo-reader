"""Build only tiny synthetic CFB metadata shapes; NOT complete or renderable DOC files."""
import argparse,hashlib,struct
from pathlib import Path
PINS={"LegacyDOCShape.swift":"7b53cdca6f2a34a94cb181ff3c9c1ee5c18431cb",
      "LegacyDOCShapeChecks.swift":"3d0f0596605d33f268d4be125805dd3fb8bda5e2"}
SAMPLES=["18f4e86a4cca855cb7007464b4cc5271f0ca80d1","c9622c5298fac360006c28f501b73e6803176055"]
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def make(table):
    b=bytearray(19*512);F=0xffffffff;E=0xfffffffe
    def h(p,n):struct.pack_into("<H",b,p,n)
    def w(p,n):struct.pack_into("<I",b,p,n)
    b[:8]=bytes.fromhex("d0cf11e0a1b11ae1")
    for p,n in [(24,0x3e),(26,3),(28,0xfffe),(30,9),(32,6)]:h(p,n)
    for p,n in [(44,1),(48,1),(56,4096),(60,E),(68,E),(76,0)]:w(p,n)
    for i in range(1,109):w(76+i*4,F)
    for i in range(128):w(512+i*4,F)
    w(512,0xfffffffd);w(516,E)
    for i in range(2,18):w(512+i*4,E if i in (9,17) else i+1)
    def entry(p,name,typ,color,left,right,child,start,size):
        raw=name.encode("utf-16le")+b"\0\0"
        b[p:p+len(raw)]=raw
        h(p+64,len(raw));b[p+66]=typ;b[p+67]=color
        for a,n in [(68,left),(72,right),(76,child),(116,start),(120,size)]:w(p+a,n)
    entry(1024,"Root Entry",5,1,F,F,1,E,0)
    entry(1152,"WordDocument",2,1,2,F,F,2,4096)
    entry(1280,str(table)+"Table",2,0,F,F,F,10,4096)
    for p in (1476,1480,1484):w(p,F)
    for p,n in [(0,0xa5ec),(2,0xc1),(6,0x409),(10,0x1000|(0x200 if table else 0)),(12,0xbf)]:h(1536+p,n)
    return bytes(b)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("out",type=Path);args=ap.parse_args()
    out=args.out;assert not out.exists() and not out.is_symlink()
    here=Path(__file__).resolve().parent;files={}
    for name,pin in PINS.items():
        q=here/name;assert q.is_file() and not q.is_symlink()
        raw=q.read_bytes();assert blob(raw)==pin;files[name]=raw
    for i in range(2):
        raw=make(i);assert len(raw)==9728 and blob(raw)==SAMPLES[i]
        files["table"+str(i)+".cfb"]=raw
    out.mkdir(mode=0o700);sums=[]
    for name,raw in sorted(files.items()):
        with (out/name).open("xb") as f:f.write(raw)
        sums.append(hashlib.sha256(raw).hexdigest()+"  "+name+"\n")
    (out/"sha256sums").write_text("".join(sums),encoding="ascii")
    print("LEGACY DOC FIB BASE SHAPE INPUTS VERIFIED")
if __name__=="__main__":main()
