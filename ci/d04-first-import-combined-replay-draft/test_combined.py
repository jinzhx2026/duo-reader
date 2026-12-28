"""Synthetic combined records only; no native or real ACK calls."""
from pathlib import Path
import sys,unittest
import combined as r
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo,cls.e,cls.p,cls.s,cls.m=r.load(REPO)
        def fixture(path,sha,anchor,mod):
            p=REPO/path;b=p.read_bytes()
            if r.sha(b)!=sha or b!=r.git(REPO,"show",r.FREEZE+":"+path) or b!=r.git(REPO,"show","HEAD:"+path):raise ValueError("exact synthetic fixture source")
            if b.count(anchor)!=1:raise ValueError("exact test fixture import")
            old=sys.argv[:];sys.argv[:]=["fixture",str(REPO)]
            try:return r.module(b.replace(anchor,b"# exact fixture injection\n",1),p,"combined_fixture",dict(r=mod))
            finally:sys.argv[:]=old
        a=fixture(r.SEM+"test_replay.py","6a74ba7bd53624df10075bb819774406734b0a0267f75174e9c0e2a81fa80a46",b"import replay as r\n",cls.m)
        b=fixture(r.STATE+"test_state.py","458ca6f9334bba05ef2c6fe021f6e26d9e572907a4803ec467cf2453789c8df0",b"import state_replay as r\n",cls.s)
        a.Tests.setUpClass();b.Tests.setUpClass()
        cls.a=a.Tests();cls.b=b.Tests()
    def synthetic(self):
        e,s,m=self.e,self.s,self.m
        records,_=self.a.synthetic();cmd=dict(self.a.x)
        st,pre,ev,t=self.b.build("corrupt")
        st["since"]=cmd["since"]
        # Synthetic prior fixtures use different symbolic clocks/PIDs. Join
        # them explicitly for one purely synthetic common identity.
        t["before-pick"].update(monotonic=105,deadline=120)
        t["after-result"].update(monotonic=111,deadline=130)
        # Recompute the derived state plan for the exact external since.
        q=ev[0]["req"];cb=ev[0]["cbs"]
        ev[0]["plan"]=self.b.c.before("corrupt",self.b.c.PAYLOAD,ev[0]["baseline"],q[6],cb["export"][4],q[1],cb["export"][3],st["since"])
        raw=s.pack(self.b.e,self.b.c,self.b.h,st,pre,ev,t)
        out=[];prev=e.ZERO
        for i,b in enumerate(records):
            x=e.parse(b)
            if i>=19:
                first=i<49;j=i-(19 if first else 49)
                mono=(104 if first else 110)+j*.015;wall=(1005.1 if first else 1010.1)+j*.015
                x.update(monotonicStart=mono,monotonicEnd=mono+.005,epochStart=wall,epochEnd=wall+.005,deadline=120 if first else 130)
                if x["argv"][0]==cmd["probePath"]:
                    p=e.parse(e.unb64(x["stdout"],e.STDOUT_CAP));p["startSec"]=1001;x["stdout"]=e.b64(e.canon(p))
            x["previousSHA256"]=prev;b=e.canon(x);out.append(b);prev=e.sha(b)
        return {**cmd,"hostCaptureSHA256":s.NEW_HOST},st,tuple(out),prev,raw
    def independent_then_cross(self,expected,st,rows,tail,raw):
        cmd,_=r.identities(self.s,self.m,expected)
        self.m.sequence(self.a.e,self.a.n,rows,tail,cmd,False)
        self.s.evaluate(self.b.e,self.b.c,self.b.h,raw,st)
        return r.cross_bind(self.e,self.s,rows,raw,st)
    def test_exact_isolated_context_no_native(self):
        a=r.Context(REPO,"corrupt","/synthetic/private/d04-first-process-probe")
        b=r.Context(REPO,"missing","/synthetic/private/d04-first-process-probe")
        self.assertIs(a._q._host,a._h);self.assertIs(a._h.s.support(REPO)[0],a._q._native)
        self.assertIsNot(type(a.lease),type(b.lease));self.assertIsNot(a._h.Host,b._h.Host)
        self.assertEqual(a._q.private_records(),((),self.e.ZERO));self.assertIsNone(a._active)
        with self.assertRaises(ValueError):a.private_envelope(self.synthetic()[0],include_cleanup=False)
    def test_synthetic_independent_semantics_cross_bind(self):
        p=self.synthetic();self.assertEqual(self.independent_then_cross(*p),dict(authorityRoundsCrossBound=5,kernelTuplesCrossBound=15,recordedACKWindowsCrossBound=2))
    def test_synthetic_full_entry(self):
        x,_,rows,tail,raw=self.synthetic()
        env=r.envelope(self.e,self.s,self.m,x,rows,tail,raw,False)
        report=r.validate(REPO,env,x,include_cleanup=False)
        self.assertEqual(report["commandCount"],69);self.assertFalse(report["nativeAccepted"]);self.assertFalse(report["receiptCreated"]);self.assertEqual(report["visualReview"],"not-evaluated")
    def test_synthetic_envelope_tampering(self):
        x,_,rows,tail,raw=self.synthetic();e,s,m=self.e,self.s,self.m
        env=r.envelope(e,s,m,x,rows,tail,raw,False)
        self.assertEqual(r.checked(e,s,m,env,x,False),(rows,tail,raw))
        for bad in ({**env,"stateBytes":raw+b"x"},{**env,"commandRecords":rows[:-1]},
                    {**env,"manifest":{**env["manifest"],"includeCleanup":0}},
                    {**env,"manifestSHA256":"0"*64}):
            with self.assertRaises(ValueError):r.checked(e,s,m,bad,x,False)
        with self.assertRaises(ValueError):r.checked(e,s,m,env,x,True)
    def test_synthetic_same_pid_different_start_rejected_cross(self):
        x,st,rows,tail,raw=self.synthetic();o=self.e.parse(raw)
        for phase in ("before","after"):o[phase]["pids"][self.e.APP][2]=1
        changed=self.e.canon(o)
        self.s.evaluate(self.b.e,self.b.c,self.b.h,changed,st) # individually valid synthetic state
        with self.assertRaises(ValueError):self.independent_then_cross(x,st,rows,tail,changed)
    def test_synthetic_matching_semantics_wrong_ack_window_rejected(self):
        x,st,rows,tail,raw=self.synthetic();o=self.e.parse(raw)
        for timing in (dict(monotonic=105,epoch=1006,deadline=121),
                       dict(monotonic=104.1,epoch=1006,deadline=120)):
            o["before"]["ackTiming"]=timing;changed=self.e.canon(o)
            self.s.evaluate(self.b.e,self.b.c,self.b.h,changed,st)
            with self.assertRaises(ValueError):self.independent_then_cross(x,st,rows,tail,changed)
    def test_synthetic_external_identity_mismatch(self):
        x,_,rows,tail,raw=self.synthetic();env=r.envelope(self.e,self.s,self.m,x,rows,tail,raw,False)
        for v in ({**x,"hostCaptureSHA256":"0"*64},{**x,"udid":"F1234567-1234-4ABC-8DEF-123456789ABC"},
                  {**x,"since":x["since"]+1},{**x,"binaries":{**x["binaries"],self.e.APP:"f"*64}}):
            with self.assertRaises(ValueError):r.checked(self.e,self.s,self.m,env,v,False)
if __name__=="__main__":unittest.main()
