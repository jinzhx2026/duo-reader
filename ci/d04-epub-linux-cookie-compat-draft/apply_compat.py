"""Copy the exact prior prepared EPUB fixture, changing one Linux-only upstream line."""
import argparse, hashlib, json, re, stat
from pathlib import Path

RECIPE="715ca8eff2f80293895d461965bc855a90c33cd8"
ORIGINAL="8d01536f6951f8574c47426f70bb15bd69c9ccd0"
PATCHED="b0d7387bafd7caaead1e26186f9ac245eb3138c7"
def need(ok,label):
    if not ok: raise ValueError(label)
def blob(raw):
    return hashlib.sha1(("blob %d"%len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
def read(path,cap=128<<20):
    s=path.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=cap,"regular pinned input")
    raw=path.read_bytes()
    t=path.lstat()
    need(len(raw)==s.st_size and (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==
         (t.st_dev,t.st_ino,t.st_mode,t.st_size,t.st_mtime_ns,t.st_ctime_ns),"stable private input")
    return raw
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("prepared",type=Path);cli.add_argument("out",type=Path)
    a=cli.parse_args()
    need(not a.prepared.is_symlink() and a.prepared.is_dir(),"prepared private directory")
    prepared=a.prepared.resolve(strict=True);out=a.out.resolve()
    need(not a.out.is_symlink() and not out.exists() and not out.is_relative_to(prepared),"fresh separate output")
    recipe=read(Path(__file__).resolve().parent/"linux-compat.recipe.json",1<<20)
    need(blob(recipe)==RECIPE,"recipe")
    r=json.loads(recipe)
    pins=read(prepared/"upstream-pins.json",1<<20)
    entries=json.loads(pins)
    need(10<=len(entries)<=64,"upstream direct source set")
    files={Path(k).name:v for k,v in entries.items() if re.fullmatch(r"Sources/ZIPFoundation/[A-Za-z0-9_+.-]+\.swift",k)}
    need(len(files)==len(entries) and files.get("Archive+MemoryFile.swift")==ORIGINAL,"exact source names")
    for sub, expected in [
        ("zip-src",set(files)),("cz",{"module.modulemap","shim.h"}),
        ("fixture",{"ImportedBook.swift","StrictCopiedEPUBAdmissionChecks.swift","StrictCopiedSourceRead.swift","PendingFixtureStore.swift","original.epub","alias.epub","expected.json"})
    ]:
        d=prepared/sub
        need(d.is_dir() and not d.is_symlink() and {p.name for p in d.iterdir()}==expected,"flat source boundary")
    need({p.name for p in prepared.iterdir()}=={"zip-src","cz","fixture","ZIPFoundation-LICENSE","upstream-pins.json"},"prepared exact scope")
    out.mkdir(mode=0o700)
    for sub in ["zip-src","cz","fixture"]: (out/sub).mkdir(mode=0o700)
    sdk_source={}
    for name,h in files.items():
        raw=read(prepared/"zip-src"/name,1<<20)
        need(blob(raw)==h,"upstream blob")
        sdk_source[name]=raw
        if name=="Archive+MemoryFile.swift":
            need(blob(raw)==r["input_sha"]==ORIGINAL,"exact original")
            old=r["edits"][0]["before"].encode();new=r["edits"][0]["after"].encode()
            need(len(r["edits"])==1 and raw.count(old)==1,"one exact edit")
            patched=raw.replace(old,new,1)
            need(blob(patched)==r["output_sha"]==PATCHED and patched.count(new)==1 and patched.replace(new,old,1)==raw,"exact reverse")
            raw=patched
        (out/"zip-src"/name).write_bytes(raw)
    fixed={"cz/module.modulemap":"9d402b04ab8921326d38cfab5d6040f4647f37da","cz/shim.h":"a04f44214b4cd2d636a420cab6e6eff8fd351dfd",
           "fixture/ImportedBook.swift":"d507359309a1380a74a2ac244c5ed5dab5062a0d",
           "fixture/StrictCopiedEPUBAdmissionChecks.swift":"4c1ffdb0fa07d0a7e457eebd72be3b027fd2041c",
           "fixture/StrictCopiedSourceRead.swift":"4b7c1c51349b8e8020d0239fe79896d91d2b3807",
           "fixture/PendingFixtureStore.swift":"953c8c590c119844386b3a09257f40c61e3d8d7a",
           "ZIPFoundation-LICENSE":"c75242b003e8e95076eb5a80a2151e3b3a891d17"}
    for name,h in fixed.items():
        raw=read(prepared/name)
        need(blob(raw)==h,"unchanged fixed pin")
        (out/name).write_bytes(raw)
    for name in ["fixture/original.epub","fixture/alias.epub","fixture/expected.json","upstream-pins.json"]:
        raw=read(prepared/name)
        if name=="fixture/original.epub":
            need(hashlib.sha256(raw).hexdigest()=="c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a","original donor")
        (out/name).write_bytes(raw)
        need(read(out/name)==raw,"same fixture bytes")
    for name,raw in sdk_source.items():
        need(read(prepared/"zip-src"/name)==raw,"original upstream unmodified")
        expected=PATCHED if name=="Archive+MemoryFile.swift" else files[name]
        need(blob(read(out/"zip-src"/name))==expected,"generated compile copy pin")
    need(len(list(out.rglob("module.modulemap")))==1,"one official map")
    print("D04 EPUB LINUX COOKIE COMPAT SOURCE VERIFIED")
if __name__=="__main__": main()
