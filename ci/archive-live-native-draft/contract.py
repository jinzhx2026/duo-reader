"""D10 positive native state-side contract ONLY; no host, receipt or optical claim."""
import hashlib,json,math,plistlib,re,uuid

STAGES=("imported","baseline","archived","restored","reopened")
TXT="落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
PARAS=tuple(TXT.decode().splitlines())
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def unique(rows):
    out={}
    for k,v in rows:
        need(k not in out,"duplicate JSON key");out[k]=v
    return out
def obj(raw,max_size):
    need(type(raw) is bytes and 0<len(raw)<=max_size,"invalid raw data")
    return json.loads(raw,object_pairs_hook=unique)
def number(x):
    need(type(x) in (int,float) and math.isfinite(x),"invalid time")
    return float(x)
def identity(value):
    need(type(value) is str and str(uuid.UUID(value)).upper()==value.upper(),"invalid UUID")
    return value.upper()
def request(raw,stage,bookid,seen,prior):
    r=obj(raw,1024)
    need(type(r) is dict and set(r)=={"name","nonce","time","bookID"} and r["name"]==stage,"request schema/order")
    token=identity(r["nonce"]);need(token not in seen,"duplicate nonce")
    need(type(r["time"]) is str,"request time")
    t=number(float(r["time"]));need(t>prior,"stale/out-of-order request")
    need(r["bookID"]==(bookid if stage in ("archived","restored","reopened") else ""),"actual batch/restore identity mismatch")
    seen.add(token);return t,r["nonce"]

def catalog_and_record(snapshot,stage,digest,donor_raw):
    need(set(snapshot)=={"catalog","prefs","originals"},"snapshot schema")
    cat=obj(snapshot["catalog"],2<<20)
    need(set(cat) in ({"groups","volumes","automatic"},{"groups","volumes","automatic","removed"}),"catalog schema")
    need(type(cat["groups"]) is list and type(cat["automatic"]) is bool,"catalog group/automatic")
    live,bin=cat["volumes"],cat.get("removed") or []
    need(type(live) is list and type(bin) is list and (cat.get("removed") in (None,[]) or type(cat.get("removed")) is list),"catalog history schema")
    if stage=="archived":
        need(live==[] and len(bin)==1,"not exactly one archived row")
        entry=bin[0]
        need(set(entry)=={"book","position","batch"} and type(entry["position"]) is int and entry["position"]==0,"archive row/position")
        identity(entry["batch"]);row=entry["book"]
    else:
        need(len(live)==1 and bin==[],"not exactly one live row and empty recycle")
        row=live[0]
    file=digest+".txt"
    need(all(row.get(k)==v for k,v in dict(id=digest,title="OrbitHarbor",file=file,source=None).items()),"catalog actual book identity")
    need(snapshot["originals"]=={file:donor_raw},"actual original missing/changed/additional file")
    rawprefs=snapshot["prefs"]
    need(type(rawprefs) is bytes and len(rawprefs)<=4<<20,"preferences bound")
    prefs=plistlib.loads(rawprefs) if rawprefs else {}
    key="owned."+digest
    if stage=="imported":
        need(not any(k.startswith("owned.") for k in prefs),"preexisting reading state")
        return cat,row,None,None
    need({k for k in prefs if k.startswith("owned.")}=={key,key+".paragraph"},"unexpected reading identity")
    raw=prefs[key];rec=obj(raw,4<<20)
    need(type(prefs[key+".paragraph"]) is int and prefs[key+".paragraph"]==1 and type(rec["page"]) is int and rec["page"]==1
         and type(rec["paragraphCount"]) is int and rec["paragraphCount"]==2,"actual persisted semantic anchor")
    need(type(rec.get("visited")) is list and rec["visited"]==[1],"actual visited source")
    need(rec.get("annotations") in (None,{}),"unexpected seeded/private note")
    extracts=rec.get("extracts")
    need(type(extracts) is list and 1<=len(extracts)<=2,"actual dwell capture")
    seen=set();rev="import-1:"+digest
    for entry in extracts:
        i=entry.get("index")
        need(type(i) is int and i in (0,1) and i not in seen and entry.get("text")==PARAS[i]
             and entry.get("capturedRevision")==rev and entry.get("dwellRevision")==rev,"actual exact revision-bound dwell")
        seen.add(i)
    need(1 in seen,"missing nonzero target dwell")
    return cat,row,raw,rec

def verify_prefix(snapshots,requests,callbacks,donor_raw,*,since):
    """Caller must read actual native device/app state and logs independently.
    Validate each exact chronological prefix before any real nonce ACK.
    """
    need(type(donor_raw) is bytes and donor_raw==TXT,"actual donor payload bytes")
    digest=sha(donor_raw)
    stages=tuple(snapshots)
    need(1<=len(stages)<=len(STAGES) and stages==STAGES[:len(stages)] and tuple(requests)==stages,"checkpoint order")
    seen=set();prior=number(since);nonces={}
    baseline_raw=None;baseline_rec=None;catalog_static=None;book=None
    for stage in stages:
        t,nonce=request(requests[stage],stage,digest,seen,prior)
        nonces[stage]=nonce;prior=t
        if stage=="imported":
            need(type(callbacks) is list and len(callbacks)==2,"missing/duplicate actual donor/reader callbacks")
            expected=[("com.jin.orbitcourier","export","OrbitHarbor.txt",digest),("com.jin.duoreader","select","OrbitHarbor.txt","-")]
            prev=number(since)
            for row,expect in zip(callbacks,expected):
                need(type(row) is dict and set(row)=={"bundle","event","file","digest","time"},"actual callback schema")
                need((row["bundle"],row["event"],row["file"],row["digest"])==expect,"actual callback identity")
                stamp=number(row["time"]);need(prev<=stamp<=t,"stale/reordered callback");prev=stamp
        cat,row,raw,rec=catalog_and_record(snapshot=snapshots[stage],stage=stage,digest=digest,donor_raw=donor_raw)
        static=(cat["groups"],cat["automatic"])
        if stage=="imported":book=row;catalog_static=static
        else:need(book==row and catalog_static==static,"archive/recover changed exact book metadata or groups")
        if stage=="baseline":baseline_raw=raw;baseline_rec=rec
        elif stage in ("archived","restored"):
            need(raw==baseline_raw,"archive/recover changed exact serialized reading record")
        elif stage=="reopened":
            # Normal reader reopening may refresh an exact dwell. The prior
            # record MUST already have been byte-identical through restore.
            need({k:v for k,v in rec.items() if k!="extracts"}=={k:v for k,v in baseline_rec.items() if k!="extracts"},
                 "normal reopen changed prior semantic record")
    return dict(bookID=digest,stages=len(stages),nonces=nonces)

def verify_sequence(snapshots,requests,acks,callbacks,donor_raw,*,since):
    result=verify_prefix(snapshots,requests,callbacks,donor_raw,since=since)
    need(tuple(snapshots)==STAGES and tuple(acks)==STAGES,"incomplete actual checkpoints")
    for stage,nonce in result["nonces"].items():
        need(acks[stage]==nonce.encode(),"actual runner ACK mismatch")
    return {"scope":"positive-archive-restore-state-contract-only","checkpoints":len(STAGES),
            "semanticAnchor":1,"visual":"not-evaluated","digestTamperRejection":"not-evaluated","receipt":"not-created"}
