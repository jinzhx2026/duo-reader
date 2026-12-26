"""Independent passive D06 runtime evidence component; not native acceptance."""
import argparse,math,os,re,stat,uuid
from pathlib import Path
LIMIT=8<<20
STAGES=("before","denied","english","reopened","recheck")
MARKS=("permission-tap","native-deny-tap","first-close-tap","first-close-returned","second-close-tap","second-close-returned")
FIELDS={"auth","phase","ready","net","mainland","country","checking","request","instance","session","generation"}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def number(x):
    v=float(x);need(math.isfinite(v) and v>0,"invalid observed time");return v
def state(raw):
    rows=raw.split(";");out={}
    for r in rows:
        p=r.split("=",1);need(len(p)==2 and p[0] not in out,"bad or duplicate passive field");out[p[0]]=p[1]
    need(set(out)==FIELDS,"wrong passive fields")
    need(out["auth"] in ("notDetermined","denied") and out["net"] in ("online","offline","unknown"),"unexpected native authorization/network")
    for k in ("phase","ready","mainland","country","checking","request"):need(out[k] in ("true","false"),"invalid actual bool")
    try:need(str(uuid.UUID(out["instance"])).upper()==out["instance"],"invalid native observer identity")
    except ValueError:raise RuntimeError("invalid observer UUID")
    for k in ("session","generation"):
        need(re.fullmatch(r"[1-9][0-9]{0,11}",out[k]) is not None,"invalid observed session/generation");out[k]=int(out[k])
    need(all(out[k]=="false" for k in ("country","checking","request")),"unexpected real location request or retained fix")
    return out
def validate(log,audit):
    rows={};marks={}
    for line in log.splitlines():
        m=re.fullmatch(r"\s*D06_PERMISSION_STATE (\w+) ([0-9.]+) (\S+) (\S+)\s*",line)
        if m:
            name,t,scope,raw=m.groups();need(name in STAGES and name not in rows,"unexpected or duplicate UI stage")
            v=state(raw);need(v["auth"]==("notDetermined" if name=="before" else "denied"),"wrong actual OS authorization")
            need(v["phase"]==v["ready"]=="true" and v["net"]!="unknown","real storefront/network incomplete")
            expected="中国大陆" if v["net"]=="online" and v["mainland"]=="true" else "本地典藏"
            need(scope==expected,"denied region expanded")
            rows[name]=(number(t),scope,v)
        m=re.fullmatch(r"\s*D06_PERMISSION_MARK ([a-z-]+) ([0-9.]+)\s*",line)
        if m:
            name,t=m.groups();need(name in MARKS and name not in marks,"unexpected or duplicate action")
            marks[name]=number(t)
    need(set(rows)==set(STAGES) and set(marks)==set(MARKS),"missing actual UI stages/actions")
    chain=[rows["before"][0],marks["permission-tap"],marks["native-deny-tap"],rows["denied"][0],rows["english"][0],marks["first-close-tap"],marks["first-close-returned"],rows["reopened"][0],rows["recheck"][0],marks["second-close-tap"],marks["second-close-returned"]]
    need(chain==sorted(set(chain)),"wrong native UI action order")
    a,b,c,d,e=[rows[n][2] for n in STAGES]
    need(b["instance"]==c["instance"] and b["session"]==c["session"] and b["net"]==c["net"] and b["mainland"]==c["mainland"] and rows["denied"][1]==rows["english"][1],"language changed actual observed scope")
    need(d["instance"]!=c["instance"] or d["session"]>c["session"],"source session reused after close")
    need(d["instance"]==e["instance"] and d["session"]==e["session"] and e["generation"]>d["generation"],"actual denied recheck not new generation")
    events=[]
    for line in audit.splitlines():
        fields=line.split("\t",3)
        if len(fields)!=4:continue
        pid,uptime,epoch,label=fields
        if label.startswith("D06_PERMISSION_CLOSE ") or label in ("D06-return-action-true","D06-store-disappeared"):
            need(re.fullmatch(r"[1-9][0-9]{0,10}",pid) is not None,"invalid actual process")
            events.append((int(pid),number(uptime),number(epoch),label))
    need(len({x[0] for x in events})==1,"source close not bound to same actual process")
    closes=[x for x in events if x[3].startswith("D06_PERMISSION_CLOSE ")]
    returns=[x for x in events if x[3]=="D06-return-action-true"]
    disappears=[x for x in events if x[3]=="D06-store-disappeared"]
    need(len(closes)==len(returns)==len(disappears)==2,"missing/repeated actual close-route audit")
    for i,(label,prior) in enumerate((("first-close",c),("second-close",e))):
        close,ret,dis=closes[i],returns[i],disappears[i]
        v=state(close[3].split(" ",1)[1])
        need(v["auth"]=="denied" and v["phase"]==v["ready"]==v["mainland"]=="false" and v["net"]=="unknown","close retained source state")
        need(v["instance"]==prior["instance"] and v["session"]>prior["session"] and v["generation"]>prior["generation"],"actual close did not revoke session")
        need(marks[label+"-tap"]<close[2]<=ret[2]<=dis[2]<=marks[label+"-returned"] and close[1]<=ret[1]<=dis[1],"actual sync clear-before-dismiss order")
    return "D06_PERMISSION_EVIDENCE_COMPONENT_OK_NATIVE_RUNNER_STILL_REQUIRED"
def read(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=LIMIT,"unsafe evidence")
        raw=f.read(LIMIT+1);b=os.fstat(f.fileno());need(len(raw)==a.st_size==b.st_size and a.st_mtime_ns==b.st_mtime_ns and a.st_ctime_ns==b.st_ctime_ns,"changed evidence")
        return raw.decode("utf-8","strict")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--log",type=Path,required=True);p.add_argument("--audit",type=Path,required=True);a=p.parse_args()
    print(validate(read(a.log),read(a.audit)))
