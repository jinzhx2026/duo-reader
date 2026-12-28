"""D04 recorded-command semantic replay only: never query a device or reported path."""
import hashlib,json,math,re,subprocess as sp,types
from pathlib import Path,PurePosixPath

FREEZE="f431a838ce654f181d3725902a3653be1ffb1e44"
TREE="018dcbe5bd80ebd69d77b2c241b7540ffd864d1c"
DIR="ci/d04-first-import-command-evidence-draft/"
PINS={DIR+"evidence.py":"02eb35c8ce95c0977b865db309b27580450321d7f32903883a483b1279781d07",
      DIR+"source.py":"49a2023d0c7ca993bab68a604e4c1eb5570de0051fa31773c65d635bf4a27100",
      "ci/d04-first-import-lifecycle-plan/check.py":"a0d05eaeaf6a96cff72ce8f0eea6d2fa00c861b311875c4c4796cb50bb8e8f84"}
MAP="ed562b493a6b163adf1488f4a3634179ccb848c07691b5e40a8dc53907ac8308"
NATIVE="354c379b3c833ee26f73cc9f240d219b21c2254b3af615ae2959f683ee9fbc60"
HOST="a89d7cb581995a3451a7bc1b2c92f88f328e68c056cf656e512cc68f835b58fb"
PROBE="336bc4fd2f0899d25e72964e5bd3f8456b735539c2adec58cb2cbb44a5b8ea19"
INV=["xcrun","simctl","list","devices","-j"]
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def exact(repo,n):
    p=repo/n;b=p.read_bytes()
    need(p.resolve()==p and p.stat().st_nlink==1 and sha(b)==PINS[n] and b==git(repo,"show",FREEZE+":"+n)==git(repo,"show","HEAD:"+n),"exact replay source pin")
    return b
def module(b,p,n,inject=None):
    m=types.ModuleType(n);m.__file__=str(p)
    if inject:m.__dict__.update(inject)
    exec(compile(b,str(p),"exec"),m.__dict__);return m
def load(repo):
    repo=Path(repo).resolve()
    need(git(repo,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact semantic freeze")
    git(repo,"merge-base","--is-ancestor",FREEZE,"HEAD")
    e=module(exact(repo,DIR+"evidence.py"),repo/(DIR+"evidence.py"),"d04_semantic_evidence")
    b=exact(repo,DIR+"source.py");a=b"import evidence as e\n"
    need(b.count(a)==1,"exact private namespace anchor")
    s=module(b.replace(a,b"# read-only evidence injection\n",1),repo/(DIR+"source.py"),"d04_semantic_source",dict(e=e))
    old,_,n,h=s.wired(repo)
    need(sha(n)==NATIVE and sha(h)==HOST and sha(old.probe_source(repo))==PROBE,"exact source versions")
    fs=old.load_module(old.exact(repo,old.FS),repo/old.FS,"d04_semantic_fs")
    def forbidden(*a,**k):raise AssertionError("semantic replay cannot execute native commands")
    n=module(n,repo/old.NATIVE,"d04_semantic_native",dict(Tree=fs.Tree,need=fs.need,identity=fs.identity,command=forbidden))
    return repo,e,n
def digest(v):return type(v) is str and re.fullmatch("[0-9a-f]{64}",v) is not None
def finite(v):return type(v) in (float,int) and math.isfinite(v)
KEYS=set("sourceCommit sourceMapSHA256 nativeSourceSHA256 hostSourceSHA256 probeSourceSHA256 kind case leaseName udid createdEpoch since probePath probeSHA256 binaries pluginSHA256".split())
def identity(repo,e,x):
    need(type(x) is dict and set(x)==KEYS,"exact expected run identity")
    need(x["sourceCommit"]==git(repo,"rev-parse","HEAD").decode().strip(),"exact detached source commit")
    need((x["sourceMapSHA256"],x["nativeSourceSHA256"],x["hostSourceSHA256"],x["probeSourceSHA256"])==(MAP,NATIVE,HOST,PROBE),"exact expected source versions")
    need(type(x["kind"]) is str and x["kind"] in e.CASES and x["case"]==e.CASES[x["kind"]],"exact selected case")
    e.Scope(x["leaseName"],x["probePath"],x["case"])
    need(e.uuid_ok(x["udid"],True) and finite(x["createdEpoch"]) and finite(x["since"]) and 0<x["createdEpoch"]<=x["since"],"exact expected lease clock")
    need(type(x["binaries"]) is dict and set(x["binaries"])==set(e.BUNDLES) and all(digest(v) for v in x["binaries"].values()) and digest(x["pluginSHA256"]) and digest(x["probeSHA256"]),"expected artifact digest shape")
    p="ci/d04-first-import-lifecycle-plan/check.py"
    result=module(exact(repo,p),repo/p,"d04_semantic_build_plan").source(repo,x["kind"])
    need(result["sourceMapSHA256"]==MAP and result["case"]==x["case"],"actual source manifest replay")
    return x
class Cursor:
    def __init__(self,e,records,tail,x):
        need(e.replay(records,tail,x["leaseName"],x["probePath"],x["case"])["failureRecords"]==0,"failed or incomplete command")
        self.e=e;self.records=records;self.i=0;self.last=None
    def take(self,args,m):
        need(self.i<len(self.records),"missing required command")
        r=self.e.parse(self.records[self.i]);self.i+=1
        need(r["argv"]==args and r["maximum"]==m and r["status"]=="completed" and r["returnCode"]==0,"unexpected or failed command")
        need(self.last is None or self.last<=r["epochStart"],"command wall-clock regressed")
        self.last=r["epochEnd"]
        return r,self.e.stdout_text(self.e.unb64(r["stdout"],self.e.STDOUT_CAP))
    def end(self):need(self.i==len(self.records),"unexpected extra commands")
def inventory(c,n):
    rec,text=c.take(INV,5)
    v=json.loads(text,object_pairs_hook=n.unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite inventory")))
    need(type(v) is dict and type(v.get("devices")) is dict and all(type(k) is str and type(a) is list and all(type(x) is dict for x in a) for k,a in v["devices"].items()),"complete inventory shape")
    rows=[(k,x) for k,a in v["devices"].items() for x in a];ids=[n.uid(x.get("udid")).upper() for _,x in rows]
    need(len(ids)==len(set(ids)),"duplicate inventory UUID")
    return rec,rows,set(ids)
def root_path(e,row,u):
    p=row.get("dataPath");need(e.path_ok(p) and PurePosixPath(p).parts[-2:]==(u,"data"),"owned root lexical shape")
    return PurePosixPath(p)
def own(c,n,x,root=None,state="Booted"):
    rec,rows,_=inventory(c,n);row=n.row(rows,x["leaseName"],x["udid"])
    need(row is not None and row.get("state")==state and row.get("isAvailable") is True,"owned runtime state")
    p=root_path(c.e,row,x["udid"]);need(root is None or root==p,"owned root changed")
    return rec,p
def containers(c,n,x,root,expected=None):
    e=c.e;paths={}
    for b in (e.APP,e.RUNNER,e.DONOR):
        app,exe=e.BUNDLES[b]
        for k in ("data","app"):
            _,txt=c.take(["xcrun","simctl","get_app_container",x["udid"],b,k],5)
            need(e.path_ok(txt),"container lexical shape");p=PurePosixPath(txt)
            if k=="data":
                need(p.parent==root/"Containers/Data/Application","data container escaped");n.uid(p.name)
            else:
                need(p.parent.parent==root/"Containers/Bundle/Application" and p.name==app,"app container escaped or wrong bundle");n.uid(p.parent.name);p=p/exe
            paths[b,k]=p
    need(all(len({paths[b,k] for b in e.BUNDLES})==len(e.BUNDLES) for k in ("data","app")),"container collision")
    need(expected is None or expected==paths,"container/executable path changed")
    return paths
def process_round(c,n,x,root,paths,prior):
    own(c,n,x,root);containers(c,n,x,root,paths);ids={}
    for b in (c.e.RUNNER,c.e.APP,c.e.DONOR):
        need(c.i<len(c.records),"missing kernel probe");a=c.e.parse(c.records[c.i])["argv"]
        need(type(a) is list and len(a)==3 and a[0]==x["probePath"] and a[2]==str(paths[b,"app"]) and re.fullmatch("[1-9][0-9]{0,9}",a[1]) and int(a[1])<=2147483647,"ordered known executable probe")
        rec,raw=c.take(a,2);ids[b]=n.proc_result(raw,int(a[1]),x["since"],rec["epochEnd"]+1)
    need(len({v[0] for v in ids.values()})==3 and (prior is None or prior==ids),"PID/start continuity")
    return ids
def sequence(e,n,records,tail,x,include_cleanup):
    need(type(include_cleanup) is bool,"explicit replay scope");c=Cursor(e,records,tail,x)
    _,before,ids=inventory(c,n);name=x["leaseName"];u=x["udid"]
    need(n.row(before,name) is None and u not in ids,"before-create lease not fresh")
    _,returned=c.take(["xcrun","simctl","create",name,e.TYPE,e.RUNTIME],90)
    need(returned==u and e.uuid_ok(u,True),"actual returned create identity")
    after_r,after,newids=inventory(c,n);row=n.row(after,name,u)
    need(newids==ids|{u} and row is not None and row.get("state")=="Shutdown" and row.get("isAvailable") is True,"unique new lease delta")
    need(after_r["epochEnd"]<=x["createdEpoch"]<=x["since"],"created epoch bracket")
    rec,root=own(c,n,x);need(x["since"]<=rec["epochStart"],"host start bracket")
    for key,want in (("SIMULATOR_RUNTIME_VERSION","27.3"),("SIMULATOR_MODEL_IDENTIFIER","iPhone18,3")):
        _,v=c.take(["xcrun","simctl","getenv",u,key],5);need(v==want,"runtime or model mismatch")
    paths=containers(c,n,x,root);own(c,n,x,root);containers(c,n,x,root,paths)
    prior=None
    for _ in range(5):prior=process_round(c,n,x,root,paths,prior)
    need(c.i==69,"exact five authority rounds")
    cleanup="not-included"
    if include_cleanup:
        _,rows,_=inventory(c,n);row=n.row(rows,name,u)
        need(row is not None and row.get("isAvailable") is True and root_path(e,row,u)==root,"cleanup identity")
        if row.get("state")!="Shutdown":
            need(row.get("state")=="Booted","unexpected cleanup entry state")
            c.take(["xcrun","simctl","shutdown",u],90);cleanup="explicit-shutdown-command"
        else:cleanup="already-shutdown-command-prefix"
        own(c,n,x,root,"Shutdown");c.take(["xcrun","simctl","delete",u],90)
        _,rows,_=inventory(c,n);need(n.row(rows,name,u) is None,"final inventory absence")
    c.end()
    return dict(scope="recorded-command-semantics-only",hostCommandCount=69,authorityRounds=5,kernelProbeCount=15,
        cleanupCommandScope=cleanup,recordCount=c.i,filesystemMetadataReplayed=False,binaryBytesReplayed=False,
        hostStateACKReplayed=False,actualXCTestReplayed=False,originalMediaReplayed=False,nativeAccepted=False,receiptCreated=False)
def replay(repo,records,tail,expected_identity,*,include_cleanup):
    repo,e,n=load(repo);x=identity(repo,e,expected_identity)
    return sequence(e,n,records,tail,x,include_cleanup)
