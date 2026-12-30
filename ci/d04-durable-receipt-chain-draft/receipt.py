"""Real Linux private synthetic receipt persistence; no production recovery or Apple."""
import hashlib,json,os,re,stat,sys,tempfile,subprocess,types
from pathlib import Path

CAP=65536
PHASES=("captured","prepared","originalPublished","manifestCommitted","releaseIntent","released")
DIRS=("AdmissionPending","AdmissionReceipts","Originals","Incoming","BookInbox")
STAGE="request.pending"; MANIFEST="index.json"
DATA=b"OrbitHarbor durable receipt synthetic only.\n"
DIGEST=hashlib.sha256(DATA).hexdigest(); ORIGINAL=DIGEST+".txt"
DONOR="14908803dcd581e4c9195894ac6f21c4dc0ddd12"
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def need(ok):
    if not ok:raise ValueError("FIXTURE_HOLD")
def canonical(o):return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")
def unique(pairs):
    out={}
    for k,v in pairs:need(k not in out);out[k]=v
    return out
def parse(b):
    d=json.loads(b.decode("ascii"),object_pairs_hook=unique,parse_constant=lambda _:need(False))
    need(canonical(d)==b);return d
def load_bare():
    b=Path(__file__).with_name("preflight.py").read_bytes();need(blob(b)==DONOR)
    m=types.ModuleType("preflight");sys.modules[m.__name__]=m
    exec(compile(b,"pinned-preflight.py","exec"),m.__dict__)
    return m.bare
BARE=load_bare()
BASE={"groups":[{"id":"inbox","name":"Inbox","words":[]}],"volumes":[],"automatic":True,"removed":None}
NEXT={**BASE,"volumes":[{"id":DIGEST,"title":"Fixture","author":"","file":ORIGINAL,"hints":"","group":"inbox","manual":False}]}
BEFORE=canonical(BASE); AFTER=canonical(NEXT)
need(BARE(BEFORE)==frozenset() and BARE(AFTER)==frozenset([DIGEST]))
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid]
def stamp(s):return ident(s)+[s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def private_dir(fd):
    s=os.fstat(fd);need(stat.S_ISDIR(s.st_mode) and s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)==0o700)
    return ident(s)
def named(d,n):
    try:return os.stat(n,dir_fd=d,follow_symlinks=False)
    except FileNotFoundError:return None
def regular(s):
    return s is not None and stat.S_ISREG(s.st_mode) and s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)==0o600 and s.st_nlink==1
def read_fd(fd,s):
    need(regular(s) and 0<s.st_size<=CAP)
    b=bytearray()
    while True:
        c=os.read(fd, min(4096,CAP+1-len(b)))
        if not c:break
        b.extend(c);need(len(b)<=CAP)
    need(len(b)==s.st_size and stamp(os.fstat(fd))==stamp(s));return bytes(b)
def read(d,n):
    fd=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=d)
    try:
        s=os.fstat(fd);t=named(d,n);need(t is not None and stamp(t)==stamp(s))
        b=read_fd(fd,s);t=named(d,n);need(t is not None and stamp(t)==stamp(s))
        return {"stamp":stamp(s),"sha256":sha(b)},b
    finally:os.close(fd)
def write_new(d,n,b):
    need(0<len(b)<=CAP)
    fd=os.open(n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=d)
    try:
        pos=0
        while pos<len(b):
            z=os.write(fd,b[pos:]);need(z>0);pos+=z
        os.fsync(fd)
        s=os.fstat(fd);t=named(d,n);need(regular(s) and t is not None and stamp(s)==stamp(t))
    finally:os.close(fd)
    os.fsync(d)
    proof,actual=read(d,n);need(actual==b);return proof
def publish(d,n,b):
    # Exact no-clobber pattern of prior genesis/TXT FD proof; no automatic
    # cleanup after a collision/uncertain phase. Known temporary remains HOLD.
    tmp="pending-"+os.urandom(16).hex()
    staged=write_new(d,tmp,b)
    os.link(tmp,n,src_dir_fd=d,dst_dir_fd=d,follow_symlinks=False)
    a=named(d,tmp);v=named(d,n)
    need(a is not None and v is not None and ident(a)==ident(v)==staged["stamp"][:4] and a.st_nlink==v.st_nlink==2)
    os.unlink(tmp,dir_fd=d);os.fsync(d)
    result,actual=read(d,n)
    need(actual==b and result["stamp"][:4]==staged["stamp"][:4] and named(d,tmp) is None)
    return result
class Root:
    def __init__(self,path,create=False):
        p=Path(path)
        need(p.parent==Path("/tmp") and re.fullmatch(r"duo-d04-receipt-[a-z0-9_]{8}",p.name) is not None)
        self.path=str(p);self.fd=os.open(self.path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        self.did=private_dir(self.fd);need(self.did==ident(os.lstat(self.path)))
        self.ds={}
        for name in DIRS:
            if create:os.mkdir(name,mode=0o700,dir_fd=self.fd)
            x=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=self.fd)
            self.ds[name]=x;self.check_one(name)
        if create:os.fsync(self.fd)
    def check_one(self,name):
        x=self.ds[name];s=named(self.fd,name)
        need(s is not None and private_dir(x)==ident(s));return private_dir(x)
    def roots(self):
        need(self.did==private_dir(self.fd)==ident(os.lstat(self.path)))
        return {"root":self.did,**{n:self.check_one(n) for n in DIRS}}
    def close(self):
        for x in self.ds.values():os.close(x)
        os.close(self.fd)
    def legacy(self):
        for n in ("Incoming","BookInbox"):
            need(os.listdir(self.ds[n])==["legacy.txt"])
            need(read(self.ds[n],"legacy.txt")[1]==b"legacy sentinel\n")
    def initial(self):
        self.roots()
        for n in ("Incoming","BookInbox"):write_new(self.ds[n],"legacy.txt",b"legacy sentinel\n")
        write_new(self.ds["AdmissionPending"],STAGE,DATA)
        write_new(self.fd,MANIFEST,BEFORE);self.legacy()
def uuid_hex(v):return type(v) is str and re.fullmatch("[0-9a-f]{32}",v) is not None
def hash_hex(v):return type(v) is str and re.fullmatch("[0-9a-f]{64}",v) is not None
def proof_valid(v):
    return type(v) is dict and set(v)=={"stamp","sha256"} and type(v["stamp"]) is list and len(v["stamp"])==8 and all(type(x) is int and x>=0 for x in v["stamp"]) and hash_hex(v["sha256"])
def phase_name(i):return "%02d-%s.json"%(i,PHASES[i])
KEYS={"version","origin","format","request","owner","epoch","phase","sequence","prevSHA256","prevReceipt","roots","stage","before","expectedAfterSHA256","original","after"}
def inspect_chain(r):
    rd=r.ds["AdmissionReceipts"]
    names=sorted(os.listdir(rd));need(names and len(names)<=len(PHASES) and names==[phase_name(i) for i in range(len(names))])
    chain=[];last=None
    for i,n in enumerate(names):
        member,raw=read(rd,n);d=parse(raw)
        need(type(d) is dict and set(d)==KEYS and type(d["version"]) is int and d["version"]==2 and type(d["sequence"]) is int and d["sequence"]==i and d["phase"]==PHASES[i])
        need(d["origin"]=="freshExplicitFiles" and d["format"]=="txt" and uuid_hex(d["request"]) and uuid_hex(d["owner"]) and uuid_hex(d["epoch"]) and d["roots"]==r.roots())
        need(d["prevReceipt"]==last and d["prevSHA256"]==(None if last is None else last["sha256"]) and d["expectedAfterSHA256"]==sha(AFTER) and proof_valid(d["stage"]) and d["stage"]["sha256"]==DIGEST and proof_valid(d["before"]) and d["before"]["sha256"]==sha(BEFORE))
        need((d["original"] is None if i<2 else proof_valid(d["original"]) and d["original"]["sha256"]==DIGEST))
        need((d["after"] is None if i<3 else proof_valid(d["after"]) and d["after"]["sha256"]==sha(AFTER)))
        if chain:
            p=chain[-1]
            for k in ("version","origin","format","request","owner","epoch","roots","stage","before","expectedAfterSHA256"):need(d[k]==p[k])
            if i>=3:need(d["original"]==p["original"])
            if i>=4:need(d["after"]==p["after"])
        chain.append(d);last=member
    return chain,last
def append(r,base,i,prev,original=None,after=None,*,current):
    rd=r.ds["AdmissionReceipts"]
    # Current process context is separately supplied, not read from receipt.
    need(current==(base["owner"],base["epoch"]))
    # Actual writer never accepts a foreign/later epoch or phase.
    if i:
        ch,last=inspect_chain(r)
        need(len(ch)==i and last==prev and ch[-1]["owner"]==base["owner"] and ch[-1]["epoch"]==base["epoch"])
    else:need(os.listdir(rd)==[])
    d={**base,"phase":PHASES[i],"sequence":i,"prevSHA256":None if prev is None else prev["sha256"],"prevReceipt":prev,"original":original,"after":after}
    raw=canonical(d);published=publish(rd,phase_name(i),raw)
    ch,last=inspect_chain(r);need(ch[-1]==d and last==published and last["sha256"]==sha(raw));return last
def writer(path,cut):
    r=Root(path,True)
    try:
        r.initial();sp,_=read(r.ds["AdmissionPending"],STAGE);bp,_=read(r.fd,MANIFEST)
        base={"version":2,"origin":"freshExplicitFiles","format":"txt","request":os.urandom(16).hex(),"owner":os.urandom(16).hex(),"epoch":os.urandom(16).hex(),"roots":r.roots(),"stage":sp,"before":bp,"expectedAfterSHA256":sha(AFTER)}
        current=(base["owner"],base["epoch"])
        prev=append(r,base,0,None,current=current)
        prev=append(r,base,1,prev,current=current)
        if cut in ("prepared","stale_epoch"):return
        if cut=="prior_before_append":
            d=r.ds["AdmissionReceipts"];n=phase_name(1);old,raw=read(d,n)
            write_new(d,"fault.pending",raw);os.rename("fault.pending",n,src_dir_fd=d,dst_dir_fd=d);os.fsync(d)
            swapped,b=read(d,n);need(b==raw and swapped["stamp"][:2]!=old["stamp"][:2])
            before=snapshot(r)
            try:append(r,base,2,prev,current=current)
            except ValueError:pass
            else:need(False)
            need(snapshot(r)==before);return
        if cut=="wrong_owner":
            wrong={**base,"owner":os.urandom(16).hex()}
            try:append(r,wrong,2,prev,current=current)
            except (ValueError,OSError):pass
            else:need(False)
            need(len(inspect_chain(r)[0])==2);return
        if cut=="collision":
            d=r.ds["AdmissionReceipts"];prior=read(d,phase_name(1))
            try:publish(d,phase_name(1),b"must-not-replace")
            except FileExistsError:pass
            else:need(False)
            need(read(d,phase_name(1))==prior);return
        op=publish(r.ds["Originals"],ORIGINAL,DATA)
        prev=append(r,base,2,prev,op,current=current)
        if cut in ("original","unknown","version","duplicate","same_inode","wrong_root"):return
        # Fixture-only canonical manifest publication via exact expected prior
        # raw+identity, synced temp, rename, directory sync, readback. No CAS.
        need(read(r.fd,MANIFEST)==(bp,BEFORE));t=write_new(r.fd,"manifest-next.pending",AFTER)
        need(read(r.fd,MANIFEST)==(bp,BEFORE))
        os.rename("manifest-next.pending",MANIFEST,src_dir_fd=r.fd,dst_dir_fd=r.fd);os.fsync(r.fd)
        ap,raw=read(r.fd,MANIFEST);need(raw==AFTER and ap["stamp"][:4]==t["stamp"][:4] and BARE(raw)==frozenset([DIGEST]))
        if cut=="post_manifest":return
        prev=append(r,base,3,prev,op,ap,current=current)
        prev=append(r,base,4,prev,op,ap,current=current)
        if cut=="release_before":return
        sd=r.ds["AdmissionPending"];fd=os.open(STAGE,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=sd)
        try:
            s=os.fstat(fd);need(stamp(s)==sp["stamp"] and read(sd,STAGE)==(sp,DATA))
            os.unlink(STAGE,dir_fd=sd);need(os.fstat(fd).st_nlink==0 and named(sd,STAGE) is None);os.fsync(sd)
            need(read(r.ds["Originals"],ORIGINAL)==(op,DATA) and read(r.fd,MANIFEST)==(ap,AFTER))
        finally:os.close(fd)
        if cut=="release_after":return
        append(r,base,5,prev,op,ap,current=current);r.legacy()
    finally:r.close()
def snapshot(r):
    # Structural proof that an observer did not mutate any fixture names or bytes.
    out={}
    for n,d in [("root",r.fd),*r.ds.items()]:
        rows={}
        for name in sorted(os.listdir(d)):
            s=named(d,name);need(s is not None)
            if stat.S_ISDIR(s.st_mode):rows[name]=(ident(s),None)
            else:rows[name]=read(d,name)
        out[n]=rows
    return out
def observe(path):
    r=Root(path)
    try:
        r.legacy();before=snapshot(r)
        fresh=os.urandom(16).hex()
        result="HOLD_CHAIN"
        try:
            chain,last=inspect_chain(r);d=chain[-1];i=d["sequence"]
            result="HOLD_IDENTITY"
            need(fresh!=d["owner"] and fresh!=d["epoch"])
            # New PID + fresh owner is observation only, never append/adopt.
            if i<5:
                sd=r.ds["AdmissionPending"];exists=named(sd,STAGE) is not None
                if exists:need(read(sd,STAGE)==(d["stage"],DATA))
                if not exists:need(i==4)
            else:need(named(r.ds["AdmissionPending"],STAGE) is None)
            if i>=2:need(read(r.ds["Originals"],ORIGINAL)==(d["original"],DATA))
            else:need(os.listdir(r.ds["Originals"])==[])
            if i>=3:need(read(r.fd,MANIFEST)==(d["after"],AFTER))
            else:need(read(r.fd,MANIFEST)==(d["before"],BEFORE))
            result="HOLD_TAIL_UNANCHORED" if i==5 else "HOLD_INCOMPLETE"
        except (ValueError,OSError,TypeError,KeyError,RecursionError):pass
        need(snapshot(r)==before);r.legacy()
        return result
    finally:r.close()
def mutate(path,case):
    # Deliberate fixture-only counterexample on the exact private root.
    r=Root(path)
    try:
        if case in ("unknown","version","duplicate"):
            d=r.ds["AdmissionReceipts"];n=phase_name(2);p,raw=read(d,n)
            v=parse(raw)
            if case=="unknown":v["unknown"]=True
            elif case=="version":v["version"]=3
            changed=canonical(v) if case!="duplicate" else raw[:-1]+bytes([44,34])+b"version"+bytes([34,58])+b"2}"
            write_new(d,"fault.pending",changed);os.rename("fault.pending",n,src_dir_fd=d,dst_dir_fd=d);os.fsync(d)
        elif case=="same_inode":
            d=r.ds["AdmissionPending"];p,raw=read(d,STAGE)
            new=write_new(d,"fault.pending",raw)
            os.rename("fault.pending",STAGE,src_dir_fd=d,dst_dir_fd=d);os.fsync(d)
            q,b=read(d,STAGE);need(b==raw and q["stamp"][:2]!=p["stamp"][:2] and new["stamp"][:2]==q["stamp"][:2])
        elif case in ("receipt_inode","tail_inode"):
            d=r.ds["AdmissionReceipts"];n=phase_name(1 if case=="receipt_inode" else 5);old,raw=read(d,n)
            new=write_new(d,"fault.pending",raw);os.rename("fault.pending",n,src_dir_fd=d,dst_dir_fd=d);os.fsync(d)
            found,b=read(d,n);need(b==raw and found["stamp"][:2]!=old["stamp"][:2] and found["stamp"][:2]==new["stamp"][:2])
        elif case=="wrong_root":
            d=r.ds["AdmissionReceipts"];old=private_dir(d)
            records={n:read(d,n) for n in os.listdir(d)}
            os.rename("AdmissionReceipts","retained-old-receipts",src_dir_fd=r.fd,dst_dir_fd=r.fd)
            os.mkdir("AdmissionReceipts",0o700,dir_fd=r.fd);os.fsync(r.fd)
            fresh=os.open("AdmissionReceipts",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=r.fd)
            try:
                need(private_dir(fresh)!=old)
                for n,(p,b) in records.items():write_new(fresh,n,b);need(read(d,n)==(p,b))
            finally:os.close(fresh)
        r.legacy()
    finally:r.close()
def stale_epoch(path):
    r=Root(path)
    try:
        before=snapshot(r);ch,last=inspect_chain(r);d=ch[-1]
        current=(os.urandom(16).hex(),os.urandom(16).hex())
        need(current!=(d["owner"],d["epoch"]))
        try:append(r,d,len(ch),last,current=current)
        except ValueError:pass
        else:need(False)
        need(snapshot(r)==before);return "STALE_DENIED"
    finally:r.close()
def main():
    cases=("prepared","wrong_owner","stale_epoch","prior_before_append","collision","original","unknown","version","duplicate","same_inode","wrong_root","post_manifest","release_before","release_after","receipt_inode","tail_inode","normal")
    expected={"prepared":"HOLD_INCOMPLETE","wrong_owner":"HOLD_INCOMPLETE","stale_epoch":"HOLD_INCOMPLETE","prior_before_append":"HOLD_INCOMPLETE","collision":"HOLD_CHAIN","original":"HOLD_INCOMPLETE","unknown":"HOLD_CHAIN","version":"HOLD_CHAIN","duplicate":"HOLD_CHAIN","same_inode":"HOLD_IDENTITY","wrong_root":"HOLD_CHAIN","post_manifest":"HOLD_IDENTITY","release_before":"HOLD_INCOMPLETE","release_after":"HOLD_INCOMPLETE","receipt_inode":"HOLD_CHAIN","tail_inode":"HOLD_TAIL_UNANCHORED","normal":"HOLD_TAIL_UNANCHORED"}
    script=str(Path(__file__).resolve())
    for case in cases:
        with tempfile.TemporaryDirectory(prefix="duo-d04-receipt-",dir="/tmp") as root:
            w=subprocess.run([sys.executable,"-I","-B",script,"writer",root,case],capture_output=True,timeout=15)
            need(w.returncode==0 and not w.stderr)
            wp=parse(w.stdout.rstrip(b"\n"));need(set(wp)=={"pid","status"} and wp["status"]=="WRITER_DONE")
            if case in ("unknown","version","duplicate","same_inode","wrong_root","receipt_inode","tail_inode"):mutate(root,case)
            if case=="stale_epoch":
                stale=subprocess.run([sys.executable,"-I","-B",script,"stale",root],capture_output=True,timeout=15)
                need(stale.returncode==0 and not stale.stderr)
                z=parse(stale.stdout.rstrip(b"\n"));need(z["status"]=="STALE_DENIED" and z["pid"] not in (wp["pid"],os.getpid()))
            q=subprocess.run([sys.executable,"-I","-B",script,"observe",root],capture_output=True,timeout=15)
            need(q.returncode==0 and not q.stderr)
            p=parse(q.stdout.rstrip(b"\n"));need(set(p)=={"pid","status"} and type(p["pid"]) is int and p["pid"]!=wp["pid"] and p["pid"]!=os.getpid())
            need(p["status"]==expected[case])
            print("D04_RECEIPT_CASE",case.upper(),p["status"],"DISTINCT_PID=YES LEGACY=UNCHANGED",flush=True)
    print("D04_DURABLE_RECEIPT_CHAIN_SYNTHETIC_ONLY_OK CASES=17 PRODUCTION=NOT_TESTED APPLE=NOT_TESTED POWER_LOSS=NOT_TESTED",flush=True)
if __name__=="__main__":
    os.umask(0o077)
    try:
        if len(sys.argv)==1:main()
        elif len(sys.argv)==4 and sys.argv[1]=="writer":
            writer(sys.argv[2],sys.argv[3]);print(canonical({"pid":os.getpid(),"status":"WRITER_DONE"}).decode())
        elif len(sys.argv)==3 and sys.argv[1]=="stale":
            print(canonical({"pid":os.getpid(),"status":stale_epoch(sys.argv[2])}).decode())
        elif len(sys.argv)==3 and sys.argv[1]=="observe":
            print(canonical({"pid":os.getpid(),"status":observe(sys.argv[2])}).decode())
        else:need(False)
    except (ValueError,OSError,TypeError,KeyError,RecursionError,subprocess.TimeoutExpired):
        print("D04_RECEIPT_FIXTURE_FAILURE",file=sys.stderr);sys.exit(1)
