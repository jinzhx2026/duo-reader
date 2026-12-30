"""Emit exact dormant App afterimages in fresh separate output, never activate them."""
import argparse,hashlib,json,subprocess
from pathlib import Path
BASE="83b55b1bbeda9c8a2a360f6356ca0b4cc6c0d25b"
RECIPE="95abdb349ed5e8dafe72379a12dbf5200c146e9e"
def need(ok,label):
    if not ok:raise ValueError(label)
def blob(b):return hashlib.sha1(("blob %d"%len(b)).encode("ascii")+b"\0"+b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();repo=a.repo.resolve(strict=True);out=a.out.resolve()
    need(not a.out.is_symlink() and not out.exists() and not out.is_relative_to(repo),"fresh output")
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=20)
    need(git("rev-parse",BASE+"^{commit}").decode().strip()==BASE,"exact immutable base")
    def get(path,h):
        b=git("show",BASE+":"+path);need(blob(b)==h,"source pin");return b
    rb=(Path(__file__).resolve().parent/"recipe.json").read_bytes()
    need(blob(rb)==RECIPE,"recipe pin");r=json.loads(rb);need(r["base"]==BASE,"recipe base")
    def edit(b,s):
        a,z=s["before"].encode(),s["after"].encode()
        need(b.count(a)==1,"unique anchor");n=b.replace(a,z,1)
        need(n.count(z)==1 and n.replace(z,a,1)==b,"exact inverse")
        return n
    for key in ["library","shared","project","share"]:
        spec=r[key];b=get(spec["path"],spec["unchanged"])
        for a in spec.get("anchors",[]):need(b.count(a.encode())==1,"unchanged Library seam")
    spec=r["personal"];original=get(spec["path"],spec["input"])
    prior=json.loads(get("ci/d04-strict-admission-rejection-draft/STRICT_UIKIT_ADAPTER.review.json",spec["priorRecipe"]))
    need(len(prior["edits"])==1,"prior exact dormant adapter")
    b=edit(original,prior["edits"][0]);need(blob(b)==spec["priorOutput"],"prior afterimage")
    b=edit(b,spec["edit"]);need(blob(b)==spec["output"],"new afterimage")
    spec2=r["catalog"];stock=get(spec2["path"],spec2["input"])
    c=edit(stock,spec2["edit"]);need(blob(c)==spec2["output"],"store afterimage")
    out.mkdir(mode=0o700)
    (out/"PersonalShelf.swift").write_bytes(b);(out/"CollectionStore.swift").write_bytes(c)
    for path,sha in r["parsers"]:
        (out/Path(path).name).write_bytes(get(path,sha))
    need(len(list(out.glob("*.swift")))==6,"exact six review files")
    print("HELD LOCAL APP AFTERIMAGES ONLY VERIFIED")
if __name__=="__main__":main()
