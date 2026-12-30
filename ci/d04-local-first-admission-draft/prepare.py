"""Exact dormant source assembly; only synthetic first-admission receipt."""
import argparse,hashlib,json,subprocess
from pathlib import Path
BASE="d607e78bf9a662d054187e43451618423eb5607f"
RECIPE="8c854b947ab8c341309da3a0a318f39e1aa275e0"
CHECKS="85f29a7b8635fad42c9194b563f3f67581c62145"
def need(ok,label):
    if not ok: raise ValueError(label)
def blob(b): return hashlib.sha1(("blob %d"%len(b)).encode("ascii")+b"\0"+b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();repo=a.repo.resolve(strict=True);out=a.out.resolve()
    need(not a.out.is_symlink() and not out.exists() and not out.is_relative_to(repo),"fresh output")
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=20)
    need(git("rev-parse",BASE+"^{commit}").decode().strip()==BASE,"exact base")
    def get(path,h):
        b=git("show",BASE+":"+path);need(blob(b)==h,"source pin");return b
    here=Path(__file__).resolve().parent
    rb=(here/"recipe.json").read_bytes();fixture=(here/"LocalFirstAdmissionChecks.swift").read_bytes()
    need(blob(rb)==RECIPE and blob(fixture)==CHECKS,"candidate pins");r=json.loads(rb)
    need(r["base"]==BASE,"recipe base")
    st=json.loads(get(r["stage"]["path"],r["stage"]["sha"]))
    need(len(st["edits"])==2 and len(st["parsers"])==3,"fixed proven stage scope")
    out.mkdir(mode=0o700)
    for spec in st["edits"]:
        v=get(spec["path"],spec["input_sha"]);a,z=spec["before"].encode(),spec["after"].encode()
        need(v.count(a)==1,"unique anchor");b=v.replace(a,z,1)
        need(blob(b)==spec["output_sha"] and b.count(z)==1 and b.replace(z,a,1)==v,"exact inverse")
        (out/Path(spec["path"]).name).write_bytes(b)
    for spec in st["parsers"]:(out/Path(spec["path"]).name).write_bytes(get(spec["path"],spec["sha"]))
    spec=r["catalog"];raw=get(spec["path"],spec["input"]);boundary=spec["boundary"].encode()
    need(raw.count(boundary)==1,"exact model boundary");prefix=raw.split(boundary)[0]+b"\n"
    need(blob(prefix)==spec["prefix"],"model prefix")
    b=prefix;inverse=[]
    for old,new in spec["edits"]:
        a,z=old.encode(),new.encode();need(b.count(a)==1,"exact UI-only removal")
        i=b.index(a);b=b[:i]+z+b[i+len(a):];inverse.append((i,a,z))
    need(blob(b)==spec["output"],"model output")
    restore=b
    for i,a,z in reversed(inverse):
        need(restore[i:i+len(z)]==z,"inverse position")
        restore=restore[:i]+a+restore[i+len(z):]
    need(restore==prefix,"exact inverse model")
    (out/"CollectionModel.swift").write_bytes(b)
    spec=r["publication"];v=get(spec["path"],spec["input"]);a,z=spec["before"].encode(),spec["after"].encode()
    need(v.count(a)==1,"unique fixed member addition");b=v.replace(a,z,1)
    need(blob(b)==spec["output"] and b.count(z)==1 and b.replace(z,a,1)==v,"publication inverse")
    (out/"IsolatedNoReplaceFile.swift").write_bytes(b)
    (out/"LocalFirstAdmissionChecks.swift").write_bytes(fixture)
    samples={
        "good.html":'\ufeff<html><body><h1>Alpha</h1><p>literal &amp; plain</p></body></html>\r\n'.encode(),
        "good.csv":'\ufeffName,Value\r\n"e\u0301,x",=1+1\r\n'.encode(),
        "good.json":b'{"n":900719925474099312345,"small":-0.0100e+8000}',
        "malformed.json":bytes([0xc3,0x28]),
    }
    hashes={n:hashlib.sha256(b).hexdigest() for n,b in samples.items()}
    need(len(set(hashes.values()))==4,"fixed distinct originals")
    for n,b in samples.items():(out/n).write_bytes(b)
    (out/"hashes.json").write_text(json.dumps(hashes,sort_keys=True)+"\n")
    (out/"sha256sums").write_text("".join(hashes[n]+"  "+n+"\n" for n in sorted(samples)),encoding="ascii")
    need(len(list(out.glob("*.swift")))==8,"exact compile units")
    print("D04 LOCAL FIRST ADMISSION SOURCE VERIFIED")
if __name__=="__main__":main()
