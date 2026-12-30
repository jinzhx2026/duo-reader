#!/usr/bin/env python3
"""Read-only exact donor and isolated selector mapping; do not activate a runner."""
import ast,hashlib,json,subprocess,sys
from pathlib import Path

def need(v,msg):
    if not v: raise ValueError(msg)
def blob(b):
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def verify(root,ref):
    r=json.loads(Path(__file__).with_name("recipe.json").read_bytes())
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args],timeout=10)
    need(git("rev-parse",ref+"^{commit}").decode().strip()==ref,"fixed commit")
    raw={}
    for p,h in r["pins"].items():
        q=ref+":"+p
        need(git("rev-parse",q).decode().strip()==h,"pin "+p)
        need(git("cat-file","-t",h).strip()==b"blob","blob "+p)
        raw[p]=git("show",q)
        need(blob(raw[p])==h,"bytes "+p)
    outputs={}
    for item in r["edits"]:
        before=raw[item["path"]]
        need(blob(before)==item["input_sha"],"input")
        after=before
        for e in item["edits"]:
            a,z=e["before"].encode(),e["after"].encode()
            need(after.count(a)==1,"unique forward")
            after=after.replace(a,z,1)
        need(blob(after)==item["output_sha"],"output")
        reversed_bytes=after
        for e in reversed(item["edits"]):
            a,z=e["before"].encode(),e["after"].encode()
            need(reversed_bytes.count(z)==1,"unique inverse")
            reversed_bytes=reversed_bytes.replace(z,a,1)
        need(reversed_bytes==before,"inverse")
        outputs[item["path"]]=after
    # Execute only exact hash-verified selector function, never recorder/main.
    def selector(b):
        tree=ast.parse(b)
        functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="selected_clips"]
        need(len(functions)==1,"unique function")
        selected=ast.Module(body=functions,type_ignores=[])
        env={"require":need,"NAMES":("01-enter","02-book","03-turn76")}
        exec(compile(selected,"<selector-only>","exec"),env)
        return env["selected_clips"]
    p="ci/record_shelf76.py"
    old,new=selector(raw[p]),selector(outputs[p])
    pre="-only-testing:DuoReaderUITests/ShelfAtlasTests/"
    names=["testShelfInnerFirstOpen","testShelfNaturalOpen","testShelfPaperLandings","testShelfPaperStack",
           "testShelfInnerAtlasPage2","testShelfHalfFoldPage2","testShelfFoldPage2","testShelfUnfoldPage2",
           "testShelfRibbonCloseup","testShelfRibbonMaterialAudit","testShelfReopenPage2","testShelfColdReopenPage2","testShelfTurn76"]
    for name in names: need(old([pre+name])==new([pre+name]),"old selector changed")
    chosen=pre+"testShelfRibbonClosedRoundTrip"
    need(new([chosen])==tuple(r["clips"]),"new three clip order")
    for args in ([],[pre+"testShelfFake"],[chosen,chosen],[chosen,pre+names[0]]):
        try: new(args)
        except ValueError: pass
        else: raise ValueError("ambiguous selector")
    print("RIBBON_NATIVE_DONOR_SOURCE_ONLY_OK pins=13 edits=12 old_selectors=13 rejected=4 NATIVE=NOT_RUN")
if __name__=="__main__":
    if len(sys.argv)!=3: raise SystemExit("usage: verify.py REPO FULL_COMMIT")
    verify(Path(sys.argv[1]).resolve(),sys.argv[2])
