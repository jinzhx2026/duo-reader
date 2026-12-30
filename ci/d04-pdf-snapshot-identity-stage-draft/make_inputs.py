"""Build only two byte-pinned, already-public synthetic PDF originals."""
import base64, hashlib, sys
from pathlib import Path
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def main():
    if len(sys.argv)!=4:raise ValueError("args")
    image,text,out=map(Path,sys.argv[1:])
    if out.exists():raise ValueError("fresh output")
    specs=[(image,"a9315bb95f0ce00bdfca3b0fb0c101b4c1c921f7","image.pdf",150675,"dcecc5d59705c32a3e84977ed75a716a196e79b97823b71c874b6d867e92aee7"),
           (text,"532d45a1b640dbede00ffe57ac5dc92e06dc79ad","text.pdf",47038,"44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2")]
    prepared=[]
    for source,githash,name,size,digest in specs:
        raw=source.read_bytes()
        if blob(raw)!=githash:raise ValueError("source pin")
        decoded=base64.b64decode(b"".join(raw.split()),validate=True)
        if len(decoded)!=size or hashlib.sha256(decoded).hexdigest()!=digest:raise ValueError("fixture pin")
        prepared.append((source,raw,name,decoded))
    out.mkdir(mode=0o700)
    for source,raw,name,decoded in prepared:
        with (out/name).open("xb") as fd:fd.write(decoded)
        if source.read_bytes()!=raw:raise ValueError("source changed")
    print("D04 PDF TWO PUBLIC SYNTHETIC IDENTITIES VERIFIED")
if __name__=="__main__":main()
