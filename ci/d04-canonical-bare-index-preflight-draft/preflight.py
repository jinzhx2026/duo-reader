"""Read-only bare CollectionIndex image relation review. No filesystem access or owner authority."""
from dataclasses import dataclass
import json,re

# Offline fixture bound only; production size/shape/canonical owner needs review.
LIMIT=4*1024*1024
FORMATS=(".txt",".epub",".pdf",".docx")
class Refused(ValueError):pass
def need(ok):
    if not ok:raise Refused("bare catalog preflight withheld")
def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out);out[k]=v
    return out
def no_constant(_):raise Refused("nonfinite")
def text(v):
    # Refuse escaped lone surrogate, do not normalize any Unicode.
    need(type(v) is str and not any(0xd800<=ord(c)<=0xdfff for c in v))
def keys(d,required,optional=()):
    need(type(d) is dict and set(required)<=set(d)<=set(required)|set(optional))
def seq(v):need(type(v) is list)
def texts(v):seq(v);[text(x) for x in v]
def string_fields(d,names):
    for k in names:text(d[k])

def volume(d):
    keys(d,("id","title","author","file","hints","group","manual"),("source",))
    string_fields(d,("id","title","author","file","hints","group"))
    need(re.fullmatch(r"[A-Za-z0-9._-]{1,128}",d["group"]) is not None
         and re.fullmatch("[0-9a-f]{64}",d["id"]) is not None
         and d["file"] in {d["id"]+x for x in FORMATS} and type(d["manual"]) is bool)
    source=d.get("source")
    if source is not None:
        keys(source,("title","author","site","page","download","rights"))
        string_fields(source,("title","author","site","page","download","rights"))
    # This is lexical shape only, not verified source URL or actual archive identity.
    return d["id"]

def bare(raw):
    need(type(raw) is bytes and 0<len(raw)<=LIMIT)
    try:
        d=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_constant=no_constant)
        keys(d,("groups","volumes","automatic"),("removed",))
        need(type(d["automatic"]) is bool)
        seq(d["groups"]);seq(d["volumes"])
        groups=set()
        for g in d["groups"]:
            keys(g,("id","name","words"));string_fields(g,("id","name"));texts(g["words"])
            need(re.fullmatch(r"[A-Za-z0-9._-]{1,128}",g["id"]) is not None and g["id"] not in groups);groups.add(g["id"])
        need("inbox" in groups)
        ids=set()
        for v in d["volumes"]:
            k=volume(v);need(k not in ids and v["group"] in groups);ids.add(k)
        removed=d.get("removed")
        if removed is not None:
            seq(removed)
            for entry in removed:
                keys(entry,("book","position","batch"))
                need(type(entry["position"]) is int and 0<=entry["position"]<=2**63-1)
                text(entry["batch"])
                need(re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",entry["batch"]) is not None)
                k=volume(entry["book"]);need(k not in ids);ids.add(k)
        return frozenset(ids)
    except (UnicodeError,ValueError,TypeError,KeyError,RecursionError) as e:
        if isinstance(e,Refused):raise
        raise Refused("bare catalog rejected") from None

# All identities below are already observed by a future independently admitted
# physical root/FD owner; constructing this value is not a proof or permission.
@dataclass(frozen=True)
class Observed:
    epoch:str
    generation:int
    root:tuple
    member:object       # absent: None; present: exact dev/inode/stamp tuple
    raw:object          # absent: None; present: exact immutable raw bytes
@dataclass(frozen=True)
class GenesisGrant:
    epoch:str
    root:tuple
    installation_fresh:bool
    catalogue_never_published:bool
    verified_inventory_empty:bool
    no_unresolved_stage:bool
@dataclass(frozen=True)
class OwnerState:
    epoch:str
    owner_current:bool
    drain_idle:bool
    purge_idle:bool
    no_other_final_writer:bool

def identity(v,n):
    need(type(v) is tuple and len(v)==n and all(type(x) is int and x>=0 for x in v))
    need(v[0]>0 and v[1]>0)
def observed(o):
    need(type(o) is Observed and type(o.epoch) is str and 0<len(o.epoch)<=128
         and type(o.generation) is int and 0<=o.generation<=2**63-1)
    identity(o.root,2)
    if o.member is None:
        need(o.raw is None)
        return
    identity(o.member,4)
    bare(o.raw)

def preflight(expected,actual,state,grant=None):
    """Exact equality relation only. The real no-await owner is still missing."""
    observed(expected);observed(actual)
    need(type(state) is OwnerState and state.epoch==expected.epoch
         and all(x is True for x in (state.owner_current,state.drain_idle,state.purge_idle,state.no_other_final_writer)))
    need(expected==actual)
    if expected.member is None:
        need(expected.generation==0 and type(grant) is GenesisGrant
             and (grant.epoch,grant.root)==(expected.epoch,expected.root)
             and all(x is True for x in (grant.installation_fresh,grant.catalogue_never_published,
                                         grant.verified_inventory_empty,grant.no_unresolved_stage)))
        return "genesis-context-only"
    need(grant is None)
    return "current-context-only"
