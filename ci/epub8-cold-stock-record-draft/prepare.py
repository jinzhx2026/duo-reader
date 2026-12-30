"""Prepare exact cold source/stock record fixture from prior passed EPUB compile inputs."""
import argparse, hashlib, json, re, stat, subprocess
from pathlib import Path

BASE="31f5bc3daa133db326fa7ae09b590c89b1a4eea2"
FIXTURE="5e9d2f120566e5c7f1eb55f6bfce3cbd28dc3d88"
READING={
    "DuoReader/ReadingRecord.swift":"fd912b6e91bb853492c786a1d42407eb2593cd69",
    "DuoReader/ReadingWindow.swift":"df8464470469fd4fa812c326450d657ce5c6f25c",
    "DuoReader/ReaderLayout.swift":"4672ad29ff316274d0978520928bb2db875239a4",
    "DuoReader/CollectionPassages.swift":"18d0699a9d19f9b68dda86db44da8f3f61a3d088",
    "DuoReader/PersonalShelf.swift":"ad378abbd5e015fba5a144a9e52a29a7a9bcb516",
}
EXTRACT="43e9d25f6b924e45044142f4151b45da14bc4236"
def need(ok,label):
    if not ok: raise ValueError(label)
def blob(raw):
    return hashlib.sha1(("blob %d"%len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
def read(path,cap=128<<20):
    s=path.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=cap,"regular fixture input")
    b=path.read_bytes()
    t=path.lstat()
    need(len(b)==s.st_size and (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==
         (t.st_dev,t.st_ino,t.st_mode,t.st_size,t.st_mtime_ns,t.st_ctime_ns),"stable private input")
    return b
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("repo",type=Path);cli.add_argument("compatible",type=Path);cli.add_argument("out",type=Path)
    a=cli.parse_args()
    repo=a.repo.resolve(strict=True);compatible=a.compatible.resolve(strict=True);out=a.out.resolve()
    need(not a.compatible.is_symlink() and not a.out.is_symlink() and compatible.is_dir() and
         not out.exists() and not out.is_relative_to(repo) and not out.is_relative_to(compatible),"fresh output")
    def get(path):
        b=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"show",BASE+":"+path],timeout=20)
        need(blob(b)==READING[path],"reading pin")
        return b
    need(subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"rev-parse",BASE+"^{commit}"],timeout=20).decode().strip()==BASE,"reading base")
    sources={p:get(p) for p in READING}
    src=sources["DuoReader/CollectionPassages.swift"]
    begin=b"    struct Source: Equatable, Sendable {"
    end=b"\n\n    // Process-local only."
    need(src.count(begin)==1 and src.count(end)==1,"identity boundaries")
    i=src.index(begin);j=src.index(end)
    need(i<j,"identity range")
    identity=b"import Foundation\nactor CollectionPassages {\n"+src[i:j]+b"\n}\n"
    need(blob(identity)==EXTRACT,"exact identity-only namespace")
    shelf=sources["DuoReader/PersonalShelf.swift"]
    need(b"UserDefaults.standard.set(i, forKey: key)" in shelf and b"reading.save(key: volume.storageKey, store: .standard)" in shelf and
         b"position = min(max(0, citedParagraph ?? UserDefaults.standard.integer(forKey: key)), paragraphs.count - 1)" in shelf,"actual stock keep/load anchors")
    fixture=read(Path(__file__).resolve().parent/"EPUB8ColdSourceChecks.swift",1<<20)
    need(blob(fixture)==FIXTURE,"new fixture pin")
    entries=json.loads(read(compatible/"upstream-pins.json",1<<20))
    files={Path(k).name:v for k,v in entries.items() if re.fullmatch(r"Sources/ZIPFoundation/[A-Za-z0-9_+.-]+\.swift",k)}
    need(len(files)==len(entries) and 10<=len(files)<=64 and files.get("Archive+MemoryFile.swift")=="8d01536f6951f8574c47426f70bb15bd69c9ccd0","exact prior upstream metadata")
    for sub,expected in [("zip-src",set(files)),("cz",{"module.modulemap","shim.h"}),
        ("fixture",{"ImportedBook.swift","StrictCopiedEPUBAdmissionChecks.swift","StrictCopiedSourceRead.swift","PendingFixtureStore.swift","original.epub","alias.epub","expected.json"})]:
        d=compatible/sub
        need(d.is_dir() and not d.is_symlink() and {p.name for p in d.iterdir()}==expected,"prior flat scope")
    out.mkdir(mode=0o700)
    for sub in ["zip-src","cz","fixture"]: (out/sub).mkdir(mode=0o700)
    for name,h in files.items():
        b=read(compatible/"zip-src"/name,1<<20)
        expected="b0d7387bafd7caaead1e26186f9ac245eb3138c7" if name=="Archive+MemoryFile.swift" else h
        need(blob(b)==expected,"prior actual compatible source")
        (out/"zip-src"/name).write_bytes(b)
    fixed={"cz/module.modulemap":"9d402b04ab8921326d38cfab5d6040f4647f37da","cz/shim.h":"a04f44214b4cd2d636a420cab6e6eff8fd351dfd",
           "fixture/ImportedBook.swift":"d507359309a1380a74a2ac244c5ed5dab5062a0d","fixture/StrictCopiedSourceRead.swift":"4b7c1c51349b8e8020d0239fe79896d91d2b3807",
           "fixture/PendingFixtureStore.swift":"953c8c590c119844386b3a09257f40c61e3d8d7a","ZIPFoundation-LICENSE":"c75242b003e8e95076eb5a80a2151e3b3a891d17"}
    for name,h in fixed.items():
        b=read(compatible/name);need(blob(b)==h,"unchanged fixture/source")
        (out/name).write_bytes(b)
    for name in ["fixture/original.epub","fixture/expected.json"]:
        b=read(compatible/name)
        if name.endswith(".epub"):
            need(len(b)==5481 and hashlib.sha256(b).hexdigest()=="c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a","pinned donor")
        else:
            rows=json.loads(b)
            need(len(rows)==16 and rows[7].startswith("第08段潮汐回声：晨光照着石桥和木船，记录员沿着旧码头逐一核对标牌。"),"fixed source sentence")
        (out/name).write_bytes(b)
    for name in ["ReadingRecord.swift","ReadingWindow.swift","ReaderLayout.swift"]:
        (out/"fixture"/name).write_bytes(sources["DuoReader/"+name])
    (out/"fixture"/"CollectionSourceIdentity.swift").write_bytes(identity)
    (out/"fixture"/"EPUB8ColdSourceChecks.swift").write_bytes(fixture)
    need(len(list(out.rglob("module.modulemap")))==1 and len(list((out/"fixture").glob("*.swift")))==8,"exact compile units")
    print("D04 EPUB8 COLD STOCK RECORD SOURCE VERIFIED")
if __name__=="__main__": main()
