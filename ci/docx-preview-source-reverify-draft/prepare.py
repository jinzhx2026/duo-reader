"""Exact prior private preview lease source and two immutable synthetic donor copies."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
BASE="4b0f10cbe5053ab1e9e64aeb88c896b106066dd0"
RECIPE="44e122a0df474beb766a2921dd8911c170664b63"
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
    need(r["base"]==BASE and len(r["source"]["edits"])==5 and len(r["donors"])==2,"closed scope")
    fixture=(here/"WordPreviewSourceReverifyChecks.swift").read_bytes();need(blob(fixture)==r["fixture"],"fixture pin")
    get(r["priorDir"]+"WordPrivatePreviewFixtures.swift",r["priorFixture"])
    spec=r["source"];stock=get(r["priorDir"]+spec["path"],spec["input"])
    b=stock
    for e in spec["edits"]:
        a,z=e["before"].encode(),e["after"].encode()
        need(b.count(a)==1,"unique forward");b=b.replace(a,z,1)
    need(blob(b)==spec["output"],"afterimage")
    restore=b
    for e in reversed(spec["edits"]):
        a,z=e["before"].encode(),e["after"].encode()
        need(restore.count(z)==1,"unique inverse");restore=restore.replace(z,a,1)
    need(restore==stock,"exact inverse")
    with tempfile.TemporaryDirectory(prefix="word-preview-source-prepare.",dir=out.parent) as d:
        tmp=Path(d);script=tmp/"prior.py";script.write_bytes(get(r["priorDir"]+"prepare.py",r["priorPrepare"]))
        generated=tmp/"donors"
        old=subprocess.run(["python3","-I","-B",str(script),str(repo),str(generated)],
                           capture_output=True,timeout=90,check=False)
        need(old.returncode==0 and old.stdout==b"DOCX PRIVATE PREVIEW INPUTS VERIFIED\n" and not old.stderr,"exact prior input preparation")
        out.mkdir(mode=0o700)
        for n in ["stock","corrected","samples"]:(out/n).mkdir(mode=0o700)
        lines=[]
        for h in sorted(r["donors"]):
            name=h+".docx";raw=(generated/name).read_bytes()
            need(hashlib.sha256(raw).hexdigest()==h,"exact immutable donor hash")
            (out/"samples"/name).write_bytes(raw);lines.append(h+"  samples/"+name+"\n")
        need(set(x.name for x in generated.iterdir())=={h+".docx" for h in r["donors"]},"exact two donors")
        (out/"sha256sums").write_text("".join(lines),encoding="ascii")
    (out/"stock"/spec["path"]).write_bytes(stock)
    (out/"corrected"/spec["path"]).write_bytes(b)
    (out/"WordPreviewSourceReverifyChecks.swift").write_bytes(fixture)
    print("DOCX PREVIEW SOURCE REVERIFY INPUTS VERIFIED")
if __name__=="__main__":main()
