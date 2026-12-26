"""Extract actual new pure gate, no shadow type or native playback."""
import argparse,hashlib
from pathlib import Path
POST="36c22612419ed867089b042d3ece7b4892f36d850487d67966f5ef4c848057fb"
def render(path):
    p=Path(path)
    if not p.is_file() or p.is_symlink() or p.stat().st_nlink!=1:raise RuntimeError("unsafe threshold source")
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=POST:raise RuntimeError("exact threshold postimage drift")
    text=raw.decode("utf8")
    a="struct CanopyPlaybackGate {";b="\n\n/// The offline render"
    if text.count(a)!=1 or text.count(b)!=1:raise RuntimeError("exact gate anchors")
    code=a+text.split(a,1)[1].split(b,1)[0]
    if not code.endswith("}") or "AVPlayer" in code:raise RuntimeError("pure gate boundary")
    return ("import Foundation\n\n"+code+"\n").encode()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    data=render(a.source)
    with a.out.open("xb") as f:f.write(data)
    print(hashlib.sha256(data).hexdigest())
