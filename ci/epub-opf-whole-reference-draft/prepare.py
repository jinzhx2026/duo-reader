"""Build detached actual FoundationXML OPF whole-reference fixture, not App/ZIP parser."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
from zipfile import ZipFile
BASE="170069296c06856d6ff8da4cf916c37d3ee4bc4c"
RECIPE="32e50ed75429989c6de1da991573ea1d3b107686"
def need(ok,label):
    if not ok:raise ValueError(label)
def blob(b):return hashlib.sha1(("blob %d"%len(b)).encode("ascii")+b"\0"+b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();repo=a.repo.resolve(strict=True);out=a.out.resolve()
    need(not a.out.is_symlink() and not out.exists() and not out.is_relative_to(repo),"fresh output")
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=20)
    need(git("rev-parse",BASE+"^{commit}").decode().strip()==BASE,"base")
    def get(path,h):
        b=git("show",BASE+":"+path);need(blob(b)==h,"source pin");return b
    def edited(v,edits,expected):
        b=v
        for e in edits:
            a,z=e["before"].encode(),e["after"].encode()
            need(b.count(a)==1,"unique forward");b=b.replace(a,z,1)
        need(blob(b)==expected,"afterimage")
        restore=b
        for e in reversed(edits):
            a,z=e["before"].encode(),e["after"].encode()
            need(restore.count(z)==1,"unique inverse");restore=restore.replace(z,a,1)
        need(restore==v,"exact inverse")
        return b
    here=Path(__file__).resolve().parent
    rb=(here/"recipe.json").read_bytes();need(blob(rb)==RECIPE,"recipe pin");r=json.loads(rb)
    need(r["base"]==BASE and len(r["prior"])==4 and len(r["edits"])==4,"closed scope")
    fixture=(here/"OPFWholeReferenceChecks.swift").read_bytes();need(blob(fixture)==r["fixture"],"fixture pin")
    get(r["peer"]["path"],r["peer"]["sha"])
    b=get(r["path"],r["stock"])
    for spec in r["prior"]:
        previous=json.loads(get(spec["path"],spec["sha"]))
        need(blob(b)==previous["input_sha"],"prior exact preimage")
        b=edited(b,previous["edits"],previous["output_sha"])
    need(blob(b)==r["input"],"current preimage");b=edited(b,r["edits"],r["output"])
    e=r["extraction"];a,z=e["start"].encode(),e["end"].encode()
    need(b.count(a)==1 and b.count(z)==1 and b.index(a)<b.index(z),"exact extraction")
    raw=b[b.index(a):b.index(z)];need(blob(raw)==e["raw"],"extracted pin")
    cls=b"private final class BookXML: NSObject, XMLParserDelegate {"
    need(raw.count(cls)==1,"fixture class")
    generated=b"import Foundation\n#if os(Linux)\nimport FoundationXML\n#endif\n\n"+raw.replace(cls,b"final class CandidateBookXML: NSObject, XMLParserDelegate {",1)
    need(blob(generated)==e["generated"],"generated pin")
    build=r["builder"]
    with tempfile.TemporaryDirectory(prefix="opf-original-prepare.",dir=out.parent) as d:
        temporary=Path(d);builder=temporary/"builder.py";builder.write_bytes(get(build["path"],build["sha"]))
        target=temporary/"PocketOrbit.epub"
        result=subprocess.run(["python3","-I","-B",str(builder),str(target)],capture_output=True,timeout=20,check=False)
        raw=target.read_bytes()
        need(result.returncode==0 and not result.stderr and len(raw)==build["bytes"] and hashlib.sha256(raw).hexdigest()==build["sha256"],"exact immutable donor")
        out.mkdir(mode=0o700)
        samples={"PocketOrbit.epub":raw}
        with ZipFile(target) as zf:
            names=["mimetype","META-INF/container.xml","OPS/book.opf","OPS/b.xhtml","OPS/nav.xhtml","OPS/a.xhtml"]
            need(zf.namelist()==names and zf.testzip() is None,"exact synthetic entry order and CRC")
            for n in ["book.opf","a.xhtml","b.xhtml","nav.xhtml"]:
                samples[n]=zf.read("OPS/"+n)
        for n,raw in samples.items():(out/n).write_bytes(raw)
        (out/"sha256sums").write_text("".join(hashlib.sha256(samples[n]).hexdigest()+"  "+n+"\n" for n in sorted(samples)),encoding="ascii")
    (out/"CandidateBookXML.swift").write_bytes(generated)
    (out/"OPFWholeReferenceChecks.swift").write_bytes(fixture)
    print("DUO OPF WHOLE REFERENCES SOURCE VERIFIED")
if __name__=="__main__":main()
