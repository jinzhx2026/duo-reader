"""Stage fixed synthetic CSV/TSV donors and exact dormant two-unit preview."""
import argparse, hashlib, subprocess
from pathlib import Path

BASE="5b6bcb2cb2f12fdf74c93400a26e1b15d7f20e46"
CONTEXT={
    "DuoReader/PersonalShelf.swift":"ad378abbd5e015fba5a144a9e52a29a7a9bcb516",
    "DuoReader/LibraryView.swift":"73ee907b5a7f391022f3b0da3a3c312057e6f882",
    "DuoReader/CollectionStore.swift":"523db497f38d35e92b6376ee8553f51204928efb",
    "Config/Inbox.swift":"0e6f368320920423655ba791a42f6beeea5a2253",
    "DuoReader/ImportedBook.swift":"e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d",
    "ci/markdown-local-preview-draft/MarkdownPreview.swift":"848467a5df4e28a5a6284f6b75323f4582554634",
    "ci/local-html-preview-draft/LocalHTMLPreview.swift":"0978d1095360cf7fd992a68b3b4a189ea77ad807",
}
SOURCE={"LocalDelimitedPreview.swift":"96f9aca9b84562724110165e24a29eab2a903ff8",
        "LocalDelimitedPreviewChecks.swift":"2fbec2e20248f8527b45a45cd395ddf837f3f020"}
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
        "sample.csv":('\ufeffName,Value,Note\r\n"Alpha, one","=1+1","quote ""x"""\r\nBeta,"line\r\nbreak",@plain\r\n'.encode(),82,"3bc2c2582904d0182bb1210fc9c8a56e8c90d4854bbdc8db1d4dd648a2ddb515"),
        "sample.tsv":('Name\tValue\r\n"Alpha\tone"\t"+SUM(1,2)"\r\nBeta\t"line\nbreak"\r\n'.encode(),56,"570732f2a5454f70e9024ff598959348ba8436209d9ec62fb58d5dd554d399c4"),
    }
    lines=[]
    for name,(b,size,h) in samples.items():
        need(len(b)==size and hashlib.sha256(b).hexdigest()==h,"exact synthetic original digest")
        (out/name).write_bytes(b);lines.append(h+"  "+name+"\n")
    (out/"sha256sums").write_text("".join(lines),encoding="ascii")
    print("LOCAL DELIMITED SOURCE ADAPTIVE FIXTURE VERIFIED")
if __name__=="__main__": main()
