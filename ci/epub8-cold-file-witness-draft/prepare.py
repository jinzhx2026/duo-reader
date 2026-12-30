"""Prepare separate private file witness, never access UserDefaults or live data."""
import argparse, hashlib, json, re, stat, subprocess
from pathlib import Path

QUALIFY_COMMIT="56df3eb195429f0660e226e63e191d5e6e1809e3"
QUALIFY_PATH="ci/epub8-cold-stock-record-draft/MODE_CONSTANT_QUALIFICATION.review.json"
QUALIFY_PIN="0d885c4d40f89463ba0f1e65e8cb355c344f233a"
HELPER_COMMIT="d47c8fd55d278680c34cc37ed590ad9e1f20786b"
HELPER_PATH="ci/e02-bundled-file-process-receipt-draft/IsolatedRecordFile.swift"
HELPER_PIN="4baee7a7f29efee4e31ff955d580f441688fb272"
RECIPE_PIN="4da53ab1abde6ad32c5efdeb8da2f00382b146d0"
def need(ok,label):
    if not ok: raise ValueError(label)
def blob(raw):
    return hashlib.sha1(("blob %d"%len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
def read(path,cap=128<<20):
    s=path.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=cap,"regular input")
    b=path.read_bytes()
    t=path.lstat()
    need(len(b)==s.st_size and (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==
         (t.st_dev,t.st_ino,t.st_mode,t.st_size,t.st_mtime_ns,t.st_ctime_ns),"stable private input")
    return b
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("repo",type=Path);cli.add_argument("cold",type=Path);cli.add_argument("out",type=Path)
    a=cli.parse_args()
    repo=a.repo.resolve(strict=True);cold=a.cold.resolve(strict=True);out=a.out.resolve()
    need(not a.cold.is_symlink() and not a.out.is_symlink() and cold.is_dir() and
         not out.exists() and not out.is_relative_to(repo) and not out.is_relative_to(cold),"fresh output")
    def get(commit,path,h):
        b=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"show",commit+":"+path],timeout=20)
        need(blob(b)==h,"historical pin")
        return b
    qualifier=json.loads(get(QUALIFY_COMMIT,QUALIFY_PATH,QUALIFY_PIN))
    helper=get(HELPER_COMMIT,HELPER_PATH,HELPER_PIN)
    recipe=read(Path(__file__).resolve().parent/"file-witness.recipe.json",1<<20)
    need(blob(recipe)==RECIPE_PIN,"file witness recipe")
    def apply(raw,r):
        need(blob(raw)==r["input_sha"],"patch input")
        original=raw
        for e in r["edits"]:
            a,b=e["before"].encode(),e["after"].encode()
            need(a and b and raw.count(a)==1,"unique patch")
            raw=raw.replace(a,b,1)
        need(blob(raw)==r["output_sha"],"patch output")
        inv=raw
        for e in reversed(r["edits"]):
            a,b=e["before"].encode(),e["after"].encode()
            need(inv.count(b)==1,"unique inverse")
            inv=inv.replace(b,a,1)
        need(inv==original,"exact inverse")
        return raw
    old=read(cold/"fixture"/"EPUB8ColdSourceChecks.swift",1<<20)
    qualified=apply(old,qualifier)
    need(blob(qualified)=="e17cbefa52ad75bf012e80fbf509aec3db8ed174","qualified source")
    candidate=apply(qualified,json.loads(recipe))
    need(blob(candidate)=="b3b270e66c109dce24de185122f5ac2ce26f3558","file witness source")
    need(b"UserDefaults(" not in candidate and b".synchronize(" not in candidate,"no preferences fallback")
    fixed={"cz/module.modulemap":"9d402b04ab8921326d38cfab5d6040f4647f37da","cz/shim.h":"a04f44214b4cd2d636a420cab6e6eff8fd351dfd",
           "fixture/ImportedBook.swift":"d507359309a1380a74a2ac244c5ed5dab5062a0d","fixture/StrictCopiedSourceRead.swift":"4b7c1c51349b8e8020d0239fe79896d91d2b3807",
           "fixture/PendingFixtureStore.swift":"953c8c590c119844386b3a09257f40c61e3d8d7a","fixture/ReadingRecord.swift":"fd912b6e91bb853492c786a1d42407eb2593cd69",
           "fixture/ReadingWindow.swift":"df8464470469fd4fa812c326450d657ce5c6f25c","fixture/ReaderLayout.swift":"4672ad29ff316274d0978520928bb2db875239a4",
           "fixture/CollectionSourceIdentity.swift":"43e9d25f6b924e45044142f4151b45da14bc4236","ZIPFoundation-LICENSE":"c75242b003e8e95076eb5a80a2151e3b3a891d17"}
    need({p.name for p in cold.iterdir()}=={"zip-src","cz","fixture","ZIPFoundation-LICENSE"},"prior exact output")
    for sub in ["zip-src","cz","fixture"]:
        d=cold/sub
        need(d.is_dir() and not d.is_symlink(),"flat source directory")
    need({p.name for p in (cold/"fixture").iterdir()}=={Path(p).name for p in fixed if p.startswith("fixture/")}|{"EPUB8ColdSourceChecks.swift","original.epub","expected.json"},"prior fixture scope")
    need({p.name for p in (cold/"cz").iterdir()}=={"module.modulemap","shim.h"},"official map scope")
    names={p.name for p in (cold/"zip-src").iterdir()}
    need(10<=len(names)<=64 and all(re.fullmatch(r"[A-Za-z0-9_+.-]+\.swift",n) for n in names),"prior exact flat dependency scope")
    out.mkdir(mode=0o700)
    for sub in ["zip-src","cz","fixture"]: (out/sub).mkdir(mode=0o700)
    for name in sorted(names):
        b=read(cold/"zip-src"/name,1<<20)
        if name=="Archive+MemoryFile.swift": need(blob(b)=="b0d7387bafd7caaead1e26186f9ac245eb3138c7","actual compatible source")
        (out/"zip-src"/name).write_bytes(b)
        need(read(out/"zip-src"/name)==b,"unchanged dependency")
    for name,h in fixed.items():
        b=read(cold/name);need(blob(b)==h,"fixed input")
        (out/name).write_bytes(b)
    for name in ["fixture/original.epub","fixture/expected.json"]:
        b=read(cold/name)
        if name.endswith(".epub"):
            need(len(b)==5481 and hashlib.sha256(b).hexdigest()=="c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a","same donor")
        (out/name).write_bytes(b)
    (out/"fixture"/"EPUB8ColdFileWitnessChecks.swift").write_bytes(candidate)
    (out/"fixture"/"IsolatedRecordFile.swift").write_bytes(helper)
    need(read(cold/"fixture"/"EPUB8ColdSourceChecks.swift")==old,"original stock fixture untouched")
    need(len(list(out.rglob("module.modulemap")))==1 and len(list((out/"fixture").glob("*.swift")))==9,"exact nine compile units")
    print("D04 EPUB8 COLD FILE WITNESS SOURCE VERIFIED")
if __name__=="__main__": main()
