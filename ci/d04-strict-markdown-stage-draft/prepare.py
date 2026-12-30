"""Dormant exact Markdown capture/stage/preview composition; no product activation."""
import argparse, hashlib, json, subprocess
from pathlib import Path

BASE="fe24ffc3f6af297906955b5c68dc6634c41360f9"
RECIPE="8ed7628111026019f169507f1b29e63102c693c1"
FIXTURE="f10eb03aabfed0c5d84d7dec6cd49188a70162bc"
SCOPE_EXTRACT="a454374b61ce336a62060429b7eff6518e8be6da"
CONTEXT={
    "DuoReader/PersonalShelf.swift":"ad378abbd5e015fba5a144a9e52a29a7a9bcb516",
    "DuoReader/LibraryView.swift":"73ee907b5a7f391022f3b0da3a3c312057e6f882",
    "DuoReader/CollectionStore.swift":"523db497f38d35e92b6376ee8553f51204928efb",
    "Config/Inbox.swift":"0e6f368320920423655ba791a42f6beeea5a2253",
    "DuoReader/ImportedBook.swift":"e757f01a711ec3d12bb3e1ad4411a9ee1a22af7d",
    "ci/markdown-files-reader-handoff-draft/FILES_CARRIER_FEFF.review.diff":"7a5b5b44e1145efe8bbcd0b18155f5b7c8e54f44",
}
# Carrier pin derived separately from exact Git revision; no App source emitted.
def need(ok,label):
    if not ok: raise ValueError(label)
def blob(b):
    return hashlib.sha1(("blob %d"%len(b)).encode("ascii")+b"\0"+b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();repo=a.repo.resolve(strict=True);out=a.out.resolve()
    need(not a.out.is_symlink() and not out.exists() and not out.is_relative_to(repo),"fresh separate output")
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=20)
    need(git("rev-parse",BASE+"^{commit}").decode().strip()==BASE,"exact immutable base")
    def get(path,h):
        b=git("show",BASE+":"+path);need(blob(b)==h,"source pin");return b
    for path,h in CONTEXT.items(): get(path,h)
    here=Path(__file__).resolve().parent
    recipe=(here/"recipe.json").read_bytes();fixture=(here/"StrictCopiedMarkdownChecks.swift").read_bytes()
    need(blob(recipe)==RECIPE and blob(fixture)==FIXTURE,"exact new fixture")
    r=json.loads(recipe)
    out.mkdir(mode=0o700)
    for spec in r["edits"]:
        original=get(spec["path"],spec["input_sha"]);b=original
        need(len(spec["edits"])==1,"one narrow explicit format edit")
        for e in spec["edits"]:
            a,z=e["before"].encode(),e["after"].encode()
            need(b.count(a)==1,"unique forward")
            b=b.replace(a,z,1)
        need(blob(b)==spec["output_sha"] and b.count(z)==1 and b.replace(z,a,1)==original,"exact inverse")
        (out/Path(spec["path"]).name).write_bytes(b)
    for key in ["parser","mode"]:
        spec=r[key];b=get(spec["path"],spec["sha"])
        (out/Path(spec["path"]).name).write_bytes(b)
    spec=r["archiveScope"]
    b=get(spec["path"],spec["sha"])
    marker=b'\nlet id = String(repeating: "a", count: 64)\n'
    need(b.count(marker)==1,"unique actual D10 test boundary")
    extracted=b.split(marker)[0]+b"\n"
    need(blob(extracted)==SCOPE_EXTRACT,"unchanged actual D10 scope function")
    (out/"ArchiveScopeReview.swift").write_bytes(extracted)
    (out/"StrictCopiedMarkdownChecks.swift").write_bytes(fixture)
    samples={
        "alpha.md":"\ufeff# Alpha\r\n[link](https://example.invalid/a)\r\n![image](https://example.invalid/b)\r\n<script>literal()</script>\r\n```\r\n## fenced\r\n```\r\n".encode(),
        "beta.md":"# Beta\r\nTwo separate books.\r\n".encode(),
        "malformed.md":bytes([0xc3,0x28]),
        "feff.md":"\ufeff \r\n\t".encode(),
        "lines.md":b"line\n"*20000,
        "oversize.md":b"x"*((1<<20)+1),
        "other.html":b"<html><body>Literal only.</body></html>",
    }
    need(len(samples["lines.md"])<=1<<20,"adaptive only cap")
    for name,b in samples.items(): (out/name).write_bytes(b)
    hashes={name:hashlib.sha256(b).hexdigest() for name,b in samples.items()}
    need(hashes["alpha.md"]!=hashes["beta.md"],"distinct synthetic digest")
    (out/"hashes.json").write_text(json.dumps(hashes,sort_keys=True)+"\n")
    need(len(list(out.glob("*.swift")))==6,"exact compile units")
    print("D04 STRICT COPIED MARKDOWN SOURCE VERIFIED")
if __name__=="__main__": main()
