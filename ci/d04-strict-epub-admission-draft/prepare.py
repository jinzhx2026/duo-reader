"""Dormant exact EPUB snapshot test: official ZIPFoundation source only, no package scripts."""
import argparse, hashlib, io, json, re, subprocess, zipfile
from pathlib import Path

BASE="5442197b82411cfd2385ca0fa7840f3857349dd3"
ZIP_COMMIT="02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0"
ZIP_TREE="c9636773a59ac51af7aa84f4ec18f050f716a56a"
D04="ci/d04-strict-admission-rejection-draft/"
PRODUCT={
    "project.yml":"47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94",
    "DuoReader/ImportedBook.swift":"e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d",
    "ci/epub-opf-duplicate-manifest-draft/recipe.json":"86c76dfa60c10f613d34aacdd92cbc72dfa65caa",
    "ci/epub-opf-explicit-identity-mode-draft/recipe.json":"6426509ad4ce2c86391ab35d0e3bdfdde0160948",
    "ci/epub-d09/build_fixture.py":"687f258f4c7598825a9421c3619fb394af18f0a2",
    D04+"StrictCopiedSourceRead.swift":"4b7c1c51349b8e8020d0239fe79896d91d2b3807",
    D04+"PendingFixtureStore.swift":"953c8c590c119844386b3a09257f40c61e3d8d7a",
}
ZIP_PINS={
    "Package.swift":"26c76d064603d2674bd4357e91d739e7876c7c81",
    "Package@swift-5.9.swift":"8357a49d892dd914e8b7cd37f94995b3088ceda5",
    "LICENSE":"c75242b003e8e95076eb5a80a2151e3b3a891d17",
    "Sources/CZLib/module.modulemap":"9d402b04ab8921326d38cfab5d6040f4647f37da",
    "Sources/CZLib/shim.h":"a04f44214b4cd2d636a420cab6e6eff8fd351dfd",
    "Sources/ZIPFoundation/Archive.swift":"8e79794c16bfcce6b8f0234669112d2103d0e343",
    "Sources/ZIPFoundation/Archive+MemoryFile.swift":"8d01536f6951f8574c47426f70bb15bd69c9ccd0",
}
RECIPE="e286447df4e91bb3108f31e01553e77f585a78fb"
FIXTURE="4c1ffdb0fa07d0a7e457eebd72be3b027fd2041c"

def need(ok,label):
    if not ok: raise ValueError(label)

def blob(raw):
    return hashlib.sha1(("blob %d"%len(raw)).encode("ascii")+b"\0"+raw).hexdigest()

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("repo",type=Path)
    cli.add_argument("upstream",type=Path)
    cli.add_argument("out",type=Path)
    a=cli.parse_args()
    repo=a.repo.resolve(strict=True); upstream=a.upstream.resolve(strict=True); out=a.out.resolve()
    need(repo!=upstream and not out.exists() and not out.is_relative_to(repo) and not out.is_relative_to(upstream),"fresh separate output")
    def git(root,*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=20)
    need(git(repo,"rev-parse",BASE+"^{commit}").decode().strip()==BASE,"project commit")
    need(git(upstream,"rev-parse",ZIP_COMMIT+"^{commit}").decode().strip()==ZIP_COMMIT,"dependency commit")
    need(git(upstream,"rev-parse",ZIP_COMMIT+"^{tree}").decode().strip()==ZIP_TREE,"dependency tree")
    def get(root,commit,path,pin):
        raw=git(root,"show",commit+":"+path)
        need(blob(raw)==pin,"input pin")
        return raw
    product={k:get(repo,BASE,k,v) for k,v in PRODUCT.items()}
    deps={k:get(upstream,ZIP_COMMIT,k,v) for k,v in ZIP_PINS.items()}
    need(b"url: https://github.com/weichsel/ZIPFoundation.git" in product["project.yml"] and b"exactVersion: 0.9.19" in product["project.yml"],"declared official dependency")
    need(b"MIT License" in deps["LICENSE"],"license")
    # All direct Swift source inputs derive from the exact verified tree. No
    # Package.swift execution, tests, plugins, resources or nested source dirs.
    entries=git(upstream,"ls-tree","-r","-z",ZIP_COMMIT,"--","Sources/ZIPFoundation")
    src={}
    for row in entries.split(b"\0"):
        if not row: continue
        meta,rawpath=row.split(b"\t",1)
        mode,kind,sha=meta.decode("ascii").split()
        path=rawpath.decode("ascii")
        if not path.endswith(".swift"): continue
        need(mode=="100644" and kind=="blob" and re.fullmatch(r"Sources/ZIPFoundation/[A-Za-z0-9_+.-]+\.swift",path) is not None,"direct source scope")
        need(path not in src,"duplicate source path")
        raw=get(upstream,ZIP_COMMIT,path,sha)
        need(0<len(raw)<1<<20,"source cap")
        src[path]=(sha,raw)
    need(10<=len(src)<=64 and "Sources/ZIPFoundation/Archive.swift" in src and
         "Sources/ZIPFoundation/Archive+MemoryFile.swift" in src,"complete frozen direct source set")
    need(len({Path(k).name for k in src})==len(src),"distinct source basenames")
    need(src["Sources/ZIPFoundation/Archive.swift"][0]==ZIP_PINS["Sources/ZIPFoundation/Archive.swift"],"archive pin")
    need(src["Sources/ZIPFoundation/Archive+MemoryFile.swift"][0]==ZIP_PINS["Sources/ZIPFoundation/Archive+MemoryFile.swift"],"memory pin")
    here=Path(__file__).resolve().parent
    recipe=(here/"recipe.json").read_bytes()
    fixture=(here/"StrictCopiedEPUBAdmissionChecks.swift").read_bytes()
    need(blob(recipe)==RECIPE and blob(fixture)==FIXTURE,"new exact recipe/fixture")
    def apply(raw,r):
        need(blob(raw)==r["input_sha"],"patch input")
        original=raw
        for e in r["edits"]:
            old=e["before"].encode(); new=e["after"].encode()
            need(raw.count(old)==1,"unique edit")
            raw=raw.replace(old,new,1)
        need(blob(raw)==r["output_sha"],"patch output")
        inv=raw
        for e in reversed(r["edits"]):
            old=e["before"].encode();new=e["after"].encode()
            need(inv.count(new)==1,"unique inverse")
            inv=inv.replace(new,old,1)
        need(inv==original,"inverse")
        return raw
    raw=product["DuoReader/ImportedBook.swift"]
    for r in [product["ci/epub-opf-duplicate-manifest-draft/recipe.json"],product["ci/epub-opf-explicit-identity-mode-draft/recipe.json"],recipe]:
        raw=apply(raw,json.loads(r))
    need(blob(raw)=="d507359309a1380a74a2ac244c5ed5dab5062a0d","full candidate")
    builder=product["ci/epub-d09/build_fixture.py"]
    ns={"__name__":"pinned_epub_fixture"}
    exec(compile(builder,"<exact-builder>","exec"),ns)
    original=ns["build"]()
    need(len(original)==5481 and hashlib.sha256(original).hexdigest()=="c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a","original donor")
    def alias_bytes():
        out=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(original)) as z,zipfile.ZipFile(out,"w",compression=zipfile.ZIP_STORED,allowZip64=False) as dest:
            need(z.testzip() is None,"valid donor")
            for info in z.infolist():
                b=z.read(info)
                if info.filename=="OPS/book.opf":
                    anchor=b"</manifest>"
                    need(b.count(anchor)==1 and b.count(b'id="first"')==1,"exact OPF edit")
                    b=b.replace(anchor,b'<item id="first" href="b.xhtml" media-type="application/xhtml+xml"/>'+anchor,1)
                dest.writestr(info,b)
        return out.getvalue()
    alias=alias_bytes()
    need(alias==alias_bytes() and alias!=original and len(alias)<128<<20,"deterministic alias")
    with zipfile.ZipFile(io.BytesIO(original)) as z,zipfile.ZipFile(io.BytesIO(alias)) as a:
        need(a.testzip() is None and a.namelist()==z.namelist(),"valid alias")
        need(all(a.read(n)==z.read(n) for n in z.namelist() if n!="OPS/book.opf"),"unchanged other parts")
    out.mkdir(mode=0o700)
    upstream_src=out/"zip-src"; upstream_src.mkdir(mode=0o700)
    cz=out/"cz";cz.mkdir(mode=0o700)
    app=out/"fixture";app.mkdir(mode=0o700)
    for path,(_,rawsrc) in src.items(): (upstream_src/Path(path).name).write_bytes(rawsrc)
    (cz/"module.modulemap").write_bytes(deps["Sources/CZLib/module.modulemap"])
    (cz/"shim.h").write_bytes(deps["Sources/CZLib/shim.h"])
    (out/"ZIPFoundation-LICENSE").write_bytes(deps["LICENSE"])
    (out/"upstream-pins.json").write_text(json.dumps({k:v[0] for k,v in sorted(src.items())},sort_keys=True)+"\n")
    (app/"ImportedBook.swift").write_bytes(raw)
    (app/"StrictCopiedEPUBAdmissionChecks.swift").write_bytes(fixture)
    for name in ["StrictCopiedSourceRead.swift","PendingFixtureStore.swift"]: (app/name).write_bytes(product[D04+name])
    (app/"original.epub").write_bytes(original)
    (app/"alias.epub").write_bytes(alias)
    (app/"expected.json").write_text(json.dumps(ns["PARAGRAPHS"],ensure_ascii=False),encoding="utf-8")
    need(len(list(out.rglob("module.modulemap")))==1,"single official module map")
    print("D04 STRICT COPIED EPUB SOURCE VERIFIED")
if __name__=="__main__": main()
