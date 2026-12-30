"""Public synthetic DOCX source only; deterministic bounded fixture generation."""
import base64, hashlib, io, json, sys, zipfile
from pathlib import Path

def need(ok,label):
    if not ok: raise ValueError(label)
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def main():
    need(len(sys.argv)==4,"args")
    source,matrix,out=map(Path,sys.argv[1:])
    b64=source.read_bytes(); generator=matrix.read_bytes()
    need(blob(b64)=="4b557d92ac51e9cbb0da77b9a5b22d72c97171e2" and blob(generator)=="f7a7b567083f14cb1f950bb1134dafe746fb2913","source pins")
    raw=base64.b64decode(b"".join(b64.split()),validate=True)
    need(len(raw)==34090 and sha(raw)=="8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2","compressed original")
    ns={"__name__":"pinned_docx_matrix"}
    exec(compile(generator,"<exact-matrix>","exec"),ns)
    previous=ns["build"](raw)
    manifest={name:dict(expected=value[0],reason=value[1],bytes=len(value[2]),sha256=sha(value[2])) for name,value in sorted(previous.items())}
    manifest_raw=(json.dumps(manifest,indent=2,sort_keys=True)+"\n").encode()
    need(sha(manifest_raw)=="a5810b82cc5046e7e935db59d751ea63719617b8411a746c39f783a09f9a9790","prior matrix exact")
    stored=previous["Harbor-stored.docx"][2]
    with zipfile.ZipFile(io.BytesIO(raw)) as a,zipfile.ZipFile(io.BytesIO(stored)) as b:
        need(a.testzip() is None and b.testzip() is None and set(a.namelist())==set(b.namelist()),"package")
        need(all(a.read(n)==b.read(n) for n in a.namelist()),"complete same parts")
        entries={n:b.read(n) for n in b.namelist()}
        need(len(entries)==13 and all(i.compress_type==zipfile.ZIP_STORED for i in b.infolist()),"stored")
        need(all(i.compress_type==zipfile.ZIP_DEFLATED for i in a.infolist()),"compressed")
    old="原文末句：潮线 D09。".encode()
    replacement="原文末句：潮线 E09。".encode()
    xml=entries["word/document.xml"]
    need(len(old)==len(replacement) and xml.count(old)==1,"ordinal source")
    alternate=ns["stored"](dict(entries,**{"word/document.xml":xml.replace(old,replacement,1)}))
    embedded=ns["stored"](dict(entries,**{"WORD/EMBEDDINGS/note.xml":b"<synthetic/>"}))
    with zipfile.ZipFile(io.BytesIO(stored)) as a,zipfile.ZipFile(io.BytesIO(alternate)) as b,zipfile.ZipFile(io.BytesIO(embedded)) as c:
        need(b.testzip() is None and c.testzip() is None,"new package valid")
        need(a.namelist()==b.namelist() and len(alternate)==len(stored),"same length alternate")
        need([n for n in a.namelist() if a.read(n)!=b.read(n)]==["word/document.xml"],"only one part")
        need(set(c.namelist())-set(a.namelist())=={"WORD/EMBEDDINGS/note.xml"} and all(a.read(n)==c.read(n) for n in a.namelist()),"only inert attachment")
    fixtures={
        "compressed.docx":(raw,34090,"8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"),
        "stored.docx":(stored,818493,"0637e5fd3befe93d25cb52cb3f671e1bc37a69935e2ac69432fb04a4948a0707"),
        "alternate.docx":(alternate,818493,"6ec2d601f648d284b1e8d43d6c276339230d0d526cdb7d16e2284e9b65e199f9"),
        "embedding.docx":(embedded,818629,"cc307e986e3e12079f42f1fc88982d2136c0fe4220d1b9e0f559d52339e40912"),
        "crc.docx":(previous["Reject-CRC.docx"][2],818493,"c744146c23e03c1749f18a66208b831e7c21adcd7924c14afa2aca0728894e82"),
        "missing.docx":(previous["Reject-missing-footnote.docx"][2],818176,"a7ba9356a55e2b1e8ed1fc2d8ab40ce9ba3f27d88cfe0d023d5aab5078d4410f"),
    }
    need(not out.exists(),"fresh directory")
    out.mkdir(mode=0o700)
    for name,(data,size,digest) in fixtures.items():
        need(len(data)==size and sha(data)==digest and size<=1<<20,"exact fixture")
        with (out/name).open("xb") as file:file.write(data)
    need(source.read_bytes()==b64 and matrix.read_bytes()==generator,"inputs unchanged")
    print("D04 DOCX FD INPUTS VERIFIED")
if __name__=="__main__":main()
