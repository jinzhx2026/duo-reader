"""Correct host-only collection extraction, then one real unchanged product compile."""
import argparse, hashlib, importlib.util, os, re, subprocess as sp, sys
from pathlib import Path
from urllib.parse import urlparse
ROOT=Path.cwd()
OLD=ROOT/"ci/modular-compile-gate-draft"
sys.path.insert(0,str(OLD))
import gate
import compile as original
PRIOR="244b796d218f965a1006b7470a8eec6304db34c7"
PRIOR_RUN="51965052189"
PINS={
"DuoReader/PersonalShelf.swift":"baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89",
"DuoReader/DuoReaderApp.swift":"d3dfaba6264999198f5367e4c1536715ee3d5ce73e8dae2d9a47db9fbd9b06f9",
"DuoReader/LibraryTexts.swift":"051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8",
"DuoReader/LibraryCatalog.swift":"1dec9eb355a2adca7c7d89db3f6f36720c55a3d5f0b7e410eaac757ce513dec9",
"ci/test_collection.sh":"5eb2d7912127e9cf7481c89e3b92808526c721f3ad871b835ad8e5ce75b2ce9a",
"ci/CollectionChecks.swift":"721af975451a5c0b918222bb65977624bdace552fea2a08c4b7f93b7409206fc",
".github/workflows/duo-six-module-compile-only.yml":"cffb2b8be0b5c1cf08b8279f5fc96949a5331aa4ea8efdfb5b8d2273ec79ae35",
}
def split_once(text,prefix):
    found=[m.start() for m in re.finditer(r"^"+re.escape(prefix),text,re.M)]
    gate.need(len(found)==1,"unique extraction marker "+prefix)
    return text[:found[0]],text[found[0]:]
def extracts(root,ref,tmp):
    gate.git(root,"merge-base","--is-ancestor",PRIOR,ref)
    for name,want in PINS.items():
        gate.need(gate.sha(gate.blob(root,ref,name))==want and gate.sha(gate.blob(root,PRIOR,name))==want,"prior source changed "+name)
        post="c81efd649bb8ae072b12d3f416740c247e23067eee3e7e5ebf5d6e42d9f79f29" if name=="DuoReader/PersonalShelf.swift" else want
        gate.need(gate.sha(gate.regular(root/name))==post,"prepared input drift "+name)
    app=(root/"DuoReader/DuoReaderApp.swift").read_text()
    shelf=(root/"DuoReader/PersonalShelf.swift").read_text()
    checks=(root/"ci/CollectionChecks.swift").read_text()
    _,book=split_once(app,"struct Book: Identifiable {")
    # Exact historical sed end: first conditional following Book, not other conditional earlier in app.
    book=book.split("\n#if targetEnvironment",1)[0]+"\n"
    gate.need(book.count("VolumeSnapshot")==1 and book.count("preparedSnapshot")==2 and book.count("preparedImport")==1 and
              "var preparedSnapshot: VolumeSnapshot? = nil" in book and
              "var preparedImport: Bool { preparedSnapshot != nil }" in book,"Book snapshot reference changed")
    gate.need(shelf.count("struct VolumeSnapshot: Sendable {")==1,"actual real snapshot absent")
    old=gate.blob(root,PRIOR,"DuoReader/PersonalShelf.swift").decode()
    def snapshot(text):return split_once(text,"struct VolumeSnapshot: Sendable {")[1].split("\n// Begin visible reading",1)[0]
    gate.need(snapshot(shelf)==snapshot(old),"actual snapshot body changed")
    rules,_=split_once((root/"DuoReader/SourcePolicy.swift").read_text(),"@MainActor")
    collection=(root/"DuoReader/CollectionStore.swift").read_text()
    index,_=split_once(collection,"@MainActor")
    _,racks=split_once(collection,"struct HallRack {")
    racks=racks.split("\n#if targetEnvironment",1)[0]+"\n"
    gate.need(all(not re.search(r"\b(VolumeSnapshot|preparedSnapshot|preparedImport)\b",s) for s in (rules,index,racks,checks)),"snapshot used by model tests")
    gate.need(all(not re.search(r"\b(VolumeSnapshot|preparedSnapshot|preparedImport)\b",(root/n).read_text()) for n in ("DuoReader/LibraryTexts.swift","DuoReader/LibraryCatalog.swift")),"snapshot used by model dependency")
    # An uninhabited type permits only nil Optional; cannot fake parsing, reading,
    # restore, or any actual snapshot. No API methods, cases, or initializer.
    (tmp/"Book.swift").write_text("import SwiftUI\nenum VolumeSnapshot: Sendable {}\n"+book)
    (tmp/"Index.swift").write_text(index+racks)
    (tmp/"Rules.swift").write_text(rules)
def verify_urls(raw):
    lines=raw.splitlines()
    gate.need(len(lines)==6 and len(set(lines))==6,"exact unique catalog row count")
    urls=[urlparse(x) for x in lines]
    gate.need(all(u.scheme=="https" and u.hostname and not u.username and not u.password for u in urls),"local URL shape")
    gate.need({u.hostname for u in urls}=={"ws-export.wmcloud.org","eloquentjavascript.net","do1.dr-chuck.com","github.com"},"catalog host set")
def corrected(root,tmp,ref):
    extracts(root,ref,tmp)
    print("PRIOR_FROZEN_FIXTURES_RUN "+PRIOR_RUN+" E06 D05 D06 B08 C-audio D10-helper D10-plan shared-reader",flush=True)
    exe=tmp/"collection-check"
    original.run("shared-collection-compile",["xcrun","--sdk","macosx","swiftc",tmp/"Rules.swift",tmp/"Index.swift",tmp/"Book.swift","DuoReader/LibraryTexts.swift","DuoReader/LibraryCatalog.swift","ci/CollectionChecks.swift","-o",exe])
    print("MODULE shared-collection-fixture BEGIN",flush=True)
    raw=sp.check_output([str(exe)],cwd=root,timeout=120,text=True)
    verify_urls(raw)
    print("MODULE shared-collection-fixture OK",flush=True)
    print("MODULE catalog-local-url-shape OK",flush=True)
def compiler(ref):
    original.fixtures=lambda root,tmp:corrected(root,tmp,ref)
    original.compiler(ROOT,ref)
    print("FOLLOWUP_COLLECTION_AND_APP_COMPILE_ONLY OK",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--ref",required=True);a=p.parse_args();compiler(a.ref)
