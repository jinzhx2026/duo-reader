"""Offline-only revised POSIX primitives for one future sealed synthetic job."""
import hashlib
import os
import selectors
import signal
import stat
import subprocess
import time

TOTAL=1<<20
IDENTITY_TOTAL=768<<20
READ=16384
FLAGS=os.O_CLOEXEC|os.O_NOFOLLOW
HELD=("held",None,b"",b"")
UNREAPED=("direct-reap-unproved",None,b"",b"")
FAILED=("failed",None,b"",b"")

class Budget:
    """One monotonic epoch, hard provider wall separate, no deadline reset."""
    __slots__=("_origin","_deadline","_stop","stream_used","identity_reserved","interrupted","terminal")
    @property
    def origin(self):return self._origin
    @property
    def deadline(self):return self._deadline
    @property
    def stop(self):return self._stop
    def __init__(self,seconds=540,reserve=30):
        if type(seconds) not in (int,float) or type(reserve) not in (int,float) or not 0<reserve<seconds<=540:
            raise ValueError("budget")
        self._origin=time.monotonic()
        self._deadline=self._origin+seconds
        self._stop=self._deadline-reserve
        self.stream_used=0
        self.identity_reserved=0
        self.interrupted=False
        self.terminal=False
    def alarm(self,*_):
        self.interrupted=True
    def guard(self):
        if self.terminal or self.interrupted or time.monotonic()>=self.stop:
            self.terminal=True
            raise TimeoutError("hold")
    def deadline_for(self,seconds):
        self.guard()
        if type(seconds) not in (int,float) or not 0<seconds<=180:
            self.terminal=True
            raise ValueError("window")
        return min(self.stop,time.monotonic()+seconds)
    def reserve_identity(self,size):
        self.guard()
        if type(size) is not int or not 0<size<=IDENTITY_TOTAL-self.identity_reserved:
            self.terminal=True
            raise ValueError("cumulative identity cap")
        self.identity_reserved+=size
    def stream_count(self,count):
        self.guard()
        if not 0<=count<=TOTAL-self.stream_used:
            self.terminal=True
            raise ValueError("cumulative stream cap")
        self.stream_used+=count
    def install(self):
        signal.signal(signal.SIGINT,self.alarm)
        signal.signal(signal.SIGTERM,self.alarm)

def identity(s):
    return s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns,s.st_mode,s.st_uid,s.st_nlink

def same_regular(budget,root,rel,*,uid,cap,seconds,executable=False):
    end=budget.deadline_for(seconds)
    def check():
        budget.guard()
        if time.monotonic()>=end:
            budget.terminal=True
            raise TimeoutError("identity hold")
    try:
        if (type(rel) is not str or any(p in (".","..","") for p in rel.split("/"))
            or type(uid) is not int or type(cap) is not int or not 0<cap<=1<<28):
            raise ValueError("path")
        parts=rel.split("/")
        d=os.dup(root)
        fd=None
        try:
            for part in parts[:-1]:
                check()
                n=os.open(part,os.O_RDONLY|os.O_DIRECTORY|FLAGS,dir_fd=d)
                os.close(d);d=n
                s=os.fstat(d)
                if s.st_uid!=uid or s.st_mode&0o022:raise ValueError("ancestry")
            check()
            fd=os.open(parts[-1],os.O_RDONLY|os.O_NONBLOCK|FLAGS,dir_fd=d)
            s=os.fstat(fd)
            if (not stat.S_ISREG(s.st_mode) or s.st_uid!=uid or s.st_nlink!=1 or s.st_mode&0o022
                or not 0<s.st_size<=cap or executable and not s.st_mode&0o100):
                raise ValueError("regular")
            budget.reserve_identity(s.st_size)
            h=hashlib.sha256();n=0
            while n<s.st_size:
                check()
                b=os.read(fd,min(READ,s.st_size-n))
                if not b:raise ValueError("identity short read")
                n+=len(b)
                h.update(b)
            check()
            k=identity(s)
            if n!=s.st_size or identity(os.fstat(fd))!=k or identity(os.stat(parts[-1],dir_fd=d,follow_symlinks=False))!=k:
                raise ValueError("changed file")
            check()
            return k,h.hexdigest()
        finally:
            if fd is not None:os.close(fd)
            os.close(d)
    except (OSError,ValueError,TimeoutError,KeyboardInterrupt):
        budget.terminal=True
        raise

def capture(budget,argv,*,cwd,env,seconds):
    """Fixed caller must short-circuit until terminal after any uncertain result."""
    p=None;pipes=[];out=[bytearray(),bytearray()]
    try:
        end=budget.deadline_for(seconds)
        def remaining():
            budget.guard()
            result=end-time.monotonic()
            if result<=0:raise TimeoutError("call hold")
            return result
        remaining()
        p=subprocess.Popen(argv,cwd=cwd,env=env,shell=False,close_fds=True,
                           stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        pipes=[p.stdout,p.stderr]
        with selectors.DefaultSelector() as sel:
            for i,f in enumerate(pipes):
                os.set_blocking(f.fileno(),False);sel.register(f,selectors.EVENT_READ,i)
            while sel.get_map():
                for key,_ in sel.select(min(0.1,remaining())):
                    remaining()
                    left=TOTAL-budget.stream_used
                    # Hold at saturation if another read (even an EOF probe) is required.
                    # No sentinel byte beyond the physical cumulative cap is consumed.
                    if left<=0:raise ValueError("cumulative stream saturation")
                    try:b=os.read(key.fd,min(READ,left))
                    except BlockingIOError:continue
                    if not b:sel.unregister(key.fileobj)
                    else:
                        budget.stream_count(len(b))
                        out[key.data].extend(b)
            while p.poll() is None:
                time.sleep(min(0.02,remaining()))
            remaining()
        if p.returncode!=0:
            budget.terminal=True
            return FAILED
        return "complete",0,bytes(out[0]),bytes(out[1])
    except (OSError,ValueError,TimeoutError,KeyboardInterrupt,subprocess.TimeoutExpired):
        budget.terminal=True
        if p is not None:
            try:
                if p.poll() is None:p.kill()
                p.wait(timeout=max(0,min(3,budget.deadline-time.monotonic())))
            except (OSError,KeyboardInterrupt,subprocess.TimeoutExpired):
                return UNREAPED
        return HELD
    finally:
        for f in pipes:f.close()
