"""POSIX primitives only; no CLI or provider trust asserted."""
import hashlib
import os
import selectors
import stat
import subprocess
import time
CAP=1<<20
READ=16384
WINDOW=180
REAP=3
FLAGS=os.O_CLOEXEC|os.O_NOFOLLOW

def _key(s):
    return s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns,s.st_mode,s.st_uid,s.st_nlink

def stable_regular(root,rel,*,uid,cap,executable=False):
    if (type(rel) is not str or any(x in ("",".","..") for x in rel.split("/"))
        or type(uid) is not int or type(cap) is not int or not 0<cap<=1<<28):
        raise ValueError("unbound")
    parts=rel.split("/")
    d=os.dup(root); leaf=None
    try:
        for part in parts[:-1]:
            n=os.open(part,os.O_RDONLY|os.O_DIRECTORY|FLAGS,dir_fd=d)
            os.close(d);d=n
            s=os.fstat(d)
            if s.st_uid!=uid or s.st_mode&0o022:raise ValueError("ancestry")
        leaf=os.open(parts[-1],os.O_RDONLY|os.O_NONBLOCK|FLAGS,dir_fd=d)
        s=os.fstat(leaf)
        if (not stat.S_ISREG(s.st_mode) or s.st_uid!=uid or s.st_nlink!=1 or s.st_mode&0o022
            or not 0<s.st_size<=cap or executable and not s.st_mode&0o100):
            raise ValueError("regular")
        h=hashlib.sha256();remaining=cap;n=0
        while (block:=os.read(leaf,min(READ,remaining+1))):
            h.update(block);n+=len(block);remaining-=len(block)
            if remaining<0:raise ValueError("cap")
        k=_key(s)
        if n!=s.st_size or _key(os.fstat(leaf))!=k or _key(os.stat(parts[-1],dir_fd=d,follow_symlinks=False))!=k:
            raise ValueError("drift")
        return k,h.hexdigest()
    finally:
        if leaf is not None:os.close(leaf)
        os.close(d)

def capture(argv,*,cwd,env,seconds=WINDOW):
    """Bound one owned direct child. Hold discards data, never claims descendant cleanup."""
    held=("held",None,b"",b"")
    if type(seconds) not in (int,float) or not 0<seconds<=WINDOW:return held
    deadline=time.monotonic()+seconds
    p=None;pipes=[];out=[bytearray(),bytearray()]
    try:
        p=subprocess.Popen(argv,cwd=cwd,env=env,shell=False,close_fds=True,
                           stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        pipes=[p.stdout,p.stderr]
        with selectors.DefaultSelector() as sel:
            for i,f in enumerate(pipes):
                os.set_blocking(f.fileno(),False);sel.register(f,selectors.EVENT_READ,i)
            while sel.get_map():
                remain=deadline-time.monotonic()
                if remain<=0:raise TimeoutError
                for key,_ in sel.select(remain):
                    dest=out[key.data]
                    try:b=os.read(key.fd,min(READ,CAP+1-len(dest)))
                    except BlockingIOError:continue
                    if not b:sel.unregister(key.fileobj)
                    else:
                        dest.extend(b)
                        if len(dest)>CAP:raise ValueError("cap")
            remain=deadline-time.monotonic()
            if remain<=0:raise TimeoutError
            rc=p.wait(timeout=remain)
        if time.monotonic()>deadline:raise TimeoutError
        return "complete",rc,bytes(out[0]),bytes(out[1])
    except (OSError,ValueError,TimeoutError,subprocess.TimeoutExpired):
        if p is not None:
            try:
                if p.poll() is None:p.kill()
                p.wait(timeout=REAP)
            except (OSError,subprocess.TimeoutExpired):
                return "reap-unproved",None,b"",b""
        return held
    finally:
        for f in pipes:f.close()
