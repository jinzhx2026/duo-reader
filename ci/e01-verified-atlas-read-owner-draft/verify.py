#!/usr/bin/env python3
"""Exact in-memory read-only library Atlas owner candidate. No app/source writes."""
import hashlib
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_bytes())

def require(ok, why):
    if not ok:
        raise ValueError(why)

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def pin(root, name, sha):
    raw = (root / name).read_bytes()
    require(blob(raw) == sha, f"exact context changed: {name}")
    return raw.decode("utf-8", "strict")

def pair(edit):
    return (edit["before"], edit["after"]) if isinstance(edit, dict) else tuple(edit)

def apply(text, edits, reverse=False):
    for item in (reversed(edits) if reverse else edits):
        a,b = pair(item)
        if reverse:
            a,b = b,a
        require(bool(a) and text.count(a) == 1, f"missing/nonunique anchor {a[:80]!r}")
        text = text.replace(a,b,1)
    return text

def matches(text, sha, label):
    require(blob(text.encode("utf-8")) == sha, f"exact blob changed: {label}")
    return text

def replay(text, item):
    matches(text, item["input_sha"], item["path"] + ": prior input")
    post = apply(text, item["edits"])
    matches(post, item["output_sha"], item["path"] + ": prior output")
    require(apply(post, item["edits"], True) == text, f"inverse differs: {item['path']}")
    return post

def scope(text, x):
    if "start" not in x:
        return text
    a,b = x["start"],x["end"]
    require(text.count(a) == 1 and text.count(b) == 1, f"scope changed: {a}")
    i=text.index(a)
    j=text.index(b,i+len(a))
    return text[i:j]

def violations(scopes):
    errors=[title for name,title,needle,n in R["controls"] if scopes[name].count(needle) != n]
    errors.extend(name+"/"+term for name,term in R["forbidden"] if term in scopes[name])
    return errors

def main(argv):
    require(len(argv) in (1,2) and (len(argv)==1 or argv[1]=="--model"),
            "usage: python3 verify.py <exact-checkout-root> [--model]")
    root=pathlib.Path(argv[0])
    stock={name:pin(root,name,sha) for name,sha in R["context_pins"].items()}
    donor=R["donor"]
    bundle=json.loads(stock[donor["bundle"]])
    graph=json.loads(stock[donor["graph"]])
    coord=json.loads(stock[donor["coordinator"]])
    f05=json.loads(stock[donor["f05"]])
    adapted={}
    prior_count=0
    # Exact pinned donor recipes, never import or execute a donor program.
    for item in bundle["files"]+graph["files"]:
        path=item["path"]
        adapted[path]=replay(adapted.get(path,stock[path]),item)
        prior_count+=1
    ad="DuoReader/AtlasBookDirectory.swift"
    coordinator_item=next(x for x in coord["files"] if x["path"]==ad)
    coordinator_post=replay(adapted[ad],coordinator_item)
    prior_count+=1
    marker=donor["coordinator_bridge_marker"]
    require(adapted[ad].count(marker)==1 and coordinator_post.count(marker)==1,
            "bridge boundary changed")
    require(adapted[ad][adapted[ad].index(marker):] ==
            coordinator_post[coordinator_post.index(marker):], "coordinator changed read bridge")

    # Prior F05 insertion commutes with the exact graph V2 recipe. Both
    # independent expected hashes must still hold on their original inputs.
    km="DuoReader/KnowledgeMap.swift"
    kmv2=adapted[km]
    kf05=f05["sources"][km]
    matches(stock[km],kf05["stock"],"F05 stock")
    standalone=matches(apply(stock[km],kf05["edits"]),kf05["post"],"F05 standalone")
    require(apply(standalone,kf05["edits"],True)==stock[km],"F05 standalone inverse")
    kmcombined=matches(apply(kmv2,kf05["edits"]),donor["knowledge_combined_sha"],"V2+F05")
    graph_item=next(x for x in graph["files"] if x["path"]==km)
    require(apply(standalone,graph_item["edits"])==kmcombined,"V2/F05 order conflict")
    require(apply(kmcombined,graph_item["edits"],True)==standalone and
            apply(kmcombined,kf05["edits"],True)==kmv2,"V2/F05 inverse conflict")
    require("private static let sampleVocabulary" in kmcombined and
            "private static let glossaryRows" in kmcombined and
            "mutating func restoreGlobal" in kmcombined,"vocabulary/focus dependency gone")

    prior=R["prior_star"]
    src=stock[prior["path"]]
    matches(src,prior["input_sha"],"star stock")
    begin=0
    for stage in prior["stages"]:
        edits=prior["edits"][begin:stage["end"]]
        post=matches(apply(src,edits),stage["sha"],"exact paired/star/unscoped/F05 stage")
        require(apply(post,edits,True)==src,"prior StarAtlas inverse")
        src=post
        begin=stage["end"]
        prior_count+=1
    require(begin==len(prior["edits"]), "unbound prior StarAtlas edits")
    require(apply(src,prior["edits"],True)==stock[prior["path"]],"combined prior inverse")
    f05star=f05["sources"][prior["path"]]
    standalone_star=matches(apply(stock[prior["path"]],f05star["edits"]),
                            f05star["post"],"F05 StarAtlas standalone")
    require(apply(standalone_star,f05star["edits"],True)==stock[prior["path"]],"F05 star inverse")
    for path in (donor["redirect"],donor["star_only"]):
        independent=json.loads(stock[path])
        result=matches(apply(stock[prior["path"]],[independent["replacement"]]),
                       independent["post"],"exact independent reader redirect or star-only candidate")
        require(apply(result,[independent["replacement"]],True)==stock[prior["path"]],
                "individual candidate inverse")
        prior_count+=1
    final={}
    for item in R["files"]:
        path=item["path"]
        final[path]=replay(src if path==prior["path"] else stock[path],item)
    raw={"star":final["DuoReader/StarAtlas.swift"],"library":final["DuoReader/LibraryView.swift"]}
    sections={name:scope(raw[x["file"]],x) for name,x in R["scopes"].items()}
    require(not violations(sections),f"source predicate failed: {violations(sections)}")
    rejected=0
    for name,title,needle,n in R["controls"]:
        mutant=dict(sections)
        mutant[name]=mutant[name].replace(needle,"/* deliberately removed */",1)
        require(title in violations(mutant),f"source removal survived: {title}")
        rejected+=1
    for name,term in R["forbidden"]:
        mutant=dict(sections)
        mutant[name]+="\n"+term
        require(name+"/"+term in violations(mutant),f"forbidden mutation survived: {term}")
        rejected+=1
    # Only known full library owner callsite opted in; all other source files
    # are immutable pins. No speculative direct coordinator/editor invocation.
    require("verifiedLibraryRevision:" not in stock["DuoReader/ReaderScreen.swift"] and
            "verifiedLibraryRevision:" not in stock["DuoReader/ChapterLab.swift"],
            "ordinary callsite changed")
    require("beginVerifiedAtlasNote(" not in raw["star"] and
            "submitVerifiedAtlasNote(" not in raw["star"] and
            "VerifiedAtlasNoteEditor(" not in raw["star"],"unreviewed direct edit activation")
    require("ReadingSource.imported(" not in sections["lvVisit"],"legacy imported graph fallback")
    print(f"{len(stock)} exact context pins; {prior_count} exact predecessor replays/inverses; "
          "separate F05 both-order/inverse and bridge equivalence; 2 final source replays/inverses.")
    print(f"{len(R['controls'])} positive source predicates; {rejected} deliberate mutants rejected.")
    if len(argv)==2:
        subprocess.run(["node",str(HERE/"model.mjs")],cwd=HERE,check=True)
    print("Source-only: no SwiftUI/app/native, writer activation, storage, or actual lifecycle acceptance.")

if __name__=="__main__":
    main(sys.argv[1:])
