#!/usr/bin/env python3
"""Exact test-only unscaled Canvas→Atlas return source preparation."""
import ast,hashlib,json,re,sys
from pathlib import Path
here=Path(__file__).resolve().parent;root=Path(sys.argv[1])
R=json.loads((here/"recipe.json").read_bytes())
def need(x,m):
    if not x:raise ValueError(m)
def blob(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def digest(s):return hashlib.sha256(s.encode("utf-8","strict")).hexdigest()
raw={}
for p,h in R["context_pins"].items():
    s=(root/p).read_bytes().decode("utf-8","strict")
    need(blob(s)==h,"pin "+p);raw[p]=s
def edit(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=(e["before"],e["after"]) if isinstance(e,dict) else e
        if rev:a,b=b,a
        need(bool(a) and s.count(a)==1,"anchor "+a[:100])
        s=s.replace(a,b,1)
    return s
M=json.loads(raw[R["baseline_manifest"]]);D=json.loads(raw[R["audio_delta_manifest"]])
def file(recipe,p):return next(x for x in recipe["files"] if x["path"]==p)
def prior(p):
    s=raw[p];history=[]
    for op in M["plans"][p]["ops"]:
        es=json.loads(raw[op["recipe"]])
        for key in op["ptr"]:es=es[key]
        if "slice" in op:es=es[slice(*op["slice"])]
        need(not op.get("rebindText"),"unexpected Store rebind")
        updated=edit(s,es)
        need(blob(updated)==op["sha"] and edit(updated,es,True)==s,"prior "+p)
        history+=es;s=updated
    need(edit(s,history,True)==raw[p],"prior full inverse "+p)
    return s
screen="DuoReader/ReaderScreen.swift";star="DuoReader/StarAtlas.swift";knowledge="DuoReader/KnowledgeMap.swift";note="DuoReader/ReadingNote.swift"
layout="ci/e02-quote-layout-current-rebind-draft/recipe.json";sample="ci/e02-sample-original-current-rebind-draft/recipe.json";a08="ci/a08-curated-source-current-rebind-draft/recipe.json";b12="ci/b12-exact-editor-evidence-draft/recipe.json"
plan={star:[D["recipes"]["e07"],layout,sample],screen:[D["recipes"]["repair"],a08],knowledge:[sample],note:[b12,layout,a08]}
composed={}
for p,recipes in plan.items():
    s=prior(p)
    for recipe in recipes:
        f=file(json.loads(raw[recipe]),p);old=s
        # ReadingNote layout recipes intentionally compose after B12.
        if not (p==note and recipe==layout):
            need(blob(s)==f["input_sha"],"candidate preimage "+p+" "+recipe)
        s=edit(s,f["edits"])
        need(edit(s,f["edits"],True)==old,"candidate inverse "+p)
        if not (p==note and recipe==layout):
            need(blob(s)==f["output_sha"],"candidate post "+p+" "+recipe)
    need(blob(s)==R["prior_source_outputs"][p],"exact selected source "+p)
    composed[p]=s
scopes={"reader":composed[screen],"atlas":composed[star],"knowledge":composed[knowledge],"note":composed[note],
        "continuous":raw["DuoReader/ContinuousReader.swift"],"spread":raw["DuoReader/SpreadReader.swift"]}
selectors=0
for k,tokens in R["selectors"].items():
    for t in tokens:
        need(t in scopes[k] and t not in scopes[k].replace(t,""),"source selector/removal "+k+" "+t);selectors+=1
need('Book(storageKey: "reader.sample.mist", title: "雾港来信", author: "林晚舟"' in raw["DuoReader/DuoReaderApp.swift"],"actual sample edition")
need('struct PaperMargin: View' in raw["DuoReader/PaperTools.swift"] and '.accessibilityIdentifier(id)' in raw["DuoReader/PaperTools.swift"],"actual controls helper")
need('Stepper("连续排版字号' in raw["DuoReader/LampSettings.swift"],"old actual font control anchor")
# Reconstruct non-generated source with exact historic diagnostic and phone
# stages. This is NOT the generated V4 receipt source or its old identity.
base=raw[R["base_test"]]
need(digest(base)==R["base_sha256"],"old base bytes")
hunks=re.split(r"^@@[^\n]*\n",raw[R["geometry_patch"]],flags=re.M)[1:]
geom_edits=[]
for h in hunks:
    geom_edits.append({"before":"".join(l[1:]+"\n" for l in h.split("\n") if l[:1] in (" ","-")),
                       "after":"".join(l[1:]+"\n" for l in h.split("\n") if l[:1] in (" ","+"))})
geom=edit(base,geom_edits)
need(digest(geom)==R["geometry_sha256"] and edit(geom,geom_edits,True)==base,"exact geometry patch")
flags=', "-folioLab"'
need(geom.count(flags)==1,"old shared lab flag")
phone=geom.replace(flags,"",1)
need(digest(phone)==R["phone_sha256"],"exact unscaled source")
transform=raw[R["quote_layout_transform"]]
anchor=ast.literal_eval(next(l.split("=",1)[1] for l in transform.splitlines() if l.startswith("ANCHOR=")))
change=transform.split("CHANGE='''",1)[1].split("'''",1)[0]
layout_input=edit(phone,[{"before":anchor,"after":change}])
need(digest(layout_input)==R["review_input_sha256"] and blob(layout_input)==R["review_input_blob"] and edit(layout_input,[{"before":anchor,"after":change}],True)==phone,"exact nongenerated passive layout transform")
out=edit(layout_input,R["edits"])
need(blob(out)==R["output_sha"] and digest(out)==R["output_sha256"] and edit(out,R["edits"],True)==layout_input,"new exact reversible test")
need(out==(here/R["output_path"]).read_bytes().decode("utf-8","strict"),"supplied case exact")
old_action=layout_input.split("    private func doubleTapActual",1)[1].split("    func testActual",1)[0]
new_action=out.split("    private func doubleTapActual",1)[1].split("    private func finite(",1)[0]
need(old_action==new_action,"unchanged measured real Canvas and quote/editor gates")
added=out.split("    private func finite(",1)[1].split("    func testActualCanvasNoteAtlasReturn()",1)[0]
for t in R["controls"]:
    need(t in added and t not in added.replace(t,""),"new route/removal "+t)
for t in R["forbidden"]:
    need(t not in added and t in added+t,"forbidden insertion "+t)
need(out.count(".doubleTap()")==1 and out.count("try doubleTapActual(app)")==2 and "-folioLab" not in out,"only inherited actual two Canvas calls")
need(out.index('print("E02_ACTUAL_NOTE_REOPENED')<out.index("try actualCanvasNoteAtlasReturn(app)")<out.rindex("app.terminate()"),"actual continuation order")
need(added.index("scroll.swipeUp()")<added.index('try actualAction(sources, in: app, "actual original return").tap()')<added.index("try fixedPage(app, page: 1, ink: quote)",added.index('try actualAction(sources, in: app, "actual original return").tap()')),"scroll/return/page proof order")
# Actual bundled original bytes; no synthetic source or fabricated selector.
pages=[json.loads(x.strip()) for x in re.findall(r'^            "(?:[^"\\]|\\.)+"',raw["DuoReader/LibraryTexts.swift"].split("    static let harbor = LibraryText(",1)[1].split("    static let river",1)[0].split("pages: [",1)[1],re.M)]
q=re.search(r'^    private let quote = ("[^\n]+")$',out,re.M)
need(q is not None and len(pages)==12,"actual Harbor page inventory")
quote=json.loads(q.group(1))
need(pages[0].split("\n\n")[1].encode()==quote.encode() and pages[1].split("\n\n")[1].encode()==("雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。").encode(),"exact two printed page blocks")
need(len("\n".join("E02 source return note "+str(i) for i in range(1,29)))==718,"real long personal message within 800")
print(f"{len(raw)} exact pins; four actual current selected source posts, {selectors} source selectors, {len(R['controls'])} new route + {len(R['forbidden'])} forbidden controls, exact historic geometry/unscaled source and reversible test-only continuation.")
print("Source only; no Swift, simulator, generated receipt, native/optical/citation-range claim.")
