#!/usr/bin/env python3
"""Exact reversible source replay only; never modifies checkout."""
import hashlib, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))
def need(ok, msg):
    if not ok: raise ValueError(msg)
def blob(s):
    b = s.encode("utf-8", errors="strict")
    return hashlib.sha1(b"blob " + str(len(b)).encode("ascii") + b"\0" + b).hexdigest()
def apply(s, es, inverse=False):
    for e in (reversed(es) if inverse else es):
        b,a = (e["after"],e["before"]) if inverse else (e["before"],e["after"])
        need(b and s.count(b)==1, "nonunique anchor "+repr(b[:100]))
        s=s.replace(b,a,1)
    return s
def replay(s, f):
    need(blob(s)==f["input_sha"], "input pin")
    p=apply(s,f["edits"])
    need(blob(p)==f["output_sha"], "output pin")
    need(apply(p,f["edits"],True)==s, "inverse pin")
    return p
def model():
    # Synthetic, not Swift or UserDefaults. Current valid primary record
    # and raw paragraph observed separately. No histories issue writer tickets.
    def classify(primary,raw,count,stored_count,source=True,strict=True,current=True):
        if not source or not strict or not current or count<1: return "refused"
        if primary is not None and (type(primary) is not int or not 0<=primary<count): return "refused"
        if raw is not None and (type(raw) is not int or not 0<=raw<count): return "refused"
        if primary is not None and stored_count is not None and stored_count!=count: return "refused"
        if primary is None and raw is None: return "writable"
        if primary is not None and raw is None: return "primaryOnly"
        if primary is None: return "paragraphOnly"
        if primary!=raw: return "conflictingPages"
        if stored_count is None: return "missingParagraphCount"
        return "writable"
    cases=[
        (None,None,3,None,"writable"),(0,0,3,3,"writable"),(2,2,3,3,"writable"),
        (0,None,3,3,"primaryOnly"),(2,None,3,None,"primaryOnly"),
        (None,0,3,None,"paragraphOnly"),(None,2,3,None,"paragraphOnly"),
        (0,2,3,3,"conflictingPages"),(2,0,3,None,"conflictingPages"),
        (1,1,3,None,"missingParagraphCount"),
        (3,None,3,3,"refused"),(None,3,3,None,"refused"),(None,-1,3,None,"refused"),
        (0,None,3,2,"refused"),(0,0,0,0,"refused"),(0,False,3,3,"refused"),
        (None,"2",3,None,"refused"),(None,1.0,3,None,"refused")
    ]
    checks=0
    for p,r,c,sc,expected in cases:
        need(classify(p,r,c,sc)==expected,"model positive")
        checks+=1
        for state in [(False,True,True),(True,False,True),(True,True,False)]:
            need(classify(p,r,c,sc,*state)=="refused","model source/admission/lease")
            checks+=1
    # A historical view only models local jumping, close, note reading;
    # raw record and paragraph stay untouched and no writer token exists.
    for p,r,reason in [(0,None,"primaryOnly"),(None,2,"paragraphOnly"),(2,0,"conflictingPages"),(1,1,"missingParagraphCount")]:
        raw=b'{"annotations":{"0":{"text":"legacy","important":true}}}' if p is not None else None
        before=(raw,r)
        local=[p,r,2]  # explicit labeled optional jumps, not accepted progress
        for action in ("jump-primary","jump-paragraph","jump-requested","scroll","double-tap","close"):
            if action.startswith("jump"): _=local[("jump-primary","jump-paragraph","jump-requested").index(action)]
            observed=(raw,r)
            need(observed==before and classify(p,r,3,None if reason=="missingParagraphCount" or p is None else 3)==reason,
                 "model no history mutation")
            checks+=1
    return checks
def main(root):
    original={}
    for path,h in R["context_pins"].items():
        s=(root/path).read_bytes().decode("utf-8", errors="strict")
        need(blob(s)==h,"context pin "+path)
        original[path]=s
    p="DuoReader/CollectionStore.swift"; q="DuoReader/PersonalShelf.swift"
    prior=R["prior"]
    get=lambda key:json.loads(original[prior[key]])
    file=lambda j,path:next(f for f in j["files"] if f["path"]==path)
    pdf=file(get("pdf"),p); strict=get("schema")["authority"]; gate=file(get("bundle"),p)
    stock=original[p]
    replay(stock,pdf); replay(stock,gate); replay(original[strict["path"]],strict)
    core=apply(apply(apply(stock,pdf["edits"]),strict["edits"]),gate["edits"])
    need(blob(core)==get("text")["prior"]["combined_sha"],"core combination")
    need(apply(apply(apply(core,gate["edits"],True),strict["edits"],True),pdf["edits"],True)==stock,"core inverse")
    need(core==apply(apply(apply(stock,gate["edits"]),pdf["edits"]),strict["edits"]),"core order")
    t=replay(core,file(get("text"),p)); u=replay(original[q],file(get("text"),q))
    a=replay(t,file(get("reader"),p)); b=replay(u,file(get("reader"),q))
    final={p:replay(a,file(R,p)),q:replay(b,file(R,q))}
    coord=json.loads(original["ci/e01-verified-atlas-note-coordinator-draft/recipe.json"])["files"][0]["edits"]
    line="        pdfOpenings.removeValue(forKey: key)\n"; tline="        textOpenings.removeValue(forKey: key)\n"
    c1={k:coord[0][k].replace(line,line+tline,1) for k in ("before","after")}
    sib=[c1,coord[1]]+get("anchor")["wrapper"]["edits"]+file(get("pdfActual"),p)["edits"]
    full=apply(a,sib)
    need(blob(full)==R["fullComposition"]["input_sha"],"full before")
    post=apply(full,file(R,p)["edits"])
    need(blob(post)==R["fullComposition"]["output_sha"],"full after")
    need(post==apply(final[p],sib),"full both orders")
    need(apply(post,file(R,p)["edits"],True)==full and apply(post,sib,True)==final[p],"full both inverses")
    need(post.count("private var importedPDFWriting = false")==1,"one writer guard")
    scopes={}
    for name,(path,start,end) in R["scopes"].items():
        s=final[path]
        need(s.count(start)==1 and end in s[s.index(start)+len(start):],"scope "+name)
        scopes[name]=s[s.index(start):s.index(end,s.index(start)+len(start))]
    def violations(values):
        return [("positive",i) for i,x in enumerate(R["controls"]) if values[x["scope"]].count(x["needle"])!=x["count"]]+[("forbidden",i) for i,x in enumerate(R["forbidden"]) if x["needle"] in values[x["scope"]]]
    need(not violations(scopes),"positive source controls")
    n=0
    for i,x in enumerate(R["controls"]):
        mutant=dict(scopes); mutant[x["scope"]]=mutant[x["scope"]].replace(x["needle"],"/* removed */",1)
        need(("positive",i) in violations(mutant),"positive mutant survived"); n+=1
    for i,x in enumerate(R["forbidden"]):
        mutant=dict(scopes); mutant[x["scope"]]+="\n"+x["needle"]
        need(("forbidden",i) in violations(mutant),"forbidden mutant survived"); n+=1
    # Historical return must precede writable selection; source hash then strict snapshot.
    h=scopes["binding"]; v=scopes["caller"]
    need(h.index("source.matchesFile(file)")<h.index("importedRecordAuthority.snapshot(")<h.index("return .historical(")<h.index("opening.source = source"),"binding ordering")
    need(v.index("case .historical(let preview):")<v.index("case .writable(let state):")<v.index("store.selectTextParagraph(lease, expected: bound.progress"),"caller ordering")
    need("return\n                case .writable(let state):" in v,"history early return")
    print(f"{len(original)} exact context pins; predecessor source and final forward/inverse; full both orders {blob(post)}")
    print(f"{len(R['controls'])} source predicates, {n} deliberate mutations refused, 3 order checks, {model()} synthetic checks")
    print("SOURCE AND MODEL ONLY; no Swift compilation, actual original-file rehash, UserDefaults, UI, native or durability proof")
if __name__=="__main__":
    need(len(sys.argv)==2,"usage: python3 verify.py <frozen checkout>")
    main(pathlib.Path(sys.argv[1]))
