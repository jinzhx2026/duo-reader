"""Dormant: emit exact stock/patched XML delegates + fixture, and verified synthetic OPF."""
import argparse, hashlib, io, json, subprocess, zipfile
from pathlib import Path

def need(ok, label):
    if not ok:
        raise ValueError(label)

def blob(raw):
    return hashlib.sha1(("blob %d" % len(raw)).encode("ascii")+b"\0"+raw).hexdigest()

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("repo",type=Path)
    cli.add_argument("out",type=Path)
    args=cli.parse_args()
    here=Path(__file__).resolve().parent
    r=json.loads((here/"recipe.json").read_bytes())
    repo=args.repo.resolve(strict=True)
    out=args.out.resolve()
    need(not out.is_relative_to(repo) and not out.exists(), "fresh outside checkout")
    def pinned(path,sha):
        raw=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"show",r["base"]+":"+path],timeout=15)
        need(blob(raw)==sha,"source pin")
        return raw
    raw=pinned(r["path"],r["input_sha"])
    text=raw.decode("utf-8","strict")
    a,z=r["class_start"],r["class_end"]
    need(text.count(a)==text.count(z)==1,"class scope")
    old=a+text.split(a,1)[1].split(z,1)[0]
    new=old
    for e in r["edits"]:
        need(new.count(e["before"])==1,"exact edit")
        new=new.replace(e["before"],e["after"],1)
    post=text.replace(old,new,1)
    need(blob(post.encode("utf-8"))==r["output_sha"],"postimage")
    inverse=new
    for e in reversed(r["edits"]):
        need(inverse.count(e["after"])==1,"inverse hunk")
        inverse=inverse.replace(e["after"],e["before"],1)
    need(inverse==old and post.replace(new,old,1)==text,"exact inverse")
    def renamed(s,name):
        need(s.count(a)==1,"rename scope")
        return s.replace(a,a.replace("BookXML",name),1)
    builder=pinned(r["builder_path"],r["builder_blob"])
    ns={"__name__":"pinned_synthetic_fixture"}
    exec(compile(builder,"<pinned-synthetic-builder>","exec"),ns)
    donor=ns["build"]()
    need(len(donor)==5481 and hashlib.sha256(donor).hexdigest()==r["donor_sha256"],"donor pin")
    with zipfile.ZipFile(io.BytesIO(donor)) as archive:
        need(archive.namelist()==["mimetype","META-INF/container.xml","OPS/book.opf","OPS/b.xhtml","OPS/nav.xhtml","OPS/a.xhtml"] and archive.testzip() is None,"donor members")
        opf=archive.read("OPS/book.opf")
    out.mkdir(mode=0o700)
    prefix="import Foundation\nimport FoundationXML\nenum ImportedBook { enum Failure: Error { case invalid } }\n"
    fixture=(here/"OPFDuplicateManifestFixtures.swift").read_text(encoding="utf-8")
    (out/"main.swift").write_text(prefix+renamed(old,"StockBookXML")+renamed(new,"CandidateBookXML")+fixture,encoding="utf-8")
    (out/"book.opf").write_bytes(opf)
    print("DUO_OPF_DUPLICATE_MANIFEST_PREPARED")

if __name__=="__main__":
    main()
