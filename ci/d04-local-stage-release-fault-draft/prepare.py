"""Exact prior actual release afterimages plus two bounded control cuts."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
BASE="dbeafb0cfff0c630eeab492c6be5b0adc9fea609"
RECIPE="5a092accefc94a42815ef6af2d8851bc0ab9655c"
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
    here=Path(__file__).resolve().parent
    rb=(here/"recipe.json").read_bytes();need(blob(rb)==RECIPE,"recipe pin");r=json.loads(rb)
    need(r["base"]==BASE and len(r["priorFiles"])==3 and len(r["priorUnits"])==9 and len(r["amendments"])==2,"closed scope")
    runner=(here/"run_fixture.sh").read_bytes();need(blob(runner)==r["runner"],"runner pin")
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
    with tempfile.TemporaryDirectory(prefix="stage-release-fault-prepare.",dir=out.parent) as d:
        tmp=Path(d);scripts=tmp/"scripts";scripts.mkdir(mode=0o700);generated=tmp/"prior"
        for q,h in r["priorFiles"].items():(scripts/q).write_bytes(get(r["priorDir"]+q,h))
        old=subprocess.run(["python3","-I","-B",str(scripts/"prepare.py"),str(repo),str(generated)],
                           capture_output=True,timeout=200,check=False)
        need(old.returncode==0 and old.stdout==b"D04 LOCAL CATALOG STAGE RELEASE SOURCE VERIFIED\n" and not old.stderr,"exact prior prepare")
        out.mkdir(mode=0o700)
        changes={e["name"]:e for e in r["amendments"]}
        need(set(changes)=={"PendingFixtureStore.swift","LocalCatalogJoinChecks.swift"} and
             len(changes["PendingFixtureStore.swift"]["edits"])==4 and len(changes["LocalCatalogJoinChecks.swift"]["edits"])==7,"exact cut scope")
        for q,h in r["priorUnits"].items():
            b=(generated/q).read_bytes();need(blob(b)==h,"prior unit")
            if q in changes:
                e=changes[q];need(e["input"]==h,"exact input");b=edited(b,e["edits"],e["output"])
            (out/q).write_bytes(b)
        hashes=json.loads((generated/"hashes.json").read_bytes())
        need(set(hashes)=={"good.csv","good.json","good.html","malformed.json"},"fixed donor scope")
        lines=[]
        for name,h in sorted(hashes.items()):
            b=(generated/name).read_bytes();need(hashlib.sha256(b).hexdigest()==h,"donor SHA")
            (out/name).write_bytes(b);lines.append(h+"  "+name+"\n")
        sums="".join(lines).encode();need((generated/"sha256sums").read_bytes()==sums,"prior SHA receipt")
        (out/"hashes.json").write_bytes((generated/"hashes.json").read_bytes())
        (out/"sha256sums").write_bytes(sums)
    (out/"run_fixture.sh").write_bytes(runner)
    need(len(list(out.glob("*.swift")))==9,"exact units")
    print("D04 LOCAL STAGE RELEASE FAULTS SOURCE VERIFIED")
if __name__=="__main__":main()
