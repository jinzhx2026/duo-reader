"""Emit only the exact dormant UIKit adapter for an Apple typecheck."""
import argparse,hashlib,json,subprocess
from pathlib import Path

def need(ok,label):
    if not ok:raise ValueError(label)
def blob(raw):
    return hashlib.sha1(("blob %d"%len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();repo=a.repo.resolve(strict=True);out=a.out.resolve()
    need(not out.exists() and not out.is_relative_to(repo),"fresh outside checkout")
    here=Path(__file__).resolve().parent
    r=json.loads((here/"STRICT_UIKIT_ADAPTER.review.json").read_bytes())
    def pinned(path,digest):
        raw=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"show",r["base"]+":"+path],timeout=15)
        need(blob(raw)==digest,"input pin")
        return raw
    source=pinned(r["path"],r["input_sha"]).decode("utf-8","strict")
    for path,digest in r["pins"].items():pinned(path,digest)
    need(len(r["edits"])==1,"one insertion")
    e=r["edits"][0]
    old,new=e["before"],e["after"]
    need(old=="struct PersonalShelfView: View {" and new.endswith(old),"exact anchor")
    need(source.count(old)==1,"unique anchor")
    post=source.replace(old,new,1)
    need(blob(post.encode())==r["output_sha"] and post.count(new)==1 and post.replace(new,old,1)==source,"post and inverse")
    insertion=new[:-len(old)]
    need("struct StrictShelfDocumentPicker: UIViewControllerRepresentable" in insertion and "collection.receive" not in insertion,"adapter scope")
    out.mkdir(mode=0o700)
    (out/"StrictShelfDocumentPicker.swift").write_text("import Foundation\nimport SwiftUI\nimport UIKit\nimport UniformTypeIdentifiers\n\n"+insertion,encoding="utf-8")
    print("D04 STRICT UIKIT ADAPTER SOURCE VERIFIED")
if __name__=="__main__":main()
