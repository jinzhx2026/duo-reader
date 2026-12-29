#!/usr/bin/env python3
"""Source-only exact replay. No writes, App or compiler."""
import hashlib,json,sys,pathlib
R=json.loads(pathlib.Path(__file__).with_name("recipe.json").read_bytes())
def require(ok,why):
    if not ok: raise ValueError(why)
def blob(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def apply(s,edits,reverse=False):
    for x in reversed(edits) if reverse else edits:
        a,b=(x["after"],x["before"]) if reverse else (x["before"],x["after"])
        require(a and s.count(a)==1,"nonunique anchor "+a[:100])
        s=s.replace(a,b,1)
    return s
stock,pre=map(pathlib.Path,sys.argv[1:3])
for path,h in R["prior_pins"].items():
    require(blob((stock/path).read_bytes().decode("utf-8","strict"))==h,"prior pin "+path)
out={}
for f in R["files"]:
    s=(pre/f["path"]).read_bytes().decode("utf-8","strict")
    require(blob(s)==f["input_sha"],"preimage "+f["path"])
    t=apply(s,f["edits"])
    require(blob(t)==f["output_sha"] and apply(t,f["edits"],True)==s,"post/inverse "+f["path"])
    out[f["path"]]=t
require(blob((pre/"DuoReader/PassageIndex.swift").read_bytes().decode("utf-8","strict"))==R["unchanged_index_sha"],"Index")
scopes={"worker":out["DuoReader/CollectionPassages.swift"].split("    func searchOriginals(",1)[1].split("    // A process-local observation",1)[0],
"store":out["DuoReader/CollectionStore.swift"].split("    func searchOriginalPassages(",1)[1].split("    func originalPassage(",1)[0],
"ui":out["DuoReader/PassageSearchView.swift"].split("private func highlighted",1)[0]}
for label,terms in R["controls"]:
    for term in terms: require(term in scopes[label],"missing "+label+": "+term)
for label,terms in R["forbidden"]:
    for term in terms: require(term not in scopes[label],"forbidden "+label+": "+term)
print("Three exact reversible source postimages; 31 positive, 14 forbidden controls; no Swift/native or actual scan.")
