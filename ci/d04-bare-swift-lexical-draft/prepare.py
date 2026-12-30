"""Materialize exact held three-unit Swift bare lexical fixture."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
RECIPE="bd6e2dc5c2a9b7a10a5c637c97fa5a1777124dda"
BASE="2114519ca68420e7b4dfa6ed2d6eb7f70b20f961"
WIRE="eacbb3fedbf1e391b91762b83e2560ccee8cca2b"
def need(ok):
    if not ok:raise ValueError("D04 strict Swift wire source HOLD")
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def main():
    need(len(sys.argv)==3)
    repo=Path(sys.argv[1]).resolve(strict=True);out=Path(sys.argv[2]).resolve()
    need(not out.exists() and not out.is_relative_to(repo))
    r=(Path(__file__).resolve().parent/"recipe.json").read_bytes();need(blob(r)==RECIPE)
    r=json.loads(r);need(r["base"]==BASE and r["wire"]["commit"]==WIRE)
    def get(c,path,h):
        b=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"show",c+":"+path],timeout=20)
        need(blob(b)==h);return b
    spec=r["parser"];original=get(BASE,spec["path"],spec["input"])
    boundary=spec["boundary"].encode();need(original.count(boundary)==1)
    prefix=original.split(boundary)[0];need(blob(prefix)==spec["prefix"])
    value=prefix
    for a,b,n in ((spec["commentsBefore"],spec["commentsAfter"],1),
                  (spec["renameBefore"],spec["renameAfter"],spec["renameCount"]),
                  (spec["limitBefore"],spec["limitAfter"],1)):
        a,b=a.encode(),b.encode();need(value.count(a)==n and value.count(b)==0)
        value=value.replace(a,b)
    suffix=spec["suffix"].encode();gate=value+suffix;need(blob(gate)==spec["output"])
    undo=value
    for a,b,n in ((spec["limitBefore"],spec["limitAfter"],1),
                  (spec["renameBefore"],spec["renameAfter"],spec["renameCount"]),
                  (spec["commentsBefore"],spec["commentsAfter"],1)):
        a,b=a.encode(),b.encode();need(undo.count(b)==n);undo=undo.replace(b,a)
    need(undo==prefix)
    wire=r["wire"]
    with tempfile.TemporaryDirectory(prefix="d04-swift-strict-wire.",dir=out.parent) as tmp:
        t=Path(tmp);scripts=t/"scripts";scripts.mkdir(mode=0o700)
        for n,h in (("prepare.py",wire["prepare"]),("BareCollectionWireChecks.swift",wire["fixture"])):
            (scripts/n).write_bytes(get(WIRE,wire["dir"]+n,h))
        generated=t/"prior"
        p=subprocess.run([sys.executable,"-I","-B",str(scripts/"prepare.py"),"prepare",str(repo),str(generated)],capture_output=True,timeout=60)
        need(p.returncode==0 and p.stdout==b"D04_BARE_WIRE_SOURCE_ONLY_OK\n" and not p.stderr)
        model=(generated/"CollectionModel.swift").read_bytes();fixture=(generated/"BareCollectionWireChecks.swift").read_bytes()
        need(blob(model)==wire["model"] and blob(fixture)==wire["fixture"])
        value=fixture;inverse=[]
        for edit in wire["edits"]:
            a,b=edit["before"].encode(),edit["after"].encode();need(value.count(a)==1)
            i=value.index(a);value=value[:i]+b+value[i+len(a):];inverse.append((i,a,b))
        need(len(inverse)==2 and blob(value)==wire["output"])
        restore=value
        for i,a,b in reversed(inverse):
            need(restore[i:i+len(b)]==b);restore=restore[:i]+a+restore[i+len(b):]
        need(restore==fixture)
        out.mkdir(mode=0o700)
        for n,b in (("CollectionModel.swift",model),("StrictBareCollectionJSON.swift",gate),("BareCollectionWireChecks.swift",value)):
            (out/n).write_bytes(b)
    print("D04_SWIFT_BARE_LEXICAL_SOURCE_ONLY_OK")
if __name__=="__main__":main()
