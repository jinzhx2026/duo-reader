"""Synthetic recorded state only. No device, actual ACK, or filesystem evidence."""
from pathlib import Path
import copy,sys,unittest
import state_replay as r
REPO=Path(sys.argv.pop(1)).resolve()
TOKEN="12345678-1234-4ABC-8DEF-123456789ABC"
NONCES=("11111111-1111-4111-8111-111111111111","22222222-2222-4222-8222-222222222222")
UID="A1234567-1234-4ABC-8DEF-123456789ABC"
NAME="DuoD04First-12345678-1234-4abc-8def-123456789abc"
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.e,cls.c,cls.h,cls.out=r.load(REPO)
    def identity(self,kind):
        return dict(kind=kind,case=self.c.CASES[kind],leaseName=NAME,udid=UID,since=1000.0,
            sourceCommit=r.git(REPO,"rev-parse","HEAD").decode().strip(),sourceMapSHA256=r.MAP,hostCaptureSHA256=r.NEW_HOST)
    def item(self,raw,at,ino):
        return raw,(1,ino,0o100600,1,len(raw),int(at*1e9),int(at*1e9))
    def build(self,kind):
        e,c,h=self.e,self.c,self.h;expected=self.identity(kind)
        zero=dict(catalog=None,prefs=None,originals={},incoming={})
        ids={e.APP:(43,1001,0),e.RUNNER:(42,1001,0),e.DONOR:(44,1001,0)}
        donor=self.item(c.PAYLOAD,1002,11)
        def q(phase,i,t):
            raw=r.canon(dict(schema=h.FORMAT,phase=phase,kind=kind,token=TOKEN,nonce=NONCES[i],epoch=str(t),runnerPID="42",runnerBundle=e.RUNNER))
            parse,pid,proj=h.request_v2(c,raw,kind,phase,TOKEN);b,stamp=self.item(raw,t,21+i)
            return ("Documents",h.ORPHAN_PREFIX+TOKEN),TOKEN,b,stamp,parse,pid,proj
        def callback(event,bundle,pid,t,end,ino):
            raw=r.canon(dict(schema=h.TRACE,token=TOKEN,bundle=bundle,pid=str(pid),epoch=str(t),event=event,
                              file="-" if event=="inventory" else c.FILENAME,digest=c.sha(c.PAYLOAD) if event=="export" else "-"))
            b,stamp=self.item(raw,t,ino);obj,p,projected=h.callback_v2(c,raw,event,bundle,TOKEN,1000,end)
            return b,stamp,obj,p,projected
        qb=q("before-pick",0,1005);qa=q("after-result",1,1010)
        cb={"export":callback("export",e.DONOR,44,1002,1005,31),
            "inventory":callback("inventory",e.APP,43,1004,1005,32)}
        ca={**cb,"select":callback("select",e.APP,43,1007,1010,33)}
        plan=c.before(kind,c.PAYLOAD,zero,qb[6],cb["export"][4],TOKEN,44,1000)
        filename=plan["filename"];armed=copy.deepcopy(zero)
        def original(raw,at,ino):
            b,stamp=self.item(raw,at,ino);return dict(bytes=b,stamp=stamp)
        if kind!="missing":armed["originals"][filename]=original(plan["orphan"],1005.2,41)
        after=copy.deepcopy(armed)
        if kind=="missing":after["originals"][filename]=original(c.PAYLOAD,1008,42)
        if kind=="corrupt":after["incoming"][TOKEN+"-"+c.FILENAME]=original(c.PAYLOAD,1008,43)
        else:
            after["catalog"]=r.canon(dict(groups=[dict(id="inbox",name="Inbox",words=[])],automatic=False,
              volumes=[dict(id=c.sha(c.PAYLOAD),file=filename,title="OrbitHarbor",source=None,manual=False,group="inbox")]))
        result=c.after(plan,armed,after,c.PAYLOAD,qa[6],ca["select"][4],43)
        evidence=[dict(req=qb,cbs=cb,pids=ids,donor=donor,baseline=zero,plan=plan,armed=armed,ack=self.item(NONCES[0].encode(),1005.5,51)),
                  dict(req=qa,cbs=ca,pids=ids,donor=donor,state=after,result=result,ack=self.item(NONCES[1].encode(),1010.5,52))]
        timing={"before-pick":dict(monotonic=100,epoch=1006,deadline=105),"after-result":dict(monotonic=110,epoch=1011,deadline=115)}
        return expected,zero,evidence,timing
    def data(self,kind="corrupt"):
        x,pre,ev,t=self.build(kind)
        return x,r.pack(self.e,self.c,self.h,x,pre,ev,t)
    def test_exact_source_capture_delta(self):
        self.assertEqual(r.sha(self.out),r.NEW_HOST)
        self.assertEqual(self.out.count(b"self.preflight_evidence=state"),1)
        self.assertEqual(self.out.count(b"self.ack_timing[phase]=dict("),1)
        self.assertEqual(self.out.count(b'self.native.runner.read(parts+(phase+".ack",),128)'),1)
    def test_synthetic_all_three_recorded_branches(self):
        for kind in self.c.KINDS:
            x,raw=self.data(kind);report=r.replay(REPO,raw,x)
            self.assertEqual(report["sourceSHA256"],self.c.sha(self.c.PAYLOAD))
            self.assertTrue(report["recordedSnapshotReplayed"]);self.assertFalse(report["actualACKAuthorityReplayed"])
            self.assertFalse(report["nativeAccepted"]);self.assertFalse(report["receiptCreated"])
    def mutate(self,raw,f):
        x=self.c.parse(raw,r.MAX);f(x);return r.canon(x)
    def reject(self,raw,x,f):
        with self.assertRaises(ValueError):r.evaluate(self.e,self.c,self.h,self.mutate(raw,f),x)
    def test_synthetic_missing_capture_and_clock(self):
        x,pre,ev,t=self.build("corrupt")
        with self.assertRaises(ValueError):r.pack(self.e,self.c,self.h,x,pre,ev,{"before-pick":t["before-pick"]})
        x,raw=self.data()
        for f in (lambda q:q.pop("preflight"),lambda q:q["after"].pop("ackTiming"),
                  lambda q:q["after"]["ackTiming"].update(monotonic=999),lambda q:q["before"]["ackTiming"].update(epoch=1100)):
            self.reject(raw,x,f)
    def test_synthetic_changed_ack_callback_or_process(self):
        x,raw=self.data()
        for f in (lambda q:q["before"]["ack"].update(bytes=r.blob(NONCES[1].encode(),128)),
                  lambda q:q["after"]["callbacks"]["export"]["stamp"].__setitem__(1,999),
                  lambda q:q["after"]["pids"][self.e.APP].__setitem__(1,1002),
                  lambda q:q["after"]["donor"]["stamp"].__setitem__(1,999)):
            self.reject(raw,x,f)
    def test_synthetic_changed_original_or_stage(self):
        x,raw=self.data();n=self.c.sha(self.c.PAYLOAD)+".txt"
        self.reject(raw,x,lambda q:q["afterState"]["originals"][n]["stamp"].__setitem__(1,999))
        self.reject(raw,x,lambda q:q["afterState"]["incoming"].clear())
        self.reject(raw,x,lambda q:q["armed"]["originals"][n].update(bytes=r.blob(self.c.PAYLOAD,len(self.c.PAYLOAD))))
    def test_synthetic_projection_or_plan_not_relabelled(self):
        x,pre,ev,t=self.build("healthy")
        ev[0]["plan"]["filename"]="wrong"
        with self.assertRaises(ValueError):r.pack(self.e,self.c,self.h,x,pre,ev,t)
        x,pre,ev,t=self.build("healthy");q=list(ev[0]["req"]);q[4]=dict(q[4],nonce=NONCES[1]);ev[0]["req"]=tuple(q)
        with self.assertRaises(ValueError):r.pack(self.e,self.c,self.h,x,pre,ev,t)
    def test_synthetic_identity_and_no_native_claim(self):
        x,raw=self.data()
        for k,v in (("case",self.c.CASES["healthy"]),("udid",TOKEN),("sourceMapSHA256","0"*64)):
            with self.assertRaises(ValueError):r.evaluate(self.e,self.c,self.h,raw,{**x,k:v})
        with self.assertRaises(ValueError):r.capture(self.e,self.c,self.h,x,None)
if __name__=="__main__":unittest.main()
