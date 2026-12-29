#!/usr/bin/env python3
"""Verify exact current F04 semantic slices in memory; no Swift or file writes."""
import hashlib,json,re,sys
from pathlib import Path
PINS={
    "DuoReader/CitationReview.swift": "0ef0b53816dbef37132516bf0026410427b60ac6",
    "DuoReader/CitationDecision.swift": "7c6a635c9510b3923a0820953790599485fa18ee",
    "DuoReader/AtlasPresentation.swift": "68f49d5185bc205558c758e2d5f1a319be51cd34",
    "ci/e01-strict-citation-group-draft/recipe.json": "aabadc00943dfdf223a7b24615e43b71407f19a1",
    "ci/AtlasOverlayProbe.swift": "fe49a19a8f0ca8e19fd45cc9ebaa765a48f3ed26",
    "ci/DecisionProbe.swift": "1ce335b1c0847b89e069349e7e6ea7412edf1c2c",
    "ci/f04-decision-failclosed-draft/DecisionFailClosedTests.swift": "dac22d4505addfb4e7051e5bb9a7f55d3aacc11e"
}
RECIPE="83a6a65173c8015f72bfd7b3d9172ae4f1685fc3"
EXTRACT="06c4ae4c407b56e3380249283c9268923bb19027"
FIXTURE="e5680a6ad0f5f85c6af086a818c1ea3c8fe2a8b5"
def need(x,m):
    if not x:raise ValueError(m)
def sha(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def read(p,h):
    s=p.read_bytes().decode("utf-8","strict")
    need(sha(s)==h,"pin "+str(p))
    return s
def apply(s,f):
    need(sha(s)==f["input_sha"],"input "+f["path"])
    out=s
    for e in f["edits"]:
        a,b=e["before"],e["after"]
        need(bool(a) and out.count(a)==1,"forward "+a[:80])
        out=out.replace(a,b,1)
    inv=out
    for e in reversed(f["edits"]):
        a,b=e["before"],e["after"]
        need(bool(b) and inv.count(b)==1,"inverse "+b[:80])
        inv=inv.replace(b,a,1)
    need(sha(out)==f["output_sha"] and inv==s,"post/inverse "+f["path"])
    return out
def file(recipe,path):return next(f for f in recipe["files"] if f["path"]==path)
def prepare(root,group_package,fixture_folder):
    raw={p:read(root/p,h) for p,h in PINS.items()}
    group=json.loads(read(group_package/"recipe.json",RECIPE))
    e01=json.loads(raw["ci/e01-strict-citation-group-draft/recipe.json"])
    r="DuoReader/CitationReview.swift";d="DuoReader/CitationDecision.swift";a="DuoReader/AtlasPresentation.swift"
    review=apply(raw[r],file(e01,r))
    dec=apply(raw[d],file(group,d))
    atlas=apply(raw[a],file(group,a))
    need(sha(review)=="a735ed1387427f14b3a49b9cba97c5e62a08c166" and
         sha(dec)=="8fc6f295f8dfa1edf46d02e400a63222c6b53ac0" and
         sha(atlas)=="fb00928b4dff3254723772663121b338d0751a18","exact selected sources")
    # Whole actual declarations, no synthesized replacement types or store.
    review_types=review[:review.index("    static func proposals(")]+"}\n"
    atlas_type=atlas[atlas.index("enum AtlasDisplayAction:"):atlas.index("// A projection")].rstrip()+"\n"
    decision_type=dec[dec.index("// Decisions belong"):dec.index("\n\nextension CollectionStore")]+"\n"
    err=re.findall(r"^    enum CitationDecisionError:[^\n]+",dec,re.M)
    need(len(err)==1,"exact nested error declaration")
    err=err[0][4:]
    # One transparent IO boundary substitution only, byte-equal guard body.
    start=dec.index("            let records = try JSONDecoder")
    stop=dec.index("        } catch let error as CocoaError",start)
    decode=dec[start:stop]
    expression="Data(contentsOf: citationDecisionFile)"
    need(decode.count(expression)==1,"exact file read boundary")
    memory=decode.replace(expression,"bytes")
    need(memory.replace("from: bytes","from: "+expression)==decode,"decode exact inverse")
    start=atlas.index("            let endpoints = ")
    stop=atlas.index("        }\n        guard current.display",start)
    conflict=atlas[start:stop]
    need(conflict.count("throw CitationDecisionError.conflict")==1,"true conflict guard")
    source=review_types+"\n"+atlas_type+"\n"+decision_type+"\n"+err+"\n\n"
    source+="// Test-only wrapper: exact decoded validation, replacing only file read with Data.\nfunc validatedDecisionBytes(_ bytes: Data) throws -> Set<CitationDecision> {\n"+memory+"}\n\n"
    source+="// Test-only wrapper: exact competing-group guard after prior successful admission.\nfunc verifyNoCompetingGroup(records: Set<CitationDecision>, key: CitationDecision) throws {\n"+conflict+"}\n"
    need(sha(source)==EXTRACT,"extracted exact bytes")
    need(all(x not in source for x in ("CollectionStore","VolumeSnapshot","write(to:","Data(contentsOf:","UserDefaults","import SwiftUI","@main")),"no mock/IO/SwiftUI/other entry")
    fixture=read(fixture_folder/"F04DecisionSemanticChecks.swift",FIXTURE)
    need(fixture.count("@main")==1 and fixture.count("catch CitationDecisionError.invalidRecords")==1 and
         fixture.count("catch CitationDecisionError.conflict")==1,"new fixture classification")
    return {"F04DecisionSemanticInputs.swift":source,"F04DecisionSemanticChecks.swift":fixture}
if __name__=="__main__":
    if len(sys.argv)!=3:raise SystemExit("usage: prepare_inputs.py ROOT F04_GROUP_PACKAGE")
    root,package=Path(sys.argv[1]),Path(sys.argv[2])
    result=prepare(root,package,Path(__file__).resolve().parent)
    for name,s in result.items():print(sha(s),name)
    print("F04_SEMANTIC_INPUTS_VERIFIED_IN_MEMORY=2; NO SWIFT OR FILE WRITES")
