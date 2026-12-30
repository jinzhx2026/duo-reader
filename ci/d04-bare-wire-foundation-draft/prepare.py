"""Source assembly and private Swift-output cross-language wire gate."""
import base64,hashlib,json,subprocess,sys
from pathlib import Path
BASE="e2998f361679f2b387f6186517b1aca976314642"
STOCK="523db497f38d35e92b6376ee8553f51204928efb"
PREFIX="a170912be06d9e5d1dc3c209ee3c03662f8298c5"
MODEL="1450adfbb1a3ad29edbfde5216f1830c160ce48f"
DONOR="8c854b947ab8c341309da3a0a318f39e1aa275e0"
FIXTURE="bab39f423900ba1f717f495b598f8b85bb829fe5"
PREFLIGHT="14908803dcd581e4c9195894ac6f21c4dc0ddd12"
def need(ok):
    if not ok:raise ValueError("D04 bare wire gate HOLD")
def blob(b):return hashlib.sha1(("blob %d"%len(b)).encode()+b"\0"+b).hexdigest()
def assemble(repo,out,here):
    repo=repo.resolve(strict=True);out=out.resolve()
    need(not out.exists() and not out.is_relative_to(repo))
    def get(path,pin):
        b=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"show",BASE+":"+path],timeout=20)
        need(blob(b)==pin);return b
    donor=json.loads(get("ci/d04-local-first-admission-draft/recipe.json",DONOR))["catalog"]
    need((donor["input"],donor["prefix"],donor["output"])==(STOCK,PREFIX,MODEL)
         and donor["path"]=="DuoReader/CollectionStore.swift" and len(donor["edits"])==3)
    stock=get(donor["path"],STOCK);boundary=donor["boundary"].encode()
    need(stock.count(boundary)==1)
    original=stock.split(boundary)[0]+b"\n";need(blob(original)==PREFIX)
    value=original;inverse=[]
    for old,new in donor["edits"]:
        a,b=old.encode(),new.encode();need(value.count(a)==1);i=value.index(a)
        value=value[:i]+b+value[i+len(a):];inverse.append((i,a,b))
    need(blob(value)==MODEL)
    restore=value
    for i,a,b in reversed(inverse):
        need(restore[i:i+len(b)]==b);restore=restore[:i]+a+restore[i+len(b):]
    need(restore==original)
    swift=(here/"BareCollectionWireChecks.swift").read_bytes();need(blob(swift)==FIXTURE)
    pre=get("ci/d04-canonical-bare-index-preflight-draft/preflight.py",PREFLIGHT)
    out.mkdir(mode=0o700)
    for n,b in (("CollectionModel.swift",value),("BareCollectionWireChecks.swift",swift),("preflight.py",pre)):
        (out/n).write_bytes(b)
    print("D04_BARE_WIRE_SOURCE_ONLY_OK")

LABELS=("empty_omitted","two_sources","removed_null","null_reencoded_omitted","removed_empty_array",
        "archive","archive_deleted_group","recover","unknown_root_hold","unknown_root_reencoded",
        "unknown_nested_hold","unknown_nested_reencoded","legacy_filename_hold")
def verify(path):
    # A private fixed-size synthetic result only, never log raw records.
    pre=(path/"preflight.py").read_bytes();need(blob(pre)==PREFLIGHT)
    import types
    mod=types.ModuleType("pinned_preflight");sys.modules[mod.__name__]=mod
    exec(compile(pre,"pinned_preflight.py","exec"),mod.__dict__)
    body=sys.stdin.buffer.read(524289);need(len(body)<=524288)
    lines=body.splitlines();need(len(lines)==14 and lines[-1]==b"D04_STOCK_WIRE_SWIFT_ONLY_OK records=13")
    a,b="a"*64,"b"*64;d={}
    for expected,line in zip(LABELS,lines[:-1]):
        parts=line.split(b" ");need(len(parts)==2 and parts[0]==expected.encode())
        raw=base64.b64decode(parts[1],validate=True)
        need(base64.b64encode(raw)==parts[1])
        if expected.endswith("_hold"):
            try:mod.bare(raw)
            except mod.Refused:pass
            else:raise ValueError("D04 strict lexical HOLD expected")
        else:
            ids=mod.bare(raw);need(ids==(frozenset() if expected=="empty_omitted" else frozenset({a,b})))
        d[expected]=json.loads(raw)
    two=d["two_sources"];need([v["id"] for v in two["volumes"]]==[a,b])
    need(two["volumes"][0]["title"].encode()=="潮汐e\u0301👩‍🚀".encode()
         and "source" not in two["volumes"][0] and two["volumes"][1]["source"]["page"]=="https://example.invalid/book")
    need("removed" not in d["empty_omitted"] and "removed" not in two
         and d["removed_null"]["removed"] is None and "removed" not in d["null_reencoded_omitted"]
         and d["removed_empty_array"]["removed"]==[])
    for n in ("archive","archive_deleted_group"):
        need([v["id"] for v in d[n]["volumes"]]==[a] and d[n]["removed"][0]["book"]["id"]==b
             and d[n]["removed"][0]["position"]==1)
    need([v["id"] for v in d["recover"]["volumes"]]==[a,b] and d["recover"]["removed"]==[]
         and d["recover"]["volumes"][1]["group"]=="inbox" and d["recover"]["volumes"][1]["manual"] is False)
    need(d["unknown_root_hold"]["futureControl"]=={"opaque":3}
         and "futureControl" not in d["unknown_root_reencoded"]
         and d["unknown_nested_hold"]["volumes"][0]["futureNote"]=="do-not-drop"
         and "futureNote" not in d["unknown_nested_reencoded"]["volumes"][0]
         and d["legacy_filename_hold"]["volumes"][0]["file"]=="legacy.txt")
    print("D04_BARE_WIRE_FOUNDATION_LEXICAL_ONLY_OK positive=10 held=3 production=NOT_TESTED")
if __name__=="__main__":
    need(len(sys.argv) in (3,4))
    if sys.argv[1]=="prepare":
        need(len(sys.argv)==4);assemble(Path(sys.argv[2]),Path(sys.argv[3]),Path(__file__).resolve().parent)
    elif sys.argv[1]=="verify":
        need(len(sys.argv)==3);verify(Path(sys.argv[2]))
    else:need(False)
