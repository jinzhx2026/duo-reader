#!/usr/bin/env python3
"""Exact in-memory dormant lexical PDF anchor recipe; never write product files."""
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_bytes())

def require(ok, message):
    if not ok:
        raise ValueError(message)

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def verify_text(text, sha, name):
    require(blob(text.encode("utf-8")) == sha, f"{name}: exact blob mismatch")
    return text

def pinned(root, path, sha):
    raw = (root / path).read_bytes()
    require(blob(raw) == sha, f"{path}: exact input changed")
    return raw.decode("utf-8", "strict")

def patch_once(text, before, after):
    require(bool(before) and text.count(before) == 1, "nonunique recipe anchor")
    return text.replace(before, after, 1)

def edits(text, items, reverse=False):
    for item in (reversed(items) if reverse else items):
        x,y = (item["after"],item["before"]) if reverse else (item["before"],item["after"])
        text = patch_once(text,x,y)
    return text

def replay(stock, spec):
    verify_text(stock,spec["input_sha"],spec["path"])
    changed=edits(stock,spec["edits"])
    verify_text(changed,spec["output_sha"],spec["path"])
    require(edits(changed,spec["edits"],True)==stock, "inverse mismatch")
    return changed

def scoped(text, first, last):
    require(text.count(first)==1, f"scope start changed: {first}")
    i=text.index(first)
    require(text.count(last,i+len(first))==1, f"scope end changed: {last}")
    return text[i:text.index(last,i+len(first))]

def main(argv):
    require(len(argv)==1,"usage: python3 verify.py <exact frozen checkout>")
    stock={name:pinned(pathlib.Path(argv[0]),name,sha) for name,sha in R["context_pins"].items()}
    for name,needle,count in R["facts"]:
        require(stock[name].count(needle)==count,f"source fact changed: {name}/{needle[:72]}")
    prior=R["prior"]
    pdf=json.loads(stock[prior["pdf"]])
    schema=json.loads(stock[prior["schema"]])
    bundle=json.loads(stock[prior["bundle"]])
    base=stock[R["wrapper"]["path"]]
    # Exact independent predecessor replays; don't trust a recreated wrapper
    # without rechecking the original published bytes and each established hash.
    pdf_post=replay(base,pdf["files"][0])
    replay(stock[schema["authority"]["path"]],schema["authority"])
    lock=next(f for f in bundle["files"] if f["path"]==R["wrapper"]["path"])
    lock_post=replay(base,lock)
    combined=edits(edits(pdf_post,schema["authority"]["edits"]),lock["edits"])
    verify_text(combined,prior["combined_sha"],"predecessor composed source")
    ordered=edits(edits(lock_post,pdf["files"][0]["edits"]),schema["authority"]["edits"])
    require(combined==ordered,"predecessor relative composition differs")
    recovered=edits(edits(edits(combined,lock["edits"],True),schema["authority"]["edits"],True),pdf["files"][0]["edits"],True)
    require(recovered==base,"predecessor compound inverse mismatch")
    helper=replay(stock[R["helper"]["path"]],R["helper"])
    wrapper=replay(combined,R["wrapper"])
    # The existing parser/record APIs are byte-identical around a single new
    # sidecar method; nothing in ReadingRecord admission has been weakened.
    old_helper=stock[R["helper"]["path"]]
    marker=R["scopes"]["helper"][1]
    require(helper[helper.index(marker):]==old_helper[old_helper.index(marker):],
            "primary record parser/normalForm changed")
    require(helper[:helper.index(R["scopes"]["helper"][0])]==old_helper[:old_helper.index(marker)],
            "shared lexical parser changed")
    scopes={name:scoped(helper if name=="helper" else wrapper,*bounds)
            for name,bounds in R["scopes"].items()}
    def violations(values):
        bad=[title for name,title,needle,count in R["controls"] if values[name].count(needle)!=count]
        bad += [name+"/"+item for name,item in R["forbidden"] if item in values[name]]
        return bad
    require(not violations(scopes),f"source predicates: {violations(scopes)}")
    rejected=0
    for name,title,needle,_ in R["controls"]:
        mutant=dict(scopes)
        mutant[name]=mutant[name].replace(needle,"/* missing predicate */",1)
        require(title in violations(mutant),f"mutant survived: {title}")
        rejected+=1
    for name,item in R["forbidden"]:
        mutant=dict(scopes)
        mutant[name]+="\n"+item
        require(name+"/"+item in violations(mutant),f"forbidden mutant survived: {item}")
        rejected+=1
    for begin,end in [
        ("    private func finishPDFSidecar(","    // Actual page selection"),
        ("    func bindPDFReading(","    private func samePDFVersion("),
        ("    private func requirePDFTicket(","    // The exact verified document"),
    ]:
        require(scoped(combined,begin,end)==scoped(wrapper,begin,end), "existing lease/commit tail changed")
    for token in ["UserDefaults.standard.set(","UserDefaults.standard.removeObject(","store.set(encoded, forKey: session.key)"]:
        require(combined.count(token)==wrapper.count(token),"new write route")
    require(scopes["select"].index("encodePDFAnchor(anchor)")<scopes["select"].index("importedRecordAuthority.mutate("),
            "prospective validation not before primary mutation")
    require(scopes["presentation"].index("encodePDFAnchor(anchor)")<scopes["presentation"].index("return finishPDFSidecar"),
            "prospective validation not before sidecar operation")
    require(scopes["pair"].index("strictPDFAnchor(")<scopes["pair"].index("validatePDFAnchor(")<scopes["pair"].index("switch (record.version.data, anchor)"),
            "sidecar validation must precede pair-presence classification")
    print(f"{len(stock)} exact context pins; 4 predecessor replays/inverse; 2 new exact forward/inverse source replays; "
          f"{len(R['facts'])} stock/public fixture facts; {len(R['controls'])} positive predicates; {rejected} deliberate mutants rejected.")
    print("Source-only. No Swift, PDFKit, UserDefaults, migration, durability or native result.")

if __name__=="__main__":
    main(sys.argv[1:])
