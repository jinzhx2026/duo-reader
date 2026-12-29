"""D04/D10 stage1 exact read-only rebind verifier; no outputs, compile or App."""
import hashlib,json,sys
from pathlib import Path
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def need(ok,why):
    if not ok:raise ValueError(why)
def apply(s,edits,reverse=False):
    for e in reversed(edits) if reverse else edits:
        a,b=(e["after"],e["before"]) if reverse else (e["before"],e["after"])
        need(bool(a) and s.count(a)==1,"unique exact anchor")
        s=s.replace(a,b,1)
    return s
def verify(recipe,store,helper,plan):
    need(recipe["pre"]=="e26b399d836e9adc1217aef570cced0d6c1d44b9" and recipe["post"]=="9f46f51c00a66ae9e4b5a023750a940f9b9c3f1a","exact recipe endpoints")
    need(blob(store)==recipe["pre"] and blob(helper)=="04c2a53df9a92049bb4a66a99f77076f7eee267a" and blob(plan)=="a96528466675b9643ddbae412b8ab050be9b349c","exact composed source inputs")
    s=store.decode("utf-8","strict");out=apply(s,recipe["edits"])
    need(blob(out.encode())==recipe["post"] and apply(out,recipe["edits"],True)==s,"exact source postimage/inverse")
    need(out.endswith(s[s.index("    func receive(_ urls:"):]),"receive/drain/download unchanged")
    old=s[s.index("    @discardableResult func recover(_ ids: Set<String>) -> Bool"):s.index("    func purge(_ book: OwnedVolume) -> Bool")]
    need(old in out,"synchronous recovery unchanged")
    i=s.index("            let previous = index",s.index("private func commitIndex"))
    j=s.index("            return true",i)
    need(s[i:j] in out,"original typed durable publication body")
    i=s.index("    private func invalidateImportedMembership");j=s.index("    private func requireLivePDF",i)
    need(s[i:j] in out,"typed membership/authority invalidation exact")
    i=s.index("        importedPurgeInFlight = true",s.index("    func purge(_ book: OwnedVolume)"))
    j=s.index("        do {",i)
    need(s[i:j] in out,"confirmed typed purge initial commit exact")
    i=s.index("        invalidateImportedLifetime(book.storageKey)",i)
    j=s.index("    func receive(_ urls:",i)
    need(s[i:j] in out,"purge lifetime/keys exact")
    return out
if __name__=="__main__":
    need(len(sys.argv)==5,"recipe, exact reconstructed Store, helper, plan")
    recipe=json.loads(Path(sys.argv[1]).read_bytes())
    verify(recipe,*(Path(p).read_bytes() for p in sys.argv[2:]))
    print("D04 D10 TYPED STAGE1 EXACT SOURCE REBIND; NO SWIFT OR APP")
