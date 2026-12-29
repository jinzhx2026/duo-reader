#!/usr/bin/env python3
"""Read-only exact PDF initial persistent-selection reverify source candidate."""
import hashlib,json,sys
from pathlib import Path
R=json.loads(Path(__file__).with_name("recipe.json").read_bytes())
def need(v,m):
    if not v: raise ValueError(m)
def blob(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def apply(s,es,reverse=False):
    for e in reversed(es) if reverse else es:
        a,b=e["before"],e["after"]
        if reverse:a,b=b,a
        need(bool(a) and s.count(a)==1,"unique anchor "+a[:70])
        s=s.replace(a,b,1)
    return s
def verify(root):
    raw={}
    for p,want in R["pins"].items():
        f=root/p
        need(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root),"unsafe public input "+p)
        raw[p]=f.read_bytes().decode("utf-8","strict")
        need(blob(raw[p])==want,"pin "+p)
    p=R["path"]; stock=raw[p];s=stock;history=[]
    m=json.loads(raw[R["manifest"]])
    ops=m["plans"][p]["ops"]
    need(len(ops)==2,"existing PDF stages")
    for step in ops:
        edits=json.loads(raw[step["recipe"]])
        for k in step["ptr"]:edits=edits[k]
        need("slice" not in step and not step.get("rebindText"),"plain exact PDF stage")
        n=apply(s,edits);need(blob(n)==step["sha"] and apply(n,edits,True)==s,"stage inverse")
        history+=edits;s=n
    need(blob(s)==R["input"],"selected PDF input")
    out=apply(s,R["edits"])
    need(blob(out)==R["output"] and apply(out,R["edits"],True)==s,"new exact inverse")
    need(apply(out,history+R["edits"],True)==stock,"complete stock inverse")
    # Scope: no later intent, page notification, shelf verification or other path changes.
    a=s.index("    func run(_ volume: OwnedVolume")
    b=s.index("    private func settle(",a)
    c=out.index("    func run(_ volume: OwnedVolume")
    d=out.index("    private func settle(",c)
    need(s[:a]==out[:c] and s[b:]==out[d:],"unchanged all non-opening source")
    body=out[c:d]
    selected=body.index("let outcome = try store.selectPDFPage")
    reverify=body.index("try await Self.reverify(url, digest: digest, expectedBytes: data)")
    positive=body.index("sourceStillChecked = true", reverify)
    negative=body.index("sourceStillChecked = false", positive)
    gate=body.index("if sourceStillChecked {", negative)
    need(body.count("sourceStillChecked = false")==2 and reverify<positive<negative<gate<selected,"success-only writer")
    need(body.index("let lines = try Self.actualBlocks")<reverify and body.index("try Task.checkCancellation()",gate)<selected and body.index("guard isCurrent(id) else { return }",gate)<selected,"checked/cancel/current order")
    need(body.index("while !Task.isCancelled")>selected and body.index("defer { retire(id) }")<reverify,"owning lifetime")
    need(body.count("store.selectPDFPage(")==1 and "anchor: anchor, lineCount: lines.count" in body and "expected: state.ticket" in body,"unchanged typed writer arguments")
    # Abstract branches only; no filesystem-lock claim or actual async race.
    def writer(opening_verified,cancelled,current,typed_admitted):
        return opening_verified and not cancelled and current and typed_admitted
    for outcome in ((False,False,True,True),(True,True,True,True),(True,False,False,True),(True,False,True,False)):
        need(not writer(*outcome),"blocked abstract branch")
    need(writer(True,False,True,True),"normal abstract branch")
    print("PDF initial source check: 4 public pins, 2 exact prior stages and 1 new exact reversible edit; 5 abstract branches; no App/Swift/native execution")
if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("usage: verify.py FROZEN_PUBLIC_ROOT")
    verify(Path(sys.argv[1]).resolve())
