"""Private cooperating Linux fixture, NOT external CAS or production ownership."""
import os,stat,threading
from preflight import bare,need
from observer import NAME,observe,compare_once,directory

STAGE=".index.replace-stage"

def ident(s):return (s.st_dev,s.st_ino)

def stage_matches(root_fd,fd):
    s=os.stat(STAGE,dir_fd=root_fd,follow_symlinks=False)
    held=os.fstat(fd)
    need(ident(s)==ident(held) and stat.S_ISREG(s.st_mode)
         and s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)==0o600 and s.st_nlink==1)
    return held

class FixtureAttempt:
    """Explicit one-shot, same process/thread synthetic intent; not a lock or issuer."""
    def __init__(self,expected,state):
        self.expected,self.state=expected,state
        self.pid,self.thread=os.getpid(),threading.get_ident()
        self.spent=False
    def replace(self,root_fd,raw):
        need(not self.spent and self.pid==os.getpid() and self.thread==threading.get_ident())
        self.spent=True
        return _replace(root_fd,self.expected,self.state,raw)

def _replace(root_fd,expected,state,raw):
    bare(raw)
    need(expected.member is not None and raw!=expected.raw and expected.generation<2**63-1)
    need(compare_once(root_fd,expected,state)=="current-context-only")
    need(ident(directory(root_fd))==expected.root and os.listdir(root_fd)==[NAME])
    fd=os.open(STAGE,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,
               0o600,dir_fd=root_fd)
    stage_live=True
    try:
        held=stage_matches(root_fd,fd)
        need(held.st_dev==expected.root[0])
        n=0
        while n<len(raw):
            wrote=os.write(fd,raw[n:]);need(wrote>0);n+=wrote
        os.fsync(fd)
        os.lseek(fd,0,os.SEEK_SET);buf=bytearray()
        while len(buf)<=len(raw):
            chunk=os.read(fd,min(65536,len(raw)+1-len(buf)))
            if not chunk:break
            buf.extend(chunk)
        s=stage_matches(root_fd,fd)
        need(bytes(buf)==raw and s.st_size==len(raw)
             and set(os.listdir(root_fd))=={NAME,STAGE})
        # Final synchronous cooperating observation. NOT CAS versus other owners.
        need(compare_once(root_fd,expected,state)=="current-context-only")
        need(ident(stage_matches(root_fd,fd))==ident(s))
        os.replace(STAGE,NAME,src_dir_fd=root_fd,dst_dir_fd=root_fd)
        stage_live=False
        os.fsync(root_fd)
        now=observe(root_fd,expected.epoch,expected.generation+1)
        need(now.raw==raw and now.root==expected.root and now.member[:2]==ident(s)
             and now.member[:2]!=expected.member[:2] and os.listdir(root_fd)==[NAME])
        return now
    finally:
        try:
            if stage_live:
                # No rollback of canonical member. On ambiguous cleanup retain HOLD.
                stage_matches(root_fd,fd)
                os.unlink(STAGE,dir_fd=root_fd)
                os.fsync(root_fd)
        finally:os.close(fd)
