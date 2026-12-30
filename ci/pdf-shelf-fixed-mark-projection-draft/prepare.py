"""Exact stock/selected PDF record projection source assembly; no PDFKit or App."""
import argparse,hashlib,json,subprocess
from pathlib import Path
BASE="9d9e948107681783d7d17b7dd222bf081674f18a"
RECIPE="01681c14e70ab5497c3233e52f1973cd12d0a39f"
def need(ok,label):
    if not ok:raise ValueError(label)
def blob(b):return hashlib.sha1(("blob %d"%len(b)).encode("ascii")+b"\0"+b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();repo=a.repo.resolve(strict=True);out=a.out.resolve()
    need(not a.out.is_symlink() and not out.exists() and not out.is_relative_to(repo),"fresh output")
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=20)
    need(git("rev-parse",BASE+"^{commit}").decode().strip()==BASE,"exact base")
    def get(path,h):
        b=git("show",BASE+":"+path);need(blob(b)==h,"source pin");return b
    def edited(raw,edits,target):
        b=raw
        for e in edits:
            a,z=e["before"].encode(),e["after"].encode()
            need(b.count(a)==1,"unique forward");b=b.replace(a,z,1)
        need(blob(b)==target,"afterimage")
        restored=b
        for e in reversed(edits):
            a,z=e["before"].encode(),e["after"].encode()
            need(restored.count(z)==1,"unique inverse");restored=restored.replace(z,a,1)
        need(restored==raw,"exact inverse");return b
    here=Path(__file__).resolve().parent
    rb=(here/"recipe.json").read_bytes();need(blob(rb)==RECIPE,"recipe pin");r=json.loads(rb)
    need(r["base"]==BASE and len(r["sources"])==3 and len(r["previous"])==2,"closed scope")
    projection=(here/"PDFShelfMarkProjection.swift").read_bytes()
    fixture=(here/"PDFShelfMarkProjectionChecks.swift").read_bytes()
    need(blob(projection)==r["projection"] and blob(fixture)==r["fixture"],"new source pins")
    for path,h in r["context"].items():get(path,h)
    adapter=r["heldAppleAdapter"];raw=get(adapter["path"],adapter["input"])
    edited(raw,[adapter],adapter["output"]) # verify held Apple source proposal only, do not emit or compile it
    out.mkdir(mode=0o700)
    for path,h in r["sources"].items():(out/Path(path).name).write_bytes(get(path,h))
    for spec in r["previous"]:
        old=json.loads(get(spec["recipe"],spec["sha"]))
        if spec["path"].endswith("IsolatedPDFPairEnvelope.swift"):
            need(old["input"]["sha"]==spec["input"] and old["output_sha"]==spec["output"],"pair selected pin")
            edits=old["edits"]
        else:
            old=old["helper"];need(old["input_sha"]==spec["input"] and old["output_sha"]==spec["output"],"lexical selected pin")
            edits=old["edits"]
        result=edited(get(spec["path"],spec["input"]),edits,spec["output"])
        (out/Path(spec["path"]).name).write_bytes(result)
    (out/"PDFShelfMarkProjection.swift").write_bytes(projection)
    (out/"PDFShelfMarkProjectionChecks.swift").write_bytes(fixture)
    need(len(list(out.glob("*.swift")))==7,"exact units")
    print("PDF SHELF FIXED POSITION MARK SOURCE VERIFIED")
if __name__=="__main__":main()
