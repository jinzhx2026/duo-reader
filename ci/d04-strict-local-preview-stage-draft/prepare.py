"""Private synthetic stage composition: exact source copies from immutable product only."""
import argparse, hashlib, json, subprocess
from pathlib import Path

BASE="4a910d9e3b7bdf9d5b4b3f39fb60059860f2199e"
RECIPE="124cf63127e9c3ae97257b644cb0562ed9480a7c"
CHECKS="c9afdac8454e348863f94d1e04b9db071d8f79be"
def need(ok,label):
    if not ok: raise ValueError(label)
def blob(b):
    return hashlib.sha1(("blob %d"%len(b)).encode("ascii")+b"\0"+b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();repo=a.repo.resolve(strict=True);out=a.out.resolve()
    need(not a.out.is_symlink() and not out.exists() and not out.is_relative_to(repo),"fresh separate output")
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=20)
    need(git("rev-parse",BASE+"^{commit}").decode().strip()==BASE,"exact base")
    def get(path,h):
        b=git("show",BASE+":"+path);need(blob(b)==h,"source pin");return b
    here=Path(__file__).resolve().parent
    recipe=(here/"recipe.json").read_bytes();fixture=(here/"StrictCopiedLocalPreviewChecks.swift").read_bytes()
    need(blob(recipe)==RECIPE and blob(fixture)==CHECKS,"fixture pins")
    r=json.loads(recipe);need(r["base"]==BASE and len(r["edits"])==2 and len(r["parsers"])==3,"closed source scope")
    out.mkdir(mode=0o700)
    for spec in r["edits"]:
        v=get(spec["path"],spec["input_sha"]);a,z=spec["before"].encode(),spec["after"].encode()
        need(v.count(a)==1,"unique anchor");b=v.replace(a,z,1)
        need(blob(b)==spec["output_sha"] and b.count(z)==1 and b.replace(z,a,1)==v,"exact inverse")
        (out/Path(spec["path"]).name).write_bytes(b)
    for spec in r["parsers"]:
        (out/Path(spec["path"]).name).write_bytes(get(spec["path"],spec["sha"]))
    (out/"StrictCopiedLocalPreviewChecks.swift").write_bytes(fixture)
    samples={
        "good.html":'\ufeff<html><body><h1>Alpha</h1><p>literal &amp; plain</p></body></html>\r\n'.encode(),
        "good.htm":b'<html><body><h2>Beta</h2><p>Other book</p></body></html>',
        "good.csv":'\ufeffName,Value\r\n"e\u0301,x",=1+1\r\n'.encode(),
        "good.tsv":b'Name\tValue\r\n"A\tB"\t@plain\r\n',
        "good.json":b'{"n":900719925474099312345,"small":-0.0100e+8000}',
        "bad.html":b'<html><body><img src="https://example.invalid/no"></body></html>',
        "bad.csv":b'A,B\r\n1\r\n',
        "bad.json":b'{"a":1,"a":2}',
        "malformed.json":bytes([0xc3,0x28]),
        "empty.htm":'\ufeff \r\n\t'.encode(),
        "oversize.tsv":b'x'*((1<<20)+1),
        "other.data":b'{"safe":true}',
    }
    hashes={n:hashlib.sha256(b).hexdigest() for n,b in samples.items()}
    need(len(set(hashes.values()))==len(samples)==12,"distinct fixed originals")
    for n,b in samples.items(): (out/n).write_bytes(b)
    (out/"hashes.json").write_text(json.dumps(hashes,sort_keys=True)+"\n")
    (out/"sha256sums").write_text("".join(hashes[n]+"  "+n+"\n" for n in sorted(samples)),encoding="ascii")
    need(len(list(out.glob("*.swift")))==6,"exact compile units")
    print("D04 STRICT COPIED LOCAL PREVIEW SOURCE VERIFIED")
if __name__=="__main__":main()
