"""Pure state contract for future verified disposable host; NO mutation or ACK."""
import copy
import hashlib
import json
import math
import plistlib
import re
import stat
import uuid
DONOR="com.jin.orbitcourier"
APP="com.jin.duoreader"
FILENAME="OrbitHarbor.txt"
PAYLOAD="落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
KINDS=("missing","healthy","corrupt")
CASES={"missing":"DuoReaderUITests/D04FirstImportFilesTests/testFirstImportAbsentTXT",
       "healthy":"DuoReaderUITests/D04FirstImportFilesTests/testExactOrphanTXT",
       "corrupt":"DuoReaderUITests/D04FirstImportFilesTests/testCorruptOrphanTXT"}
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def unique(rows):
    d={}
    for k,v in rows:need(k not in d,"duplicate JSON key");d[k]=v
    return d
def parse(raw,limit):
    need(type(raw) is bytes and 0<len(raw)<=limit,"bounded private bytes")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
def uid(s):
    need(type(s) is str and re.fullmatch("[A-F0-9]{8}(?:-[A-F0-9]{4}){3}-[A-F0-9]{12}",s) and str(uuid.UUID(s)).upper()==s,"actual canonical UUID")
    return s
def epoch(v):
    need(type(v) is str and len(v)<=40,"actual epoch string")
    x=float(v);need(math.isfinite(x) and x>0,"finite actual epoch");return x
def request(raw,phase,kind,token):
    x=parse(raw,2048)
    need(type(x) is dict and set(x)=={"phase","kind","token","nonce","epoch"} and (x["phase"],x["kind"],x["token"])==(phase,kind,token),"exact actual runner request")
    uid(x["token"]);uid(x["nonce"]);epoch(x["epoch"]);return x
def callback(raw,event,token,pid,begin,end,donor):
    x=parse(raw,2048);need(type(x) is dict and set(x)=={"schema","token","bundle","pid","epoch","event","file","digest"} and all(type(v) is str for v in x.values()),"exact actual callback fields")
    need(type(pid) is int and 0<pid<=2147483647 and x["pid"]==str(pid),"independently owned process PID")
    expected=(DONOR,sha(donor)) if event=="export" else (APP,"-")
    need((x["schema"],x["token"],x["event"],x["file"],x["bundle"],x["digest"])==("D04-FIRST-FILES-1",token,event,FILENAME,*expected),"actual callback identity")
    need(begin<=epoch(x["epoch"])<=end,"callback outside actual request window")
    return x
def item(raw):
    need(type(raw) is dict and set(raw)=={"bytes","stamp"} and type(raw["bytes"]) is bytes and 0<len(raw["bytes"])<=8<<20,"bounded actual original")
    st=raw["stamp"];need(type(st) in (tuple,list) and len(st)==7 and all(type(v) is int for v in st) and st[0]>=0 and st[1]>0 and stat.S_ISREG(st[2]) and st[3]==1 and st[4]==len(raw["bytes"]) and st[5]>0 and st[6]>0,"actual regular single-link stat stamp")
    return raw["bytes"]
def catalog(raw):
    if raw is None:return None
    x=parse(raw,2<<20)
    need(type(x) is dict and {"groups","volumes","automatic"}<=set(x)<={"groups","volumes","automatic","removed"} and type(x["automatic"]) is bool and type(x["volumes"]) is list and x.get("removed") in (None,[]),"exact no archived state catalog")
    groups=x["groups"];need(type(groups) is list and len(groups)>0 and all(type(g) is dict and set(g)=={"id","name","words"} and type(g["id"]) is type(g["name"]) is str and type(g["words"]) is list and all(type(w) is str for w in g["words"]) for g in groups),"actual group inventory")
    ids=[g["id"] for g in groups];need(len(ids)==len(set(ids)) and "inbox" in ids,"valid groups")
    return x
def prefs(raw):
    if raw is None:return
    need(type(raw) is bytes and 0<len(raw)<=4<<20,"bounded actual preferences")
    x=plistlib.loads(raw);need(type(x) is dict and not any(k.startswith("owned.") for k in x),"no seeded or written reading records")
def snapshot(x):
    need(type(x) is dict and set(x)=={"catalog","prefs","originals","incoming"} and type(x["originals"]) is type(x["incoming"]) is dict,"exact read-only snapshot")
    cat=catalog(x["catalog"]);prefs(x["prefs"])
    for group in ("originals","incoming"):
        need(len(x[group])<=1,"fresh single-donor case inventory")
        for name,v in x[group].items():need(type(name) is str and "/" not in name and "\0" not in name,"safe source leaf");item(v)
    return cat
def corrupt(donor):
    need(donor==PAYLOAD,"actual exact donor payload")
    raw=donor.replace("落".encode(),"涨".encode(),1)
    need(raw!=donor and len(raw)==len(donor),"exact same-length corruption")
    raw.decode("utf8","strict");return raw
def before(kind,donor,state,req_raw,export_raw,token,donor_pid,since):
    """Read-only contract; returns desired synthetic orphan content, NOT authority to write."""
    need(kind in KINDS and donor==PAYLOAD and math.isfinite(since) and since>0,"exact one genuine donor")
    cat=snapshot(state);need((cat is None or cat["volumes"]==[]) and not state["originals"] and not state["incoming"],"fresh empty catalog and original/incoming inventory")
    req=request(req_raw,"before-pick",kind,token)
    export=callback(export_raw,"export",token,donor_pid,since,epoch(req["epoch"]),donor)
    expected=sha(donor)+".txt"
    return dict(kind=kind,token=token,donor=donor,filename=expected,
                orphan=None if kind=="missing" else donor if kind=="healthy" else corrupt(donor),
                baseline=copy.deepcopy(state),request=req,export=export)
def armed(plan,state):
    """Host must prove only its deliberately introduced leaf, no catalog writes."""
    snapshot(state)
    begin=plan["baseline"]
    need(all(state[k]==begin[k] for k in ("catalog","prefs","incoming")),"no catalog/prefs/incoming state injection")
    if plan["orphan"] is None:need(not state["originals"],"absent branch remains absent")
    else:
        need(set(state["originals"])=={plan["filename"]} and item(state["originals"][plan["filename"]])==plan["orphan"],"exact introduced disposable orphan")
    return copy.deepcopy(state)
def after(plan,armed_state,state,donor_again,req_raw,select_raw,app_pid):
    """Pure validation of captured bytes/claims; not actual host identity/ACK."""
    armed(plan,armed_state);cat=snapshot(state)
    need(donor_again==plan["donor"],"actual donor unchanged")
    req=request(req_raw,"after-result",plan["kind"],plan["token"])
    prior=plan["request"]
    need(req["nonce"]!=prior["nonce"] and epoch(prior["epoch"])<epoch(req["epoch"]),"distinct ordered actual requests")
    select=callback(select_raw,"select",plan["token"],app_pid,epoch(prior["epoch"]),epoch(req["epoch"]),donor_again)
    need(set(state["originals"])=={plan["filename"]},"one exact destination")
    original=state["originals"][plan["filename"]]
    if plan["kind"] in ("healthy","corrupt"):
        need(original==armed_state["originals"][plan["filename"]],"existing orphan bytes/inode/stamp unchanged")
    else:need(item(original)==donor_again,"exact newly published donor")
    if plan["kind"]=="corrupt":
        need(state["catalog"]==plan["baseline"]["catalog"] and (cat is None or cat["volumes"]==[]),"corrupt orphan never published")
        need(len(state["incoming"])==1,"valid staged donor retained")
        name,source=next(iter(state["incoming"].items()))
        need(name.endswith("-"+FILENAME),"exact staged donor name")
        uid(name[:-len("-"+FILENAME)])
        need(item(source)==donor_again,"actual staged bytes retained")
    else:
        need(cat is not None and len(cat["volumes"])==1 and not state["incoming"],"one live book and staged input consumed")
        row=cat["volumes"][0]
        need(type(row) is dict and row.get("id")==sha(donor_again) and row.get("file")==plan["filename"] and row.get("title")=="OrbitHarbor"
             and row.get("source") is None and row.get("manual") is False and row.get("group") in {g["id"] for g in cat["groups"]},"exact actual catalog identity")
        previous=catalog(plan["baseline"]["catalog"])
        if previous is not None:need(cat["groups"]==previous["groups"] and cat["automatic"]==previous["automatic"],"unrelated catalog settings unchanged")
    return dict(scope="state-contract-only",kind=plan["kind"],sourceSHA256=sha(donor_again),callback=select,hostIdentityProven=False,nativeAccepted=False)
