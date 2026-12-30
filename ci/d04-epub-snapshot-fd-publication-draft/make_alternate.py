"""Append one exact same-size EPUB control to prior pinned fixture output; fixture-only."""
import hashlib, io, json, sys, zipfile
from pathlib import Path
def need(ok,label):
    if not ok: raise ValueError(label)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def main():
    need(len(sys.argv)==2,"args")
    root=Path(sys.argv[1]).resolve(strict=True)
    a=root/"original.epub"; alias=root/"alias.epub"; ex=root/"expected.json"
    old=a.read_bytes(); duplicate=alias.read_bytes(); expected_raw=ex.read_bytes()
    expected=json.loads(expected_raw)
    need(len(old)==5481 and sha(old)=="c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a","original")
    need(len(duplicate)==5549 and sha(duplicate)=="53cf93ad5e2613321966836607307933479fcfa5d72e7186f8535a4cfdf4ffff","duplicate")
    need(len(expected)==16 and "晨光" in expected[7],"ordinal")
    alt=list(expected)
    need(alt[7].count("晨光")==1,"source needle")
    alt[7]=alt[7].replace("晨光","夕光",1)
    needle=("<p>"+expected[7]+"</p>").encode()
    replacement=("<p>"+alt[7]+"</p>").encode()
    def build():
        target=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(old)) as source,zipfile.ZipFile(target,"w",compression=zipfile.ZIP_STORED,allowZip64=False) as output:
            need(source.testzip() is None,"original crc")
            for info in source.infolist():
                payload=source.read(info)
                if info.filename=="OPS/a.xhtml":
                    need(payload.count(needle)==1 and len(needle)==len(replacement),"same size source")
                    payload=payload.replace(needle,replacement,1)
                output.writestr(info,payload)
        return target.getvalue()
    alternate=build()
    need(alternate==build() and alternate!=old and len(alternate)==5481 and sha(alternate)=="7b5ec7deec99790b1c5908944c947f554a480ea2af7353834f8856f50b9f0067","exact alternate")
    with zipfile.ZipFile(io.BytesIO(old)) as source,zipfile.ZipFile(io.BytesIO(alternate)) as other:
        need(other.testzip() is None and source.namelist()==other.namelist(),"alternate crc")
        need([n for n in source.namelist() if source.read(n)!=other.read(n)]==["OPS/a.xhtml"],"one part changed")
    with (root/"alternate.epub").open("xb") as output: output.write(alternate)
    with (root/"expected-alternate.json").open("x",encoding="utf-8") as output: json.dump(alt,output,ensure_ascii=False)
    need(a.read_bytes()==old and alias.read_bytes()==duplicate and ex.read_bytes()==expected_raw,"originals untouched")
    print("D04 EPUB FD INPUTS VERIFIED")
if __name__=="__main__":main()
