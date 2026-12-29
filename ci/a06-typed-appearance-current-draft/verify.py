#!/usr/bin/env python3
"""A06: exact source-only composition; no filesystem writes or execution."""
import hashlib,json,re,sys
from pathlib import Path
R=json.loads(Path(__file__).with_name("recipe.json").read_bytes())
def need(v,m):
    if not v: raise ValueError(m)
def blob(s):
    b=s.encode("utf-8","strict"); return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def apply(s,edits,reverse=False):
    for e in reversed(edits) if reverse else edits:
        a,b=(e["before"],e["after"]) if isinstance(e,dict) else e
        if reverse:a,b=b,a
        need(bool(a) and s.count(a)==1,"unique edit "+a[:90]); s=s.replace(a,b,1)
    return s
def patch_edits(patch,p):
    parts=[x for x in re.split(r"^diff --git ",patch,flags=re.M)[1:] if x.split("\n")[0].endswith(" b/"+p)]
    need(len(parts)==1,"patch path "+p)
    return [[ "".join(l[1:]+"\n" for l in h.split("\n") if l and l[0] in kinds) for kinds in (" -"," +")] for h in re.split(r"^@@[^\n]*\n",parts[0],flags=re.M)[1:]]
def run(root):
    raw={}
    for p,h in R["pins"].items():
        f=root/p
        need(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root),"unsafe source "+p)
        raw[p]=f.read_bytes().decode("utf-8","strict"); need(blob(raw[p])==h,"pin "+p)
    personal="DuoReader/PersonalShelf.swift"; lamp="DuoReader/LampSettings.swift"
    m=json.loads(raw["ci/e01-final-available-dependency-draft/manifest.json"])
    original=raw[personal]; p=original; prior=[]
    for op in m["plans"][personal]["ops"]:
        e=json.loads(raw[op["recipe"]])
        for k in op["ptr"]:e=e[k]
        need("slice" not in op and not op.get("rebindText"),"prior plain edits")
        nxt=apply(p,e); need(blob(nxt)==op["sha"] and apply(nxt,e,True)==p,"prior exact");prior+=e;p=nxt
    e=next(f for f in json.loads(raw["ci/lamp-turn-ack-draft/recipe.json"])["files"] if f["path"]==personal)
    need(blob(p)==e["input_sha"],"audio caller input")
    p=apply(p,e["edits"]);prior+=e["edits"]
    need(blob(p)==e["output_sha"] and apply(p,prior,True)==original,"typed exact/inverse")
    consent=patch_edits(raw["ci/local-model-consent-draft/local-model-consent.patch"],lamp)
    audition=patch_edits(raw["ci/c-preview-lifecycle-draft/preview-route-loss.patch"],lamp)
    need(len(consent)==2 and len(audition)==1,"desk prior hunk count")
    l=apply(raw[lamp],consent)
    need(blob(l)=="896f9ecc448582e4734236b58769ae0f464d0f3f","consent desk")
    l=apply(l,audition);need(apply(l,consent+audition,True)==raw[lamp],"desk prior inverse")
    e07=json.loads(raw["ci/e07-audio-typed-delta-draft/manifest.json"])
    need(blob(l)==e07["sharedLampOrders"],"current shared desk")
    old=raw[R["helper"]["donor"]]
    helper_parts=[x for x in re.split(r"^diff --git ",old,flags=re.M)[1:] if x.split("\n")[0].endswith(" b/"+R["helper"]["target"])]
    need(len(helper_parts)==1,"helper donor")
    helper_hunks=re.split(r"^@@[^\n]*\n",helper_parts[0],flags=re.M)
    need(len(helper_hunks)==2 and "new file mode" in helper_hunks[0],"helper donor shape")
    helper="".join(x[1:]+"\n" for x in helper_hunks[1].split("\n") if x.startswith("+"))
    target=root/R["helper"]["target"];need(not target.exists() and not target.is_symlink(),"helper already active")
    need(blob(helper)==R["helper"]["sha"],"helper exact")
    need([p.count(a) for a,b in patch_edits(old,personal)]==[1,0,0,1,0,1,0,0],"old owned direct mismatch")
    results={}
    for f in R["files"]:
        s={personal:p,lamp:l}[f["path"]];original=s
        need(blob(s)==f["input_sha"],"current preimage")
        for e,h in zip(f["edits"],f["stageHashes"],strict=True):
            nxt=apply(s,[e]);need(blob(nxt)==h and apply(nxt,[e],True)==s,"stage exact inverse");s=nxt
        need(blob(s)==f["output_sha"] and apply(s,f["edits"],True)==original,"whole inverse")
        results[f["path"]]=s
    need([[x["before"],x["after"]] for x in R["files"][1]["edits"]]==patch_edits(old,lamp),"shared desk three old hunks")
    final=results[personal]; desk=results[lamp]
    def oldblock(a,b):
        need(p.count(a)==1 and p.count(b)==1,"unique protected block")
        start=p.index(a);end=p.index(b);need(start<end,"ordered protected block")
        return p[start:end]
    for a,b,h in [
        ("    @discardableResult private func keep(","    private func closeBook(","683ffc89bffd17a19c46390a505958e3a7f31d85"),
        ("        .task(id: dwell) {","        .overlay(alignment: .top) {","14be7b077da9da27ab529b79ad3e4b638b9efd5c"),
        ("        .task(id: noteHost.request?.id) {","        .sheet(item: Binding(get: { noteHost.active }","98f095c0b07083a8f26a810ba1c2a0a75fba870c"),
        ("            if let lamp, let renderedLamp {","        .overlay {\n            ReadingRibbon","822481ad507132bb3946a87934e024d0e2bd6a3c")]:
        block=oldblock(a,b);need(blob(block)==h and final.count(block)==1,"protected full block "+a)
    prefix=l.split("struct ReaderServiceDesk: View {")[0]
    need(desk.startswith(prefix),"audition/voice exact")
    a=final.index("    private func openReadingSettings(");b=final.index("    var body: some View {",a);session=final[a:b]
    need(all(x not in session for x in ("keep(","UserDefaults","store.","reading.save","reading.page = ","accept(")),"appearance session no authority write")
    need("anchor.id == id" in session and "readerScene == .active" in session and ".onDisappear { finishReadingSettings(presented.id) }" in final,"session identity")
    need("ReaderServiceDesk(start: .page, readingScope: .ownedText)" in final and "if readingScope.allowsLayout { newFlow = false; flowPoints = 20 }" in desk,"scoped desk")
    print("A06 read-only exact 14 pins, current typed/desk prior stages, 13+3 inverses, exact old helper, protected caller blocks; no app output")
if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("usage: verify.py FROZEN_PUBLIC_ROOT")
    run(Path(sys.argv[1]).resolve())
