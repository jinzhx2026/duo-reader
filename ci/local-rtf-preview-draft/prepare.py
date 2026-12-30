"""Prepare two exact public synthetic ASCII RTF sources and pinned Swift inputs."""
import argparse,hashlib
from pathlib import Path
PINS={"LocalRTFPreview.swift":"2012745ea4aebe61fa3acf10f05ca8462a9572ba",
      "LocalRTFPreviewChecks.swift":"f656741e3dc7857590669f013a566f1aed5a0d99"}
SAMPLES={
 "plain.rtf":("{\\rtf1\\ansi\\ansicpg1252\\uc1 \\u26631?\\u-26472? \\{A\\} \\\\\\par line\\tab B\\line {\\b Visible} A\\~B}\r\n".encode("ascii"),"4b38c2a4cfd0af9aacb2bde8e392b77c14787f91"),
 "unsupported.rtf":("{\\rtf1\\ansi\\ansicpg1252\\uc1 Before {\\field{\\*\\fldinst INCLUDETEXT sample.rtf}{\\fldrslt untrusted result}} After}\r\n".encode("ascii"),"c3afdcc53365cb0841f8e3944c5c025065cfcfda"),
}
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument("out",type=Path);args=ap.parse_args()
    out=args.out
    assert not out.exists() and not out.is_symlink()
    here=Path(__file__).resolve().parent
    sources={}
    for name,pin in PINS.items():
        q=here/name;assert q.is_file() and not q.is_symlink()
        raw=q.read_bytes();assert blob(raw)==pin
        sources[name]=raw
    for name,(raw,pin) in SAMPLES.items():
        assert blob(raw)==pin and len(raw)<=114 and raw.isascii()
        sources[name]=raw
    out.mkdir(mode=0o700)
    sums=[]
    for name,raw in sorted(sources.items()):
        with (out/name).open("xb") as f:f.write(raw)
        sums.append(hashlib.sha256(raw).hexdigest()+"  "+name+"\n")
    (out/"sha256sums").write_text("".join(sums),encoding="ascii")
    print("LOCAL RTF SOURCE ADAPTIVE INPUTS VERIFIED")
if __name__=="__main__":main()
