"""One real fresh owned D04 Files lease authority/nonce ACK; no launch/CLI."""
import copy
import json
import math
from pathlib import Path
import re
import time
import source as s
COL=("Library","Application Support","Collection")
PREF=("Library","Preferences",s.APP+".plist")
ORPHAN_PREFIX="d04-first-import-"
CALLBACK_PREFIX="d04-orphan-files-"
FORMAT="D04-FIRST-REQUEST-2"
TRACE="D04-FIRST-FILES-2"
def names_optional(tree,parts):
    try:return tree.names(parts)
    except FileNotFoundError:return set()
def optional(tree,parts,limit):
    if parts[-1] not in names_optional(tree,parts[:-1]):return None
    return tree.read(parts,limit)[0]
def leaf(tree,parts):
    raw,stamp=tree.read(parts,8<<20);return dict(bytes=raw,stamp=stamp)
def snapshot(tree,*,require_root=True,temp=None):
    """Read only Collection/catalog/prefs and known actual source leaves."""
    allnames=names_optional(tree,COL)
    if require_root:
        fd=tree.dir(COL)
        import os
        os.close(fd)
    if temp is not None:
        s.need(temp.startswith(".f04-owned-") and temp in allnames,"exact owned transient leaf")
        allnames.remove(temp)
    extra={n for n in allnames if n not in ("index.json","Incoming","PassageCache") and Path(n).suffix.lower() not in (".txt",".epub",".pdf",".docx")}
    s.need(not extra,"unexpected disposable collection leaf")
    if "PassageCache" in allnames:
        import os
        fd=tree.dir(COL+("PassageCache",));os.close(fd)
    originals={n:leaf(tree,COL+(n,)) for n in allnames if Path(n).suffix.lower() in (".txt",".epub",".pdf",".docx")}
    incoming={n:leaf(tree,COL+("Incoming",n)) for n in names_optional(tree,COL+("Incoming",))}
    return dict(catalog=optional(tree,COL+("index.json",),2<<20),
                prefs=optional(tree,PREF,4<<20),originals=originals,incoming=incoming)
def request_v2(c,raw,kind,phase,token):
    obj=c.parse(raw,2048)
    s.need(type(obj) is dict and set(obj)=={"phase","kind","token","nonce","epoch","schema","runnerPID","runnerBundle"}
          and obj["schema"]==FORMAT and obj["runnerBundle"]==s.RUNNER,"actual runner request v2 schema/bundle")
    pid=obj["runnerPID"];s.need(type(pid) is str and re.fullmatch("[1-9][0-9]{0,9}",pid) and int(pid)<=2147483647,"actual runner PID")
    projection={k:obj[k] for k in ("phase","kind","token","nonce","epoch")}
    projected=json.dumps(projection,sort_keys=True,separators=(",",":")).encode()
    return c.request(projected,phase,kind,token),int(pid),projected
def callback_v2(c,raw,event,bundle,token,since,end):
    obj=c.parse(raw,2048)
    s.need(type(obj) is dict and set(obj)=={"schema","token","bundle","pid","epoch","event","file","digest"} and all(type(x) is str for x in obj.values()),"exact actual callback schema")
    file="-" if event=="inventory" else c.FILENAME
    digest=c.sha(c.PAYLOAD) if event=="export" else "-"
    s.need((obj["schema"],obj["token"],obj["bundle"],obj["event"],obj["file"],obj["digest"])==(TRACE,token,bundle,event,file,digest),"actual callback identity")
    pid=obj["pid"];s.need(re.fullmatch("[1-9][0-9]{0,9}",pid) and int(pid)<=2147483647,"claimed callback PID")
    epoch=c.epoch(obj["epoch"]);s.need(since<=epoch<=end,"actual callback time")
    projected={**obj,"schema":"D04-FIRST-FILES-1"}
    return obj,int(pid),json.dumps(projected,sort_keys=True,separators=(",",":")).encode()
def orphan_bytes(c,plan):
    """No caller-provided arbitrary path or bytes. Existing pure donor contract."""
    s.need(plan["donor"]==c.PAYLOAD and plan["filename"]==c.sha(c.PAYLOAD)+".txt" and plan["kind"] in c.KINDS,"exact derived orphan leaf")
    expected=None if plan["kind"]=="missing" else c.PAYLOAD if plan["kind"]=="healthy" else c.corrupt(c.PAYLOAD)
    s.need(plan["orphan"]==expected,"exact bounded orphan content")
    return expected
def write_orphan(c,tree,plan,guard):
    """Scoped exclusive primitive only; caller supplies actual authority guard."""
    raw=orphan_bytes(c,plan)
    s.need(raw is not None,"absent scenario never creates")
    s.need(snapshot(tree)==plan["baseline"],"fresh unchanged root before orphan")
    name=plan["filename"]
    tree.exclusive(COL+(name,),raw,1024,guard_with_temp=guard)
    return c.armed(plan,snapshot(tree))
class Host:
    def __init__(self,repo,lease,kind,case,binaries,plugin,probe,probe_sha,since,deadline):
        n,fs,c=s.support(Path(repo).resolve())
        s.need(kind in c.KINDS and case==c.CASES[kind] and type(lease) is n.Lease,"exact actual fresh lease and sole XCTest case")
        self.n,self.fs,self.c=n,fs,c;self.kind=kind;self.case=case;self.since=since
        self.native=n.Native(lease,binaries,plugin,probe,probe_sha,since,deadline)
        self.donor=None
        try:
            self.donor=fs.Tree(self.native.paths[(s.DONOR,"data")])
            self.fresh=False;self.token=None;self.phase=0;self.evidence=[]
        except BaseException:self.close();raise
    def close(self):
        if self.donor is not None:self.donor.close()
        self.native.close()
    def _bindings(self,deadline):
        self.native.bindings(deadline);self.donor.verify()
    def preflight(self,deadline):
        s.need(not self.fresh and self.phase==0,"one host preflight")
        self._bindings(deadline)
        state=snapshot(self.native.data,require_root=False);cat=self.c.snapshot(state)
        s.need((cat is None or cat["volumes"]==[]) and not state["originals"] and not state["incoming"],"fresh app before launch")
        for tree in (self.native.data,self.native.runner,self.donor):
            s.need(not any(n.startswith((ORPHAN_PREFIX,CALLBACK_PREFIX)) for n in names_optional(tree,("Documents",))),"preexisting rendezvous")
        s.need(optional(self.donor,("tmp",self.c.FILENAME),1024) is None,"fresh donor before export")
        self.fresh=True
    def _donor(self):
        return self.donor.read(("tmp",self.c.FILENAME),1024)
    def _request(self,phase,temp=None):
        tree=self.native.runner
        folders={n for n in names_optional(tree,("Documents",)) if n.startswith(ORPHAN_PREFIX)}
        s.need(len(folders)==1,"exact one runner request folder")
        folder=next(iter(folders));token=self.c.uid(folder.removeprefix(ORPHAN_PREFIX))
        s.need(self.token is None or self.token==token,"runner token drift")
        parts=("Documents",folder)
        names=tree.names(parts)
        expected={"before-pick.request"} if phase=="before-pick" else {"before-pick.request","before-pick.ack","after-result.request"}
        if temp is not None:s.need(temp.startswith(".f04-owned-") and temp in names,"exact transient ACK leaf");names.remove(temp)
        s.need(names==expected,"actual exact runner request inventory")
        raw,stamp=tree.read(parts+(phase+".request",),2048)
        r,pid,projected=request_v2(self.c,raw,self.kind,phase,token)
        at=self.c.epoch(r["epoch"])
        s.need(self.since<=at<=time.time()+1 and abs(at-stamp[5]/1e9)<=5,"actual request time/stamp")
        return parts,token,raw,stamp,r,pid,projected
    def _callbacks(self,token,phase,end):
        result={}
        for bundle,tree,events in ((s.DONOR,self.donor,("export",)),
                                    (s.APP,self.native.data,("inventory",) if phase=="before-pick" else ("inventory","select"))):
            folder=("Documents",CALLBACK_PREFIX+token)
            prefix={n for n in names_optional(tree,("Documents",)) if n.startswith(CALLBACK_PREFIX)}
            s.need(prefix=={folder[-1]} and tree.names(folder)=={e+".json" for e in events},"exact callback inventory")
            for event in events:
                raw,stamp=tree.read(folder+(event+".json",),2048)
                obj,pid,projected=callback_v2(self.c,raw,event,bundle,token,self.since,end)
                s.need(abs(self.c.epoch(obj["epoch"])-stamp[5]/1e9)<=5,"actual callback time/stamp")
                result[event]=(raw,stamp,obj,pid,projected)
        s.need(self.c.epoch(result["export"][2]["epoch"])<=self.c.epoch(result["inventory"][2]["epoch"]),"actual export before app inventory")
        return result
    def _deadline(self,r,job):
        age=time.time()-self.c.epoch(r["epoch"]);s.need(-1<=age<65,"actual request cutoff")
        deadline=min(job,time.monotonic()+65-max(age,0))
        s.need(time.monotonic()<deadline,"owned ACK reserve")
        return deadline
    def _processes(self,req,cbs,deadline):
        self._bindings(deadline)
        ids={s.RUNNER:self.native.observe(req[5],deadline,s.RUNNER),
             s.APP:self.native.observe(cbs["inventory"][3],deadline,s.APP),
             s.DONOR:self.native.observe(cbs["export"][3],deadline,s.DONOR)}
        s.need(len({v[0] for v in ids.values()})==3,"distinct actual processes")
        for event,bundle in (("inventory",s.APP),("export",s.DONOR)):
            start=ids[bundle][1]+ids[bundle][2]/1e6
            s.need(start<=self.c.epoch(cbs[event][2]["epoch"]),"callback before actual process start")
        start=ids[s.RUNNER][1]+ids[s.RUNNER][2]/1e6
        s.need(start<=self.c.epoch(req[4]["epoch"]),"request before actual runner start")
        if "select" in cbs:s.need(cbs["select"][3]==ids[s.APP][0],"picker callback not same app process")
        return ids
    def _ack(self,req,deadline,phase,guard):
        parts=req[0];nonce=req[4]["nonce"].encode()
        def checked(temp):
            s.need(time.monotonic()<deadline,"ACK deadline")
            s.need(self._request(phase,temp)==req,"actual runner request changed")
            guard()
            s.need(self._request(phase,temp)==req,"actual runner request changed at ACK")
            s.need(time.monotonic()<deadline,"ACK reserve missed")
        self.native.runner.exclusive(parts+(phase+".ack",),nonce,128,guard_with_temp=checked)
        ack=self.native.runner.read(parts+(phase+".ack",),128)
        s.need(ack[0]==nonce and time.monotonic()<deadline,"actual ACK bytes/cutoff")
        return ack
    def before(self,job_deadline):
        s.need(self.fresh and self.phase==0,"exact single before checkpoint")
        req=self._request("before-pick");self.token=req[1];end=self.c.epoch(req[4]["epoch"])
        deadline=self._deadline(req[4],job_deadline)
        cbs=self._callbacks(self.token,"before-pick",end)
        pids=self._processes(req,cbs,deadline)
        donor=self._donor();baseline=snapshot(self.native.data)
        plan=self.c.before(self.kind,donor[0],baseline,req[6],cbs["export"][4],self.token,cbs["export"][3],self.since)
        def same_before(temp=None):
            s.need(self._request("before-pick")==req and self._callbacks(self.token,"before-pick",end)==cbs
                   and self._donor()==donor and self._processes(req,cbs,deadline)==pids,"before authority changed")
            s.need(snapshot(self.native.data,temp=temp)==baseline,"before state changed")
            s.need(self._request("before-pick")==req,"actual request changed before exclusive orphan")
            s.need(time.monotonic()<deadline,"orphan authority deadline")
        if self.kind=="missing":
            same_before();armed=self.c.armed(plan,snapshot(self.native.data))
        else:
            armed=write_orphan(self.c,self.native.data,plan,same_before)
        def ack_guard():
            s.need(self._callbacks(self.token,"before-pick",end)==cbs and self._donor()==donor
                   and self._processes(req,cbs,deadline)==pids and snapshot(self.native.data)==armed,"armed state/authority changed")
            self.c.armed(plan,armed)
        ack=self._ack(req,deadline,"before-pick",ack_guard)
        self.prior=dict(req=req,cbs=cbs,pids=pids,donor=donor,baseline=baseline,plan=plan,armed=armed,ack=ack)
        self.evidence.append(self.prior);self.phase=1
    def after(self,job_deadline):
        s.need(self.fresh and self.phase==1,"exact single after checkpoint")
        prior=self.prior;req=self._request("after-result");end=self.c.epoch(req[4]["epoch"]);deadline=self._deadline(req[4],job_deadline)
        s.need(req[0]==prior["req"][0] and req[5]==prior["req"][5],"runner identity changed")
        cbs=self._callbacks(self.token,"after-result",end);pids=self._processes(req,cbs,deadline)
        s.need(pids==prior["pids"] and all(cbs[k]==prior["cbs"][k] for k in ("inventory","export")),"actual process/callback changed")
        donor=self._donor();state=snapshot(self.native.data)
        s.need(donor==prior["donor"],"unchanged real donor bytes/stamp")
        result=self.c.after(prior["plan"],prior["armed"],state,donor[0],req[6],cbs["select"][4],cbs["select"][3])
        def check_prior():
            tree=self.native.runner;parts=prior["req"][0]
            s.need(tree.read(parts+("before-pick.request",),2048)==(prior["req"][2],prior["req"][3])
                   and tree.read(parts+("before-pick.ack",),128)==prior["ack"],"prior request/ack changed")
        check_prior()
        def ack_guard():
            check_prior()
            s.need(self._callbacks(self.token,"after-result",end)==cbs and self._processes(req,cbs,deadline)==pids
                   and self._donor()==donor and snapshot(self.native.data)==state,"actual final state/authority changed")
            self.c.after(prior["plan"],prior["armed"],state,donor[0],req[6],cbs["select"][4],cbs["select"][3])
        ack=self._ack(req,deadline,"after-result",ack_guard)
        self.evidence.append(dict(req=req,cbs=cbs,pids=pids,donor=donor,state=state,result=result,ack=ack));self.phase=2
        # Actual XCT result, strict cleanup, original/receipt absent here.
        return dict(scope="owned-state-ack-only",nativeAccepted=False)
