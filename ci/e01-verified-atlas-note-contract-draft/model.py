#!/usr/bin/env python3
"""Synthetic process-local contract for future imported Atlas note editing.
Not an App implementation, proof issuer, file reader, parser or actual receipt.
"""
import copy
import hashlib
import json
from dataclasses import dataclass, replace

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError("duplicate key")
        result[k]=v
    return result
def encode(record):
    return json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def decode(raw):
    if type(raw) is not bytes: raise ValueError("record")
    v=json.loads(raw,object_pairs_hook=unique)
    if type(v) is not dict or set(v)!={"count","seen","extracts","notes","position","bookmarks"}:
        raise ValueError("record shape")
    if type(v["count"]) is not int or type(v["seen"]) is not list or type(v["notes"]) is not dict or type(v["extracts"]) is not dict:
        raise ValueError("record types")
    if any(type(i) is not int for i in v["seen"]): raise ValueError("seen")
    # Exact only the synthetic fixture schema, not Swift Codable.
    for k,x in v["extracts"].items():
        if not k.isdigit() or str(int(k))!=k or type(x) is not dict or set(x)!={"quote","revision","dwell","terms"}: raise ValueError("extract")
        if type(x["quote"]) is not str or type(x["terms"]) is not list or any(type(t) is not str for t in x["terms"]): raise ValueError("extract types")
    for k,n in v["notes"].items():
        if not k.isdigit() or str(int(k))!=k or type(n) is not dict or set(n)!={"quote","revision","text","important","subject","terms"}: raise ValueError("note")
        if type(n["quote"]) is not str or type(n["text"]) is not str or type(n["important"]) is not bool or n["subject"] is not None and type(n["subject"]) is not str or type(n["terms"]) is not list: raise ValueError("note types")
    return v

@dataclass(frozen=True)
class Source:
    data:bytes
    digest:str
    key:str
    title:str
    filename:str
    paragraphs:tuple
    store_epoch:int=1
    member:bool=True
    unlocked:bool=True
    # This models a caller's independently completed immutable snapshot check,
    # not a UI-issued credential. No actual EPUB/TXT parsing or file access.
    snapshot_verified:bool=True
    @property
    def revision(self): return "import-1:"+self.digest

def bundle(source,raw):
    if not source.member or not source.unlocked or not source.snapshot_verified or not source.title: return None
    if hashlib.sha256(source.data).hexdigest()!=source.digest or source.key!="owned."+source.digest: return None
    if source.filename not in (source.digest+".txt",source.digest+".epub"): return None
    try: record=decode(raw)
    except (ValueError,TypeError,KeyError,UnicodeError): return None
    if record["count"]!=len(source.paragraphs) or not record["seen"]: return None
    rows={}
    def exact(i,x):
        return 0<=i<len(source.paragraphs) and bool(x["quote"]) and x["quote"].encode()==source.paragraphs[i].encode() and x["revision"]==source.revision
    visits=set(record["seen"])
    for k,x in record["extracts"].items():
        i=int(k)
        if exact(i,x):
            rows[i]=source.paragraphs[i]
            if x["dwell"]==source.revision: visits.add(i)
    for k,n in record["notes"].items():
        i=int(k)
        if exact(i,n): rows[i]=source.paragraphs[i]
    # Mask as current CitationReview.eligible + AtlasSourceCheck visit condition.
    rows={i:q for i,q in rows.items() if i in visits and q}
    projected={}
    for i,q in rows.items():
        n=record["notes"].get(str(i))
        projected[i]={"full":q,"note":n if n and exact(i,n) else None}
    return record,projected

@dataclass(frozen=True)
class Ticket:
    nonce:int
    source:Source
    page:int
    raw:bytes
    full:bytes
    exact_old:object
    topic:object

class Session:
    """Synthetic single-owner actor model; not concurrent filesystem atomicity."""
    def __init__(self):
        self.serial=0
        self.active=None
    def cancel(self): self.active=None
    def begin(self,source,raw,page,visible_quote,topic=None):
        self.cancel()
        out=bundle(source,raw)
        if out is None: return None
        record,rows=out
        if type(page) is not int or page not in rows or type(visible_quote) is not bytes or rows[page]["full"].encode()!=visible_quote: return None
        n=record["notes"].get(str(page))
        # A stale private note may be present while the canonical row survives.
        if n is not None and rows[page]["note"] is None: return None
        if n is None and topic is not None and (type(topic) is not str or not topic or topic not in rows[page]["full"]): return None
        # Freeze all bytes; no trust in UI-supplied proof or projected record.
        self.serial+=1
        t=Ticket(self.serial,source,page,raw,visible_quote,copy.deepcopy(n),topic)
        self.active=t
        return t
    def commit(self,t,source,raw,*,text="",important=False,delete=False,cancelled=False):
        # The active ticket is single-use; reject stale/replayed/cancelled result.
        if t is None or t is not self.active: return None
        self.active=None
        if cancelled or source!=t.source or raw!=t.raw: return None
        out=bundle(source,raw)
        if out is None: return None
        record,rows=out
        i=t.page; k=str(i)
        if i not in rows or rows[i]["full"].encode()!=t.full: return None
        old=record["notes"].get(k)
        if old!=t.exact_old or (old is not None and rows[i]["note"] is None): return None
        if delete:
            if old is None: return None
            del record["notes"][k]
        else:
            if type(text) is not str or type(important) is not bool: return None
            text=text.strip()[:800] # Python character model, not Swift grapheme count.
            if not text and not important: return None
            q=rows[i]["full"]
            subj=old["subject"] if old is not None else t.topic
            if old is None and subj is not None and subj not in q: return None
            terms=[]
            for term in record["extracts"].get(k,{}).get("terms",[])+(old["terms"] if old else []):
                if type(term) is str and term and term in q and term not in terms:
                    terms.append(term)
                    if len(terms)==6: break
            record["notes"][k]={"quote":q,"revision":old["revision"] if old else source.revision,
                "text":text,"important":important,"subject":subj,"terms":terms}
        return encode(record) # Model observed post-bytes only, not disk durability.

def fixtures():
    paragraphs=("灯塔照着远处。河道绕过村庄。","café","远山")
    data="\n\n".join(paragraphs).encode()
    digest=hashlib.sha256(data).hexdigest()
    source=Source(data,digest,"owned."+digest,"合成书",digest+".txt",paragraphs)
    record={"count":3,"seen":[0],"extracts":{"0":{"quote":paragraphs[0],"revision":source.revision,
      "dwell":source.revision,"terms":["灯塔","河道"]}},"notes":{},"position":0,"bookmarks":[]}
    return source,record
def run():
    s,r=fixtures(); raw=encode(r); q=s.paragraphs[0].encode(); g=Session()
    checks=0
    def check(ok,label):
        nonlocal checks
        if not ok: raise AssertionError(label)
        print("PASS",label); checks+=1
    def ticket(rec=raw,src=s,topic="灯塔",page=0,quote=q):
        return g.begin(src,rec,page,quote,topic)
    t=ticket()
    check(t is not None,"fresh verified visited row ticket")
    written=g.commit(t,s,raw,text="我的笔记",important=True)
    check(written is not None,"fresh explicit write")
    new=decode(written); note=new["notes"]["0"]
    check(note["quote"].encode()==q and note["revision"]==s.revision and note["subject"]=="灯塔","fresh exact full-row proof")
    check(all(new[k]==r[k] for k in r if k!="notes"),"fresh no other field/visit/progress/extract mutation")
    check(g.commit(t,s,raw,text="重复") is None,"repeated ticket rejected")
    check(bundle(s,written)[1][0]["full"]==s.paragraphs[0] and "河道" in bundle(s,written)[1][0]["full"],"canonical row unrelated term survives")
    old=copy.deepcopy(new); old["notes"]["0"]["subject"]=None; oldraw=encode(old)
    t=ticket(oldraw,topic="河道"); changed=g.commit(t,s,oldraw,text="更新",important=False)
    check(changed is not None and decode(changed)["notes"]["0"]["subject"] is None,"valid existing nil preserved")
    check(decode(changed)["notes"]["0"]["revision"]==s.revision and decode(changed)["notes"]["0"]["quote"].encode()==q,"valid existing full proof retained")
    t=ticket(written); deleted=g.commit(t,s,written,delete=True)
    check(deleted is not None and decode(deleted)==r and 0 in bundle(s,deleted)[1],"explicit delete only annotation; independent extract survives")
    only=copy.deepcopy(new);only["extracts"]={};onlyraw=encode(only)
    t=ticket(onlyraw); deleted=g.commit(t,s,onlyraw,delete=True)
    check(deleted is not None and bundle(s,deleted)[1]=={},"note-only evidence deletion does not invent extract")
    stale=copy.deepcopy(new);stale["notes"]["0"]["revision"]=None;staleraw=encode(stale)
    check(bundle(s,staleraw)[1][0]["note"] is None and bundle(s,staleraw)[1][0]["full"]==s.paragraphs[0],"stale note private, independent canonical row persists")
    check(ticket(staleraw) is None,"stale old note editing refused")
    short=copy.deepcopy(new);short["notes"]["0"]["quote"]="灯塔照着远处。";short_raw=encode(short)
    check(ticket(short_raw) is None and bundle(s,short_raw)[1][0]["note"] is None,"short old quote cannot be recertified")
    # New canonical-equal different bytes in a valid synthetic row still reject mismatching UI bytes.
    cafe=copy.deepcopy(r);cafe["seen"]=[1];cafe["extracts"]={"1":{"quote":"café","revision":s.revision,"dwell":None,"terms":[]}}
    check(ticket(encode(cafe),topic=None,page=1,quote="cafe\u0301".encode()) is None,"canonical equivalent distinct bytes rejected")
    for label,src,record,page,quote,topic in [
      ("equal-length changed file",replace(s,data=s.data.replace(b"c",b"d",1)),raw,0,q,"灯塔"),
      ("unknown membership",replace(s,member=False),raw,0,q,"灯塔"),
      ("locked store",replace(s,unlocked=False),raw,0,q,"灯塔"),
      ("wrong key",replace(s,key="owned."+"a"*64),raw,0,q,"灯塔"),
      ("wrong filename",replace(s,filename="fake.txt"),raw,0,q,"灯塔"),
      ("missing title",replace(s,title=""),raw,0,q,"灯塔"),
      ("unverified snapshot",replace(s,snapshot_verified=False),raw,0,q,"灯塔"),
      ("wrong page",s,raw,2,q,"灯塔"),
      ("wrong full row bytes",s,raw,0,b"not full","灯塔"),
      ("new unrelated topic",s,raw,0,q,"山谷"),
      ("no committed seen record",s,encode({**r,"seen":[]}),0,q,"灯塔"),
      ("no eligible extract",s,encode({**r,"extracts":{}}),0,q,"灯塔"),
      ("invalid record bytes",s,b"{}broken",0,q,"灯塔"),
      ("wrong record count",s,encode({**r,"count":4}),0,q,"灯塔"),
    ]: check(ticket(record,src,topic,page,quote) is None,label)
    # Fresh visit v. additional exact dwell: seen must be nonempty, dwell must bind row.
    r2=copy.deepcopy(r);r2["extracts"]["1"]={"quote":"café","revision":s.revision,"dwell":None,"terms":[]}
    check(ticket(encode(r2),topic=None,page=1,quote="café".encode()) is None,"uncertified dwell no new row")
    r2["extracts"]["1"]["dwell"]=s.revision
    check(ticket(encode(r2),topic=None,page=1,quote="café".encode()) is not None,"verified dwell exact row with existing seen eligible")
    t=ticket(); changed=encode({**r,"position":2})
    check(g.commit(t,s,changed,text="更新") is None,"record bytes changed after admission")
    t=ticket(); check(g.commit(t,replace(s,store_epoch=2),raw,text="更新") is None,"store epoch changed")
    t=ticket(); check(g.commit(t,replace(s,unlocked=False),raw,text="更新") is None,"locked after admission")
    t=ticket(); check(g.commit(t,s,raw,text="更新",cancelled=True) is None,"cancelled after admission")
    t=ticket(); newer=ticket(); check(g.commit(t,s,raw,text="旧") is None and g.commit(newer,s,raw,text="新") is not None,"stale editor cannot commit")
    t=ticket(); check(g.commit(t,s,raw,text=" ",important=False) is None,"empty fresh save rejected")
    t=ticket(); check(g.commit(t,s,raw,delete=True) is None,"delete nonexistent note rejected")
    t=ticket(written); check(g.commit(t,s,written,text="",important=False) is None,"empty existing save not implicit delete")
    print(f"PASS {checks} synthetic controls; no actual UI, files or concurrency")

if __name__=="__main__":
    run()
