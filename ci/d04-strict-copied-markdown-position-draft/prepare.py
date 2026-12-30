"""Prepare exact public held stage + Markdown parser/mode and synthetic inputs."""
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
    for row in (RECIPE["parser"],RECIPE["mode"]):
        name=Path(row["path"]).name;raw=bounded(src/name);need(blob(raw)==row["sha"]);units[name]=raw
    spec=RECIPE["fixture"];raw=bounded(HERE/spec["name"]);need(blob(raw)==spec["sha"]);units[spec["name"]]=raw
    need(len(units)==5)
    # Exact dormant text diff is inspected only, not applied/executed.
    spec=RECIPE["carrier"];carrier=bounded(src/Path(spec["path"]).name);need(blob(carrier)==spec["sha"])
    receive=b"if !legacy.isEmpty { receive(legacy) }"
    reject=b"guard markdown.count == 1, legacy.isEmpty"
    need(carrier.count(receive)==carrier.count(reject)==1 and carrier.index(receive)<carrier.index(reject))
    alpha="\ufeff# Alpha\r\n"+"e\u0301 👩‍🚀\r\n"+"[link](https://example.invalid/a)\r\n![image](https://example.invalid/b)\r\n<script>literal()</script>\r\n"+chr(96)*3+"\r\n## fenced\r\n"+chr(96)*3+"\r\n"
    beta="# Beta\r\nSeparate book.\r\n"
    samples={
        "alpha.md":alpha.encode("utf-8"),"beta.md":beta.encode("utf-8"),
        "malformed.md":bytes([0xc3,0x28]),"nul.md":b"bad\0text",
        "feff.md":"\ufeff \r\n\t".encode("utf-8"),
        "lines.md":b"line\n"*20000,"oversize.md":b"x"*((1<<20)+1),
        "other.txt":alpha.encode("utf-8"),"other.markdown":alpha.encode("utf-8"),
        "other.html":beta.encode("utf-8"),"other.data":beta.encode("utf-8"),
    }
    need(samples["alpha.md"].decode("utf-8").encode("utf-8")==samples["alpha.md"])
    need(samples["alpha.md"].startswith(b"\xef\xbb\xbf") and samples["alpha.md"].count(b"\r\n")==8)
    need(len(samples["lines.md"])<=1<<20 and samples["lines.md"].count(b"\n")==20_000)
    hashes={k:sha(v) for k,v in samples.items()};need(len(samples)==11 and len(set(hashes.values()))==7)
    files={**units,**samples,"hashes.json":(json.dumps(hashes,sort_keys=True)+"\n").encode()}
    out.mkdir(mode=0o700)
    for name,raw in sorted(files.items()):
        with (out/name).open("xb") as f:f.write(raw)
    (out/"sha256sums").write_text("".join(sha(raw)+"  "+name+"\n" for name,raw in sorted(files.items())),encoding="ascii")
    print("D04 STRICT COPIED MARKDOWN POSITION INPUTS VERIFIED")
if __name__=="__main__":main()
