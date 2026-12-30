"""Assemble only exact public source-pinned FB2 synthetic fixture. No network or App."""
import argparse,hashlib,importlib.util,json,xml.etree.ElementTree as ET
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
        before,prior,rtf,odt,after=(row[k].encode() for k in ("before","prior","rtf","odt","after"))
        need(raw.count(before)==1)
        old=raw.replace(before,prior,1)
        need(blob(old)==row["prior_sha"] and old.count(prior)==1 and old.replace(prior,before,1)==raw)
        r=old.replace(prior,rtf,1)
        need(blob(r)==row["rtf_sha"] and r.count(rtf)==1 and r.replace(rtf,prior,1)==old)
        old_odt=r.replace(rtf,odt,1)
        need(blob(old_odt)==row["odt_sha"] and old_odt.count(odt)==1 and old_odt.replace(odt,rtf,1)==r)
        new=old_odt.replace(odt,after,1)
        need(blob(new)==row["output_sha"] and new.replace(after,odt,1)==old_odt)
        units[name]=new
    for row,path in [(RECIPE["parser"],src/Path(RECIPE["parser"]["path"]).name),(RECIPE["fixture"],HERE/RECIPE["fixture"]["name"])]:
        raw=bounded(path);need(blob(raw)==row["sha"]);units[path.name]=raw
    need(len(units)==4)
    # Exact audited old deterministic synthetic builder, not its CLI or any native process.
    builder=src/"FB2FixtureBuilder.py";raw=bounded(builder)
    need(blob(raw)==RECIPE["builder"]["sha"])
    spec=importlib.util.spec_from_file_location("fb2_fixture_builder",builder)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    cases=m.fixtures();need(len(cases)==36)
    selected=["nested","simple","wrong-root","wrong-ns","nested-rebind","link","image",
              "binary","dtd","custom-entity","numeric-entity","invalid-utf8","mixed-section","extra-metadata-url"]
    samples={k+".fb2":cases[k] for k in selected}
    samples["renamed.fb2"]=b'<?xml version="1.0" encoding="UTF-8"?><note><p>Not FictionBook</p></note>'
    samples["oversize.fb2"]=cases["package-cap"]
    # Deliberate same exact payload, now forbidden generic suffix.
    samples["other.xml"]=samples["nested.fb2"]
    samples["other.zip"]=samples["nested.fb2"]
    samples["other.data"]=samples["simple.fb2"]
    need(len(samples)==19)
    need(blob(samples["nested.fb2"])=="a51d1a6f987586a2c7a711b859ac1f0d6c36e68c")
    need(blob(samples["simple.fb2"])=="cc0a78f3a188ffd3319e068cf2ffab2a5ed2dc71")
    ns="{http://www.gribuser.ru/xml/fictionbook/2.0}"
    for name,count in [("nested.fb2",8),("simple.fb2",2)]:
        raw=samples[name];need(raw.decode("utf-8").encode("utf-8")==raw)
        root=ET.fromstring(raw)
        need(root.tag==ns+"FictionBook" and [e.tag for e in root]==[ns+"description",ns+"body"])
        body=root.find(ns+"body")
        need(sum(1 for e in body.iter() if e.tag in {ns+"p",ns+"subtitle",ns+"empty-line"})==count)
    hashes={k:sha(v) for k,v in samples.items()}
    need(len(set(hashes.values()))==16)
    files={**units,**samples,"hashes.json":(json.dumps(hashes,sort_keys=True)+"\n").encode()}
    out.mkdir(mode=0o700)
    for name,raw in sorted(files.items()):
        with (out/name).open("xb") as f:f.write(raw)
    (out/"sha256sums").write_text("".join(sha(raw)+"  "+name+"\n" for name,raw in sorted(files.items())),encoding="ascii")
    print("D04 STRICT COPIED FB2 INPUTS VERIFIED")
if __name__=="__main__":main()
