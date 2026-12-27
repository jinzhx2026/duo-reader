"""Dormant ordinary-phone B10 callback and persisted anchor checks."""
import json,math,plistlib,re
ORDER=(("normal","start"),("normal","returned"),("normal","reopened"),("quiet","start"),("quiet","returned"),("quiet","reopened"))
BOOK="reader.sample.mist"
BASIC={"ribbon","closing","covered","returning","returned"}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def number(v):
    need(type(v) in (int,float) and math.isfinite(v),"finite epoch required")
    return float(v)
def pairs(rows):
    out={}
    for k,v in rows:
        need(k not in out,"duplicate JSON key")
        out[k]=v
    return out
def json_data(raw):
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
def preference(raw,quiet):
    need(type(raw) is bytes and 0<len(raw)<=2<<20,"bounded preference bytes")
    obj=plistlib.loads(raw);need(type(obj) is dict,"preference dictionary")
    v=obj.get("desk.quiet",False);need(type(v) is bool and v is quiet,"actual quiet preference mismatch")
    data=obj.get(BOOK);need(type(data) is bytes and 0<len(data)<=1<<20,"actual saved book record missing")
    record=json_data(data)
    need(type(record) is dict and type(record.get("page")) is int and record["page"]==1 and (record.get("continuous") is None or record.get("continuous") is False),"actual fixed-page anchor mismatch")
    visited=record.get("visited")
    need(type(visited) is list and all(type(i) is int for i in visited) and {0,1}<=set(visited),"actual first and second page visits missing")
def selected(raw,since):
    need(type(raw) is bytes and 0<len(raw)<=2<<20,"bounded ledger bytes")
    rows=[];old=None;pid=None
    for line in raw.decode("utf8","strict").splitlines():
        f=line.split("\t",3);need(len(f)==4 and re.fullmatch("[1-9][0-9]{0,9}",f[0]),"invalid audit row")
        p=int(f[0]);u,e=number(float(f[1])),number(float(f[2]))
        need(u>=0 and e>=since and (old is None or (old[0]<u and old[1]<=e)),"stale or reordered audit")
        need(pid is None or p==pid,"mixed app processes");pid=p;old=(u,e)
        if f[3] in BASIC or f[3].startswith("b10-cover-"):rows.append((e,f[3]))
    need(pid is not None,"actual audit empty")
    return pid,rows
def tags(quiet):
    def mark(phase):
        return "b10-cover-"+phase+" book="+BOOK+" os=false uiKit=false quiet="+str(quiet).lower()+" reduced="+str(quiet).lower()
    return ["ribbon","closing",mark("start"),"covered",mark("static" if quiet else "motion"),mark("blend"),mark("seated"),"returning","returned"]
class Bridge:
    def __init__(self,since):
        self.since=number(since);self.rows=[];self.pid=None;self.raw=None;self.events=[]
    def accept(self,arm,stage,request,read_start,read_end,ledger,plist):
        i=len(self.rows);need(i<len(ORDER) and (arm,stage)==ORDER[i],"unexpected or repeated request")
        a,b,c=map(number,(request,read_start,read_end))
        need(self.since<=a<=b<=c<a+55 and (not self.rows or self.rows[-1][4]<a),"request/read chronology")
        need(self.raw is None or ledger==self.raw or ledger.startswith(self.raw+b"\n"),"audit prefix changed")
        pid,events=selected(ledger,self.since);need(self.pid in (None,pid),"app process changed")
        count=0 if i==0 else 1 if i<4 else 2
        expected=tags(False)*bool(count)+tags(True)*bool(count==2)
        need([t for _,t in events]==expected,"unexpected actual cover callback/policy sequence")
        need(all(e<=c for e,_ in events),"future audit row")
        if i in (1,4):
            start=self.rows[-1][2];new=events[-9:]
            need(start<=new[0][0] and new[-1][0]<=a,"actual callbacks outside close request")
        preference(plist,i>=2)
        self.rows.append((arm,stage,a,b,c));self.pid=pid;self.raw=ledger;self.events=events
    def finish(self,log):
        need(len(self.rows)==6,"incomplete bridge")
        marks=[]
        for line in log.splitlines():
            if line.startswith("B10_"):
                f=line.split();need(f[0] in ("B10_ARM","B10_TAP_CLOSE","B10_QUIET"),"unknown reserved UI marker")
                need(len(f)==(4 if f[0]=="B10_ARM" else 3),"invalid UI marker")
                marks.append((tuple(f[:-1]),number(float(f[-1]))))
        names=[("B10_QUIET","关闭"),("B10_ARM","normal","start"),("B10_TAP_CLOSE","normal"),("B10_ARM","normal","returned"),("B10_QUIET","开启"),("B10_ARM","normal","reopened"),("B10_ARM","quiet","start"),("B10_TAP_CLOSE","quiet"),("B10_ARM","quiet","returned"),("B10_ARM","quiet","reopened")]
        need([x for x,_ in marks]==names and all(a[1]<b[1] for a,b in zip(marks,marks[1:])),"actual UI marker order")
        need([t for m,t in marks if m[0]=="B10_ARM"]==[r[2] for r in self.rows],"UI/host request mismatch")
        need(self.rows[0][4]<=marks[2][1]<=self.events[0][0] and self.rows[3][4]<=marks[7][1]<=self.events[9][0],"actual taps outside ACK/callback window")
        return {"case":"B10QuietCoverUITests/testPhoneCoverQuietAndAnchor","phonePolicyObserved":True,"observedOSReduceMotion":False,"normalBranch":"motion","quietBranch":"static","anchor":2,"opticalEvidence":False,"systemSettingChanged":False,"physicalDeviceEvidence":False}
