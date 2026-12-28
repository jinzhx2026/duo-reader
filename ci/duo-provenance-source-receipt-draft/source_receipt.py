"""Partial, offline source receipt. No App/process-signing/workflow entry point."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import selectors
import stat
import subprocess
import time

CAP = 65536
TOTAL_INPUT = 40258155
DATA_PIN = "a0704521c6be074107b3283aa83fbe19d5460838dbe9e3ccfcb897341ac09e54"
PRE = "d91097cfd68920604fe813a1b3b94d04522522122fd36ca1dae5ac0f74c4ea30"
POST = "3534533ce7d57d27d1e1d12acb6abf89a952a08eace1d02140a09d4660bbb2f6"
FORMAL = "1cede001a6f0767e31b81f4980e47b206ff31c60"
FORMAL_TREE = "bee549ee1df1ceaa7c6ca7d27088e8b2815ab907"
BASE = "94aef0edf56481efbd7af4a327e3236b6281353f"
BASE_TREE = "29ffeb892b8a27c983fc40f5fb26979500013014"
PARTS = frozenset(("DuoReader","Share","Config","DuoReaderUITests","project.yml"))
IMAGES = {
 "DuoReader/BookPaper.swift":("book-paper.postimage.data",8920,"300d2a1379ac6b1ea9d68ae0e407a1c33cff57ce4e72f06dae92bbe1181d6940"),
 "DuoReader/SpineProfile.swift":("spine-profile.postimage.data",2490,"d444ef84d0e12acebed20170dbe913ee1b103484b335ff5c10f15646dfc26d66"),
}
DIR = os.O_RDONLY|os.O_NOFOLLOW|os.O_DIRECTORY
OPEN = os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK
class ReceiptError(ValueError):
    pass

def need(ok,reason):
    if not ok:raise ReceiptError(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf8")
def tick(end):need(time.monotonic()<end,"receipt-time")
def hex_(s,n):return type(s) is str and re.fullmatch("[0-9a-f]{"+str(n)+"}",s) is not None
def segments(s):
    need(type(s) is str and 0<len(s)<256 and "\\" not in s and all(31<ord(c)<127 for c in s),"receipt-path")
    p=PurePosixPath(s)
    need(not p.is_absolute() and str(p)==s and p.parts and all(x not in (".","..") for x in p.parts),"receipt-path")
    return p.parts
def uniq(items):
    d={}
    for k,v in items:
        need(k not in d,"receipt-manifest-duplicate");d[k]=v
    return d
def capsule(components,transport):
    """No launch; separate raw Python aggregate and exact transport admission."""
    need(type(components) is tuple and components and all(type(b) is bytes and b for b in components),"receipt-capsule")
    need(type(transport) is bytes and 0<len(transport)<=CAP and sum(map(len,components))<=CAP,"receipt-capsule-limit")
def manifest(raw):
    need(type(raw) is bytes and len(raw)==22597 and sha(raw)==DATA_PIN,"receipt-manifest-pin")
    m=json.loads(raw,object_pairs_hook=uniq)
    need(type(m) is dict and canon(m)==raw and set(m)=={"version","formal","formal_tree","base","base_tree","parts","files","premap","postmap","postimages"},"receipt-manifest")
    need(type(m["version"]) is int and m["version"]==1 and (m["formal"],m["formal_tree"],m["base"],m["base_tree"],m["premap"],m["postmap"])==(FORMAL,FORMAL_TREE,BASE,BASE_TREE,PRE,POST),"receipt-manifest-identity")
    files=m["files"];images=m["postimages"]
    need(set(m["parts"])==PARTS and all(hex_(x,40) for x in m["parts"].values())
         and len(files)==122 and set(images)==set(IMAGES),"receipt-manifest-inventory")
    for n,v in files.items():
        p=segments(n)
        need(p[0] in PARTS and (len(p)==1)==(p[0]=="project.yml"),"receipt-role")
        need(set(v)=={"bytes","sha256","blob"} and type(v["bytes"]) is int and 0<v["bytes"]<=TOTAL_INPUT
             and hex_(v["blob"],40) and hex_(v["sha256"],64),"receipt-file-row")
    for n,(f,z,h) in IMAGES.items():
        need(n in files and images[n]=={"file":f,"bytes":z,"sha256":h},"receipt-postimage")
    pre={n:v["sha256"] for n,v in files.items()}
    need(sum(r["bytes"] for r in files.values())==TOTAL_INPUT and sha(canon(pre))==PRE
         and sha(canon(pre|{n:x["sha256"] for n,x in images.items()}))==POST,"receipt-map")
    return m

def dirkey(st):return st.st_dev,st.st_ino,st.st_uid,st.st_mode
def filekey(st):return dirkey(st)+(st.st_size,st.st_nlink,st.st_ctime_ns,st.st_mtime_ns)
def owned_dir(st,private=False):
    mode=stat.S_IMODE(st.st_mode)
    need(stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid() and not mode&0o022
         and (not private or mode==0o700),"receipt-owned-dir")
@contextmanager
def rootfd(path,private=False):
    path=Path(path);need(path.is_absolute() and path.resolve(strict=True)==path,"receipt-root")
    fd=os.open(path,DIR)
    try:
        st=os.fstat(fd);owned_dir(st,private)
        need(dirkey(st)==dirkey(path.stat(follow_symlinks=False)),"receipt-root-drift")
        yield fd
        need(dirkey(st)==dirkey(path.stat(follow_symlinks=False)),"receipt-root-drift")
    finally:os.close(fd)
@contextmanager
def parents(base,parts,mkdir=False):
    opened=[];fd=base
    try:
        for n in parts:
            if mkdir:
                try:os.mkdir(n,0o700,dir_fd=fd)
                except FileExistsError:pass
            sub=os.open(n,DIR,dir_fd=fd);opened.append((fd,n,sub))
            st=os.fstat(sub);owned_dir(st,mkdir)
            need(dirkey(st)==dirkey(os.stat(n,dir_fd=fd,follow_symlinks=False)),"receipt-ancestor-drift")
            fd=sub
        yield fd
        for up,n,sub in opened:
            need(dirkey(os.fstat(sub))==dirkey(os.stat(n,dir_fd=up,follow_symlinks=False)),"receipt-ancestor-drift")
    finally:
        for _,_,fd in reversed(opened):os.close(fd)
def read_exact(base,name,size,end,pin=None,mode=None):
    parts=segments(name)
    need(type(size) is int and 0<size<=TOTAL_INPUT,"receipt-file-cap")
    with parents(base,parts[:-1]) as p:
        fd=os.open(parts[-1],OPEN,dir_fd=p)
        try:
            st=os.fstat(fd);m=stat.S_IMODE(st.st_mode)
            need(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and not m&0o022 and st.st_nlink==1
                 and st.st_size==size and (mode is None or mode==m),"receipt-owned-file")
            result=bytearray()
            while len(result)<=size:
                tick(end);chunk=os.read(fd,min(1<<18,size-len(result)+1))
                if not chunk:break
                result.extend(chunk)
            need(len(result)==size and filekey(st)==filekey(os.fstat(fd))==
                 filekey(os.stat(parts[-1],dir_fd=p,follow_symlinks=False)),"receipt-file-drift")
        finally:os.close(fd)
    need(pin is None or sha(result)==pin,"receipt-file-pin")
    return bytes(result)
def write_new(base,name,data,end):
    parts=segments(name)
    with parents(base,parts[:-1],mkdir=True) as p:
        fd=os.open(parts[-1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=p)
        try:
            v=memoryview(data)
            while v:
                tick(end);n=os.write(fd,v[:1<<18]);need(n>0,"receipt-write");v=v[n:]
            os.fchmod(fd,0o644)
        finally:os.close(fd)

def git_read(repo,args,end,cap):
    tick(end-2)
    env={"PATH":"/usr/bin:/bin","LANG":"C","HOME":"/var/empty","GIT_CONFIG_NOSYSTEM":"1",
         "GIT_CONFIG_GLOBAL":"/dev/null","GIT_NO_LAZY_FETCH":"1","GIT_TERMINAL_PROMPT":"0",
         "GIT_NO_REPLACE_OBJECTS":"1","GIT_OPTIONAL_LOCKS":"0"}
    p=subprocess.Popen(("/usr/bin/git","--no-replace-objects","-c","core.hooksPath=/dev/null","-C",str(repo),*args),
                       cwd=repo,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True)
    streams={p.stdout:bytearray(),p.stderr:bytearray()}
    try:
        with selectors.DefaultSelector() as sel:
            for st in streams:
                os.set_blocking(st.fileno(),False);sel.register(st,selectors.EVENT_READ)
            while sel.get_map():
                tick(end-2)
                for event,_ in sel.select(max(0,end-2-time.monotonic())):
                    st=event.fileobj
                    try:d=os.read(st.fileno(),4096)
                    except BlockingIOError:continue
                    if not d:sel.unregister(st);continue
                    streams[st].extend(d);need(len(streams[st])<=(cap if st is p.stdout else 4096),"receipt-git-cap")
        tick(end-2)
        need(p.wait(timeout=max(0,end-2-time.monotonic()))==0 and not streams[p.stderr],"receipt-git-status")
        return bytes(streams[p.stdout])
    finally:
        if p.poll() is None:
            p.kill()
            try:p.wait(timeout=max(0,min(2,end-time.monotonic())))
            except subprocess.TimeoutExpired as e:raise ReceiptError("receipt-direct-reap-unconfirmed") from e
        for st in streams:st.close()
def protected_tree(repo,head,m,end):
    need(hex_(head,40),"receipt-head-format")
    def g(*args,cap=128):return git_read(repo,args,end,cap)
    need(g("rev-parse","HEAD")==head.encode()+b"\n","receipt-head")
    for ref,tree in ((FORMAL,FORMAL_TREE),(BASE,BASE_TREE)):
        need(g("rev-parse",ref+"^{tree}")==tree.encode()+b"\n","receipt-tree-pin")
        need(g("merge-base","--is-ancestor",ref,head)==b"","receipt-ancestry")
    for name,h in m["parts"].items():
        need(g("rev-parse",head+":"+name)==g("rev-parse",FORMAL+":"+name)==h.encode()+b"\n","receipt-protected-tree")
    raw=g("ls-tree","-r","-l","-z",head,"--",*sorted(PARTS),cap=32768)
    need(raw.endswith(b"\0"),"receipt-tree-list")
    rows={}
    for record in raw[:-1].split(b"\0"):
        meta,path=record.split(b"\t",1);kind,obj,blob,z=meta.split();n=path.decode("utf8","strict")
        segments(n)
        need(kind==b"100644" and obj==b"blob" and n not in rows and z.isdigit(),"receipt-tree-row")
        rows[n]=(blob.decode("ascii"),int(z))
    need(rows=={n:(v["blob"],v["bytes"]) for n,v in m["files"].items()},"receipt-tree-inventory")
def inventory(base,files,end):
    observed=set(); allowed_dirs=set()
    for name in files:
        p=segments(name)
        allowed_dirs.update("/".join(p[:i]) for i in range(1,len(p)))
    def visit(fd,prefix):
        with os.scandir(fd) as entries:
            for e in entries:
                tick(end);name=prefix+e.name;p=segments(name)
                st=e.stat(follow_symlinks=False)
                if stat.S_ISDIR(st.st_mode):
                    need(len(p)<10 and name in allowed_dirs,"receipt-foreign-dir")
                    with parents(fd,(e.name,)) as q:owned_dir(os.fstat(q),True);visit(q,name+"/")
                else:
                    need(stat.S_ISREG(st.st_mode),"receipt-foreign-file");observed.add(name)
                need(len(observed)<=122,"receipt-multiple-files")
    visit(base,"")
    return observed
def verify_source(path,m,end):
    with rootfd(path,True) as fd:
        need(inventory(fd,m["files"],end)==set(m["files"]),"receipt-materialized-inventory")
        hashes={}
        for n,r in m["files"].items():
            x=m["postimages"].get(n,r);hashes[n]=sha(read_exact(fd,n,x["bytes"],end,x["sha256"],0o644))
    need(sha(canon(hashes))==POST,"receipt-materialized-postmap")
    return POST

def prepare_source(repo,head,data_dir,lease,end):
    """Source-only; caller owns cleanup. No generated/build/signing authority."""
    need(type(end) in (int,float) and 0<end-time.monotonic()<=180,"receipt-deadline")
    repo,data_dir,lease=map(Path,(repo,data_dir,lease))
    for p in (repo,data_dir):
        need(not lease.is_relative_to(p) and not p.is_relative_to(lease),"receipt-disjoint")
    with rootfd(repo) as src,rootfd(data_dir) as data,rootfd(lease,True) as dst:
        need(not os.listdir(dst),"receipt-private-lease")
        m=manifest(read_exact(data,"manifest.json",22597,end,DATA_PIN))
        protected_tree(repo,head,m,end)
        images={n:read_exact(data,f,z,end,h) for n,(f,z,h) in IMAGES.items()}
        os.mkdir("source",0o700,dir_fd=dst);before={}
        with parents(dst,("source",)) as work:
            for n,r in m["files"].items():
                b=read_exact(src,n,r["bytes"],end,r["sha256"])
                blob=b"blob "+str(len(b)).encode()+b"\0"
                need(hashlib.sha1(blob+b).hexdigest()==r["blob"],"receipt-git-blob")
                before[n]=sha(b);write_new(work,n,images.get(n,b),end)
        need(sha(canon(before))==PRE,"receipt-materialized-premap")
        verify_source(lease/"source",m,end)
    return {"scope":"source-receipt-only","head":head,"formalTree":FORMAL_TREE,
            "files":122,"before":PRE,"after":POST,"appleEvidence":False}
