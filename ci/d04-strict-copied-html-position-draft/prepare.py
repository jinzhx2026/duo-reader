"""Prepare exact public held stage + HTML parser and synthetic inputs."""
import argparse,hashlib,json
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
    a=p.parse_args();src=a.pinned_public_sources.resolve(strict=True);out=a.fresh_out
    need(not a.pinned_public_sources.is_symlink() and not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(src))
    units={}
    for row in RECIPE["edits"]:
        name=Path(row["path"]).name;raw=bounded(src/name);need(blob(raw)==row["input_sha"])
        steps=[row[k].encode() for k in ("before","prior","rtf","odt","after")]
        hashes=[row[k] for k in ("prior_sha","rtf_sha","odt_sha","output_sha")]
        current=raw
        for old,new,h in zip(steps,steps[1:],hashes):
            need(current.count(old)==1)
            next_bytes=current.replace(old,new,1)
            need(blob(next_bytes)==h and next_bytes.count(new)==1 and next_bytes.replace(new,old,1)==current)
            current=next_bytes
        units[name]=current
    row=RECIPE["parser"];name=Path(row["path"]).name;raw=bounded(src/name)
    need(blob(raw)==row["sha"]);units[name]=raw
    spec=RECIPE["fixture"];raw=bounded(HERE/spec["name"]);need(blob(raw)==spec["sha"]);units[spec["name"]]=raw
    need(len(units)==4)
    alpha=("\ufeff<!DOCTYPE html>\r\n<html><head><title>Ignored</title></head><body>"
           "<h1>Alpha &amp; Beta</h1><p>One  two</p><p>&amp;lt;script&amp;gt;</p></body></html>\r\n").encode("utf-8")
    beta=b"<HTML><BODY><H2>Beta</H2><p>Separate book</p></BODY></HTML>"
    complex_body=b'<html><body><script>literal()</script><img src="https://example.invalid/no-read"/><a href="file:///synthetic-not-read">literal</a><object data="urn:example:inert"/></body></html>'
    samples={
        "alpha.html":alpha,"beta.htm":beta,"alias.htm":alpha,
        "complex.html":complex_body,"malformed.htm":b"<html><body><p>x</div>",
        "invalid.html":bytes([0xc3,0x28]),"empty.htm":"\ufeff \r\n\t".encode("utf-8"),
        "oversize.html":b"x"*((1<<20)+1),
        "other.xml":alpha,"other.txt":alpha,"other.data":beta,"other.md":beta,
    }
    need(alpha.decode("utf-8").encode("utf-8")==alpha and alpha.startswith(b"\xef\xbb\xbf") and alpha.count(b"\r\n")==2)
    need(b"&amp;lt;script&amp;gt;" in alpha and b"One  two" in alpha and b"&amp;" in alpha)
    hashes={k:sha(v) for k,v in samples.items()};need(len(samples)==12 and len(set(hashes.values()))==7)
    files={**units,**samples,"hashes.json":(json.dumps(hashes,sort_keys=True)+"\n").encode()}
    out.mkdir(mode=0o700)
    for name,raw in sorted(files.items()):
        with (out/name).open("xb") as f:f.write(raw)
    (out/"sha256sums").write_text("".join(sha(raw)+"  "+name+"\n" for name,raw in sorted(files.items())),encoding="ascii")
    print("D04 STRICT COPIED HTML POSITION INPUTS VERIFIED")
if __name__=="__main__":main()
