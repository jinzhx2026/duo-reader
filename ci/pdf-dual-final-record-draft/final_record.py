"""Read-only final receipt adjunct for fresh two-import PDF isolation only."""
import hashlib
import json
import plistlib
import re

A="a6b1ee916155dfbda20ab44d0231ee914ce64377f6dc7ff68bd93aabece73cf5"
B="44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2"
LIMIT=4<<20
def need(ok):
    if not ok: raise ValueError("PDF dual final record isolation")
class UniqueDict(dict):
    def __setitem__(self,key,value):
        need(key not in self)
        super().__setitem__(key,value)
def unique(rows):
    result={}
    for key,value in rows:
        need(key not in result)
        result[key]=value
    return result
def object_data(value):
    need(type(value) is bytes and 0<len(value)<=LIMIT)
    result=json.loads(value,object_pairs_hook=unique)
    need(type(result) is dict)
    return result
def check(raw):
    need(type(raw) is bytes and 0<len(raw)<=LIMIT)
    prefs=plistlib.loads(raw,dict_type=UniqueDict)
    need(isinstance(prefs,dict))
    expected={"owned."+x for x in (A,B)}
    # This is deliberately scoped to a fresh isolated installation with only
    # those two PDF imports. Existing user histories are NOT subject to it.
    need({k for k in prefs if k.startswith("owned.") and k.endswith(".pdf-v1")}==
         {k+".pdf-v1" for k in expected})
    need({k for k in prefs if re.fullmatch(r"owned\.[0-9a-f]{64}",k)}==expected)
    for digest,page,mode,points in ((A,2,False,22),(B,1,True,26)):
        key="owned."+digest
        anchor=object_data(prefs[key+".pdf-v1"])
        need(set(anchor)<={"page","reflow","points","line"} and
             type(anchor.get("page")) is int and anchor["page"]==page and
             anchor.get("reflow") is mode and type(anchor.get("points")) is int and anchor["points"]==points and
             (anchor.get("line") is None or type(anchor["line"]) is int and anchor["line"]>=0))
        record=object_data(prefs[key])
        # No notes, highlights, bookmarks, or flow-specific state is created
        # in the native test. Swift's JSONEncoder omits nil optionals.
        need(set(record)=={"page","bookmarks","visited"})
        need(type(record["page"]) is int and record["page"]==page)
        need(type(record["bookmarks"]) is list and not record["bookmarks"])
        seen=record["visited"]
        need(type(seen) is list and all(type(i) is int for i in seen)
             and len(seen)==page+1 and set(seen)==set(range(page+1)))
    return hashlib.sha256(raw).hexdigest()
def verify(data,dual):
    """Call only with verified fresh case/same installation and original dual module."""
    fixtures=dual.fixtures()
    need(tuple(x[0] for x in fixtures)==(A,B))
    path=data/"Library/Preferences/com.jin.duoreader.plist"
    before=dual.d09.evidence_file(path,LIMIT)
    flags=dual.library(data,fixtures)
    need(set(flags)=={"callback","byte_match","catalog","persisted_page_mode"}
         and all(v is True for v in flags.values()))
    raw=dual.d09.evidence_file(path,LIMIT)
    # Bracket the old collector's separate preference read. This catches
    # observed drift, not unobserved replacements; require frozen evidence.
    need(before==raw)
    return check(raw)
