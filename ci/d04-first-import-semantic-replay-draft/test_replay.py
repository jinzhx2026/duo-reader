"""Explicitly synthetic records; no native calls or evidence claims."""
from pathlib import Path
import sys,unittest
import replay as r
REPO=Path(sys.argv.pop(1)).resolve()
NAME="DuoD04First-12345678-1234-4abc-8def-123456789abc"
U="A1234567-1234-4ABC-8DEF-123456789ABC";OTHER="B1234567-1234-4ABC-8DEF-123456789ABC";THIRD="C1234567-1234-4ABC-8DEF-123456789ABC"
PROBE="/synthetic/private/d04-first-process-probe";ROOT=f"/synthetic/private/{U}/data"
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo,cls.e,cls.n=r.load(REPO);e=cls.e
        cls.x=dict(sourceCommit=r.git(REPO,"rev-parse","HEAD").decode().strip(),sourceMapSHA256=r.MAP,
            nativeSourceSHA256=r.NATIVE,hostSourceSHA256=r.HOST,probeSourceSHA256=r.PROBE,kind="corrupt",
            case=e.CASES["corrupt"],leaseName=NAME,udid=U,createdEpoch=1000.51,since=1000.55,probePath=PROBE,
            probeSHA256="a"*64,binaries={b:"b"*64 for b in e.BUNDLES},pluginSHA256="c"*64)
    def row(self,u=U,state="Booted",name=NAME,root=ROOT):
        return dict(udid=u,name=name,state=state,isAvailable=True,deviceTypeIdentifier=self.e.TYPE,dataPath=root)
    def inv(self,*rows):return self.e.canon(dict(devices={self.e.RUNTIME:list(rows)}))
    def synthetic(self,cleanup=None):
        e=self.e;x=self.x;rows=[];prev=e.ZERO
        def add(a,out,m=5):
            nonlocal prev
            i=len(rows);t=100+i*.2;w=1000+i*.2
            if isinstance(out,str):out=out.encode()
            v=dict(schema=e.FORMAT,index=i,previousSHA256=prev,leaseName=NAME,case=x["case"],argv=a,maximum=m,
                deadline=t+m+3,monotonicStart=t,monotonicEnd=t+.1,epochStart=w,epochEnd=w+.1,
                status="completed",returnCode=0,stdout=e.b64(out),stderr="")
            raw=e.canon(v);rows.append(raw);prev=e.sha(raw)
        other=self.row(OTHER,"Shutdown","synthetic-other",f"/synthetic/private/{OTHER}/data")
        add(r.INV,self.inv(other));add(["xcrun","simctl","create",NAME,e.TYPE,e.RUNTIME],U+"\n",90)
        add(r.INV,self.inv(other,self.row(state="Shutdown")));add(r.INV,self.inv(other,self.row()))
        for k,v in (("SIMULATOR_RUNTIME_VERSION","27.3"),("SIMULATOR_MODEL_IDENTIFIER","iPhone18,3")):
            add(["xcrun","simctl","getenv",U,k],v)
        paths={}
        for j,b in enumerate((e.APP,e.RUNNER,e.DONOR)):
            d=f"D{j}345678-1234-4ABC-8DEF-123456789ABC";a=f"E{j}345678-1234-4ABC-8DEF-123456789ABC";app,exe=e.BUNDLES[b]
            paths[b,"data"]=f"{ROOT}/Containers/Data/Application/{d}"
            paths[b,"app"]=f"{ROOT}/Containers/Bundle/Application/{a}/{app}"
        def containers():
            for b in (e.APP,e.RUNNER,e.DONOR):
                for k in ("data","app"):add(["xcrun","simctl","get_app_container",U,b,k],paths[b,k])
        containers()
        def binding():add(r.INV,self.inv(other,self.row()));containers()
        binding()
        for _ in range(5):
            binding()
            for j,b in enumerate((e.RUNNER,e.APP,e.DONOR)):
                pid=42+j;raw=e.canon(dict(pid=pid,status="matched",pathBracketMatched=True,effectiveUIDMatchesHost=True,
                    startSec=1001+j,startUsec=0,bsdStatus=2,processState="non-zombie",userCPU=1,systemCPU=0))
                add([PROBE,str(pid),paths[b,"app"]+"/"+e.BUNDLES[b][1]],raw,2)
        self.assertEqual(len(rows),69)
        if cleanup is not None:
            add(r.INV,self.inv(other,self.row(state="Booted" if cleanup else "Shutdown")))
            if cleanup:add(["xcrun","simctl","shutdown",U],b"",90)
            add(r.INV,self.inv(other,self.row(state="Shutdown")));add(["xcrun","simctl","delete",U],b"",90);add(r.INV,self.inv(other))
        return rows,prev
    def rewrite(self,rows,idx,key,value,remove=False):
        out=[];prev=self.e.ZERO
        for j,raw in enumerate(rows):
            if remove and idx==j:continue
            x=self.e.parse(raw)
            if idx==j:x[key]=value
            x["index"]=len(out);x["previousSHA256"]=prev;raw=self.e.canon(x);out.append(raw);prev=self.e.sha(raw)
        return out,prev
    def seq(self,p,cleanup=False,x=None):return r.sequence(self.e,self.n,*p,x or self.x,cleanup)
    def test_source_and_synthetic_exact_sequence(self):
        report=r.replay(REPO,*self.synthetic(),self.x,include_cleanup=False)
        self.assertEqual((report["hostCommandCount"],report["kernelProbeCount"]),(69,15))
        self.assertEqual(report["cleanupCommandScope"],"not-included")
        self.assertFalse(report["nativeAccepted"]);self.assertFalse(report["binaryBytesReplayed"]);self.assertFalse(report["hostStateACKReplayed"])
    def test_synthetic_cleanup_distinct(self):
        for explicit,count,scope in ((True,74,"explicit-shutdown-command"),(False,73,"already-shutdown-command-prefix")):
            p=self.synthetic(explicit);report=self.seq(p,True)
            self.assertEqual((report["recordCount"],report["cleanupCommandScope"]),(count,scope))
            with self.assertRaises(ValueError):self.seq(p)
        with self.assertRaises(ValueError):self.seq(self.synthetic(),True)
    def test_synthetic_create_delta(self):
        rows,_=self.synthetic();other=self.row(OTHER,"Shutdown","synthetic-other",f"/synthetic/private/{OTHER}/data")
        for i,raw in ((0,self.inv(other,self.row(state="Shutdown"))),
             (2,self.inv(other,self.row(state="Shutdown"),self.row(THIRD,"Shutdown","extra",f"/synthetic/private/{THIRD}/data"))),
             (2,self.inv(other,self.row(state="Shutdown"),self.row(state="Shutdown"))),
             (2,self.inv(other,self.row())),(2,self.inv(other)),(1,OTHER.encode())):
            with self.assertRaises(ValueError):self.seq(self.rewrite(rows,i,"stdout",self.e.b64(raw)))
    def test_synthetic_model_and_container_drift(self):
        rows,_=self.synthetic();e=self.e
        for i,raw in ((3,self.inv(self.row(root="/synthetic/other/"+U+"/data"))),(5,b"iPhoneOther"),
             (20,(ROOT+"/Containers/Data/Application/F1234567-1234-4ABC-8DEF-123456789ABC").encode()),
             (6,b"/not/owned/container"),(7,(ROOT+"/Containers/Bundle/Application/"+THIRD+"/Wrong.app").encode())):
            with self.assertRaises(ValueError):self.seq(self.rewrite(rows,i,"stdout",e.b64(raw)))
    def test_synthetic_kernel_identity(self):
        rows,_=self.synthetic();e=self.e;ps=[i for i,row in enumerate(rows) if e.parse(row)["argv"][0]==PROBE]
        self.assertEqual(len(ps),15)
        for i,k,v in ((ps[0],"pathBracketMatched",False),(ps[0],"effectiveUIDMatchesHost",False),(ps[0],"processState","zombie"),
                      (ps[0],"startSec",999),(ps[3],"startUsec",1),(ps[3],"pid",999)):
            q=e.parse(e.unb64(e.parse(rows[i])["stdout"],e.STDOUT_CAP));q[k]=v
            with self.assertRaises(ValueError):self.seq(self.rewrite(rows,i,"stdout",e.b64(e.canon(q))))
    def test_synthetic_missing_failure_order(self):
        rows,_=self.synthetic()
        for p in (self.rewrite(rows,26,"unused",None,True),self.rewrite(rows,26,"returnCode",7),
                  self.rewrite(rows,26,"argv",self.e.parse(rows[27])["argv"]),self.rewrite(rows,26,"epochStart",900)):
            with self.assertRaises(ValueError):self.seq(p)
        with self.assertRaises(ValueError):self.seq(self.synthetic(),x={**self.x,"since":1000.9})
    def test_exact_source_binding_negatives(self):
        for k,v in (("sourceCommit","0"*40),("sourceMapSHA256","0"*64),("probeSourceSHA256","0"*64),("case",self.e.CASES["healthy"])):
            with self.assertRaises(ValueError):r.identity(REPO,self.e,{**self.x,k:v})
    def test_synthetic_final_absence(self):
        rows,_=self.synthetic(True)
        with self.assertRaises(ValueError):self.seq(self.rewrite(rows,len(rows)-1,"stdout",self.e.b64(self.inv(self.row(state="Shutdown")))),True)
if __name__=="__main__":unittest.main()
