"""Assemble only exact public source-pinned ODT synthetic fixture. No network or App."""
import argparse,hashlib,importlib.util,json,io,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
RECIPE=json.loads((HERE/"recipe.json").read_text())
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x):
    if not x:raise ValueError("PIN OR FIXTURE HOLD")
def bounded(p):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=200_000)
    return p.read_bytes()
def main():
    p=argparse.ArgumentParser();p.add_argument("pinned_public_sources",type=Path);p.add_argument("fresh_out",type=Path)
    arg=p.parse_args();src=arg.pinned_public_sources.resolve(strict=True);out=arg.fresh_out
    need(not arg.pinned_public_sources.is_symlink() and not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(src))
    units={}
    for row in RECIPE["edits"]:
        name=Path(row["path"]).name;raw=bounded(src/name)
        need(blob(raw)==row["input_sha"])
        before,prior,rtf,after=(row[k].encode() for k in ("before","prior","rtf","after"))
        need(raw.count(before)==1)
        old=raw.replace(before,prior,1)
        need(blob(old)==row["prior_sha"] and old.count(prior)==1 and old.replace(prior,before,1)==raw)
        r=old.replace(prior,rtf,1)
        need(blob(r)==row["rtf_sha"] and r.count(rtf)==1 and r.replace(rtf,prior,1)==old)
        new=r.replace(rtf,after,1)
        need(blob(new)==row["output_sha"] and new.replace(after,rtf,1)==r)
        units[name]=new
    for row,path in [(RECIPE["parser"],src/Path(RECIPE["parser"]["path"]).name),(RECIPE["fixture"],HERE/RECIPE["fixture"]["name"])]:
        raw=bounded(path);need(blob(raw)==row["sha"]);units[path.name]=raw
    need(len(units)==4)
    # Exact audited old deterministic synthetic builder, not its CLI or any native process.
    builder=src/"ODTFixtureBuilder.py";raw=bounded(builder)
    need(blob(raw)==RECIPE["builder"]["sha"])
    spec=importlib.util.spec_from_file_location("odt_fixture_builder",builder)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    cases=m.fixtures();need(len(cases)==32)
    selected=["plain","deflated","reordered","extra-script","encrypted","crc","manifest-media",
              "manifest-duplicate","foreign-namespace","link","xml-cap"]
    samples={k+".odt":cases[k] for k in selected}
    samples["renamed.odt"]=b"PK not a complete or recognized ODT package"
    samples["oversize.odt"]=b"x"*((8<<20)+1)
    # Same raw recognized package deliberately given generic suffix, which must reject.
    samples["other.zip"]=samples["plain.odt"]
    samples["other.data"]=samples["deflated.odt"]
    need(len(samples)==15)
    need(blob(samples["plain.odt"])=="23a417399c949207b8dc1cc416d95194a9b54ac6")
    need(blob(samples["deflated.odt"])=="37b7192831edc68491ac836d63f08b4bcb3d856c")
    for name in ["plain.odt","deflated.odt"]:
        with zipfile.ZipFile(io.BytesIO(samples[name])) as z:
            need(z.namelist()==["mimetype","content.xml","META-INF/manifest.xml"] and z.testzip() is None)
            need(z.read("mimetype")==b"application/vnd.oasis.opendocument.text" and z.getinfo("mimetype").compress_type==0)
            need(z.getinfo("content.xml").compress_type==(8 if name=="deflated.odt" else 0))
    hashes={k:sha(v) for k,v in samples.items()}
    need(len(set(hashes.values()))==13)
    files={**units,**samples,"hashes.json":(json.dumps(hashes,sort_keys=True)+"\n").encode()}
    out.mkdir(mode=0o700)
    for name,raw in sorted(files.items()):
        with (out/name).open("xb") as f:f.write(raw)
    (out/"sha256sums").write_text("".join(sha(raw)+"  "+name+"\n" for name,raw in sorted(files.items())),encoding="ascii")
    print("D04 STRICT COPIED ODT INPUTS VERIFIED")
if __name__=="__main__":main()
