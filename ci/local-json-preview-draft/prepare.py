"""Stage fixed synthetic JSON donors and exact dormant two-unit preview."""
import argparse, hashlib, subprocess
from pathlib import Path

BASE="6ff56193afc1f7f5eb2ea98e3099d0cdd978ea84"
CONTEXT={
    "DuoReader/PersonalShelf.swift":"ad378abbd5e015fba5a144a9e52a29a7a9bcb516",
    "DuoReader/LibraryView.swift":"73ee907b5a7f391022f3b0da3a3c312057e6f882",
    "DuoReader/CollectionStore.swift":"523db497f38d35e92b6376ee8553f51204928efb",
    "Config/Inbox.swift":"0e6f368320920423655ba791a42f6beeea5a2253",
    "DuoReader/ImportedBook.swift":"e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d",
    "ci/local-delimited-preview-draft/LocalDelimitedPreview.swift":"96f9aca9b84562724110165e24a29eab2a903ff8",
}
SOURCE={"LocalJSONPreview.swift":"7086e312b7db2281425a3782e220a78197d7328d",
        "LocalJSONPreviewChecks.swift":"6acb01fab688247470878daed93a96bca5d95f9e"}
def need(ok,label):
    if not ok: raise ValueError(label)
def blob(raw): return hashlib.sha1(("blob %d"%len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
def main():
    cli=argparse.ArgumentParser();cli.add_argument("repo",type=Path);cli.add_argument("out",type=Path)
    a=cli.parse_args();repo=a.repo.resolve(strict=True);out=a.out.resolve()
    need(not a.out.is_symlink() and not out.exists() and not out.is_relative_to(repo),"fresh output")
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=20)
    need(git("rev-parse",BASE+"^{commit}").decode().strip()==BASE,"context commit")
    for path,h in CONTEXT.items(): need(blob(git("show",BASE+":"+path))==h,"context pin")
    here=Path(__file__).resolve().parent;out.mkdir(mode=0o700)
    for name,h in SOURCE.items():
        b=(here/name).read_bytes();need(blob(b)==h,"source pin");(out/name).write_bytes(b)
    samples={
        "a.json":('\ufeff{"title":"河湾","n":9007199254740993123456789,"rate":-0.0100E+8000,"children":[true,false,null,{},[]],"literal":"https://example.invalid/a"}\r\n'.encode(),147,"0bb1c350e083319e6797e4540620b21cb7153131"),
        "b.json":(r'{"escaped":"\uD83D\uDE80\n\/","formula":"=SUM(A1:A2)","literal":"<script>","nested":{"n":1}}'.encode(),92,"9ca2a3e9a7e4266fbb346ea2fb251222d6e76a75"),
    }
    lines=[]
    for name,(b,size,h) in samples.items():
        need(len(b)==size and blob(b)==h,"exact synthetic original digest")
        (out/name).write_bytes(b);lines.append(hashlib.sha256(b).hexdigest()+"  "+name+"\n")
    (out/"sha256sums").write_text("".join(lines),encoding="ascii")
    print("LOCAL JSON SOURCE ADAPTIVE FIXTURE VERIFIED")
if __name__=="__main__": main()
