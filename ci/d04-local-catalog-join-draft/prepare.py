"""Reassemble prior actual pinned first-admission source, add cooperating private catalog fixture."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
BASE="83b55b1bbeda9c8a2a360f6356ca0b4cc6c0d25b"
RECIPE="95ee7cf849d2a838e1cd8d3fcedc970f298893fa"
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
    need(r["base"]==BASE and len(r["priorFiles"])==3 and len(r["emitted"])==7,"closed source")
    fixture=(here/"LocalCatalogJoinChecks.swift").read_bytes();runner=(here/"run_fixture.sh").read_bytes()
    need(blob(fixture)==r["fixture"] and blob(runner)==r["runner"],"new fixture pins")
    with tempfile.TemporaryDirectory(prefix="catalog-join-prepare.",dir=out.parent) as d:
        tmp=Path(d);scripts=tmp/"scripts";scripts.mkdir(mode=0o700);generated=tmp/"prior"
        for q,h in r["priorFiles"].items():
            (scripts/q).write_bytes(get(r["priorDir"]+q,h))
        old=subprocess.run(["python3","-I","-B",str(scripts/"prepare.py"),str(repo),str(generated)],
                           capture_output=True,timeout=90,check=False)
        need(old.returncode==0 and old.stdout==b"D04 LOCAL FIRST ADMISSION SOURCE VERIFIED\n" and not old.stderr,"prior exact prepare")
        out.mkdir(mode=0o700)
        for q,h in r["emitted"].items():
            b=(generated/q).read_bytes();need(blob(b)==h,"exact prior generated unit");(out/q).write_bytes(b)
        hashes=json.loads((generated/"hashes.json").read_bytes())
        need(set(hashes)=={"good.csv","good.json","good.html","malformed.json"},"exact source donors")
        lines=[]
        for name,h in sorted(hashes.items()):
            b=(generated/name).read_bytes();need(hashlib.sha256(b).hexdigest()==h,"source SHA")
            (out/name).write_bytes(b);lines.append(h+"  "+name+"\n")
        (out/"hashes.json").write_bytes((generated/"hashes.json").read_bytes())
        sums="".join(lines).encode();need((generated/"sha256sums").read_bytes()==sums,"prior donor checksums")
        (out/"sha256sums").write_bytes(sums)
    spec=r["record"];(out/"IsolatedRecordFile.swift").write_bytes(get(spec["path"],spec["sha"]))
    (out/"LocalCatalogJoinChecks.swift").write_bytes(fixture);(out/"run_fixture.sh").write_bytes(runner)
    need(len(list(out.glob("*.swift")))==9,"exact compile units")
    print("D04 LOCAL CATALOG JOIN SOURCE VERIFIED")
if __name__=="__main__":main()
