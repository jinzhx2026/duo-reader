"""Stage fixed synthetic literal HTML samples and dormant two-unit preview fixture."""
import argparse, hashlib, subprocess
from pathlib import Path

BASE="fe24ffc3f6af297906955b5c68dc6634c41360f9"
CONTEXT={
    "DuoReader/PersonalShelf.swift":"ad378abbd5e015fba5a144a9e52a29a7a9bcb516",
    "DuoReader/LibraryView.swift":"73ee907b5a7f391022f3b0da3a3c312057e6f882",
    "DuoReader/CollectionStore.swift":"523db497f38d35e92b6376ee8553f51204928efb",
    "Config/Inbox.swift":"0e6f368320920423655ba791a42f6beeea5a2253",
    "DuoReader/ImportedBook.swift":"e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d",
    "ci/markdown-local-preview-draft/MarkdownPreview.swift":"848467a5df4e28a5a6284f6b75323f4582554634",
}
SOURCE={
    "LocalHTMLPreview.swift":"0978d1095360cf7fd992a68b3b4a189ea77ad807",
    "LocalHTMLPreviewChecks.swift":"a59c8b533bc50813d6b1153472d440a34fca95bd",
}
def need(ok,label):
    if not ok: raise ValueError(label)
def blob(raw): return hashlib.sha1(("blob %d"%len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("repo",type=Path);cli.add_argument("out",type=Path)
    a=cli.parse_args();repo=a.repo.resolve(strict=True);out=a.out.resolve()
    need(not a.out.is_symlink() and not out.exists() and not out.is_relative_to(repo),"fresh separate output")
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=20)
    need(git("rev-parse",BASE+"^{commit}").decode().strip()==BASE,"context commit")
    for path,h in CONTEXT.items():
        need(blob(git("show",BASE+":"+path))==h,"context pin")
    here=Path(__file__).resolve().parent
    out.mkdir(mode=0o700)
    for name,h in SOURCE.items():
        b=(here/name).read_bytes();need(blob(b)==h,"fixture source pin")
        (out/name).write_bytes(b)
    samples={
        "supported.html":("\ufeff<!DOCTYPE html>\r\n<html><head><title>Hidden &amp;</title></head><body><h1>Alpha <em>&amp; Beta</em></h1><p>One <strong>two</strong><br/>Three &lt;script&gt;</p><ul><li>Item&nbsp;A</li><li>Item B</li></ul><div>Tail</div></body></html>\r\n".encode(),237,"804c9ee85dcb6cf49f398ae8c49ca123242e5f2a83112f8cb75f143bb1777ddd"),
        "unsupported.htm":("\ufeff<html><body><script>literal()</script><img src=\"https://example.invalid/not-read\"/><p>Original remains literal.</p></body></html>\r\n".encode(),134,"f0b75819e23c704dfd085028796b5c5355f11c6716d9ba0c815cc32086754a29"),
    }
    lines=[]
    for name,(b,size,digest) in samples.items():
        need(len(b)==size and hashlib.sha256(b).hexdigest()==digest,"immutable synthetic source digest")
        (out/name).write_bytes(b);lines.append(digest+"  "+name+"\n")
    (out/"sha256sums").write_text("".join(lines),encoding="ascii")
    print("LOCAL HTML SOURCE ADAPTIVE FIXTURE VERIFIED")
if __name__=="__main__": main()
