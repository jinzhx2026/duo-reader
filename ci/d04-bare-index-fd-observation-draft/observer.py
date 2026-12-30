"""Linux synthetic private-root read-only observer, not an authority or writer."""
import os,stat
from preflight import Observed, LIMIT, need, bare, preflight

NAME="index.json"

def stamp(s):
    return (s.st_dev,s.st_ino,s.st_mtime_ns,s.st_ctime_ns)

def full(s):
    return (stamp(s),s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size)

def directory(fd):
    s=os.fstat(fd)
    need(stat.S_ISDIR(s.st_mode) and s.st_uid==os.geteuid()
         and stat.S_IMODE(s.st_mode)==0o700)
    return s

def safe_member(s,root):
    need(stat.S_ISREG(s.st_mode) and s.st_dev==root.st_dev
         and s.st_uid==os.geteuid() and s.st_nlink==1
         and stat.S_IMODE(s.st_mode)==0o600
         and 0<s.st_size<=LIMIT)

def member(fd):
    try:return os.stat(NAME,dir_fd=fd,follow_symlinks=False)
    except FileNotFoundError:return None

def observe(root_fd,epoch,generation):
    """Caller owns an already admitted FD. Does not resolve root path or issue authority."""
    before=directory(root_fd); root=(before.st_dev,before.st_ino)
    first=member(root_fd)
    if first is None:
        # Do not classify absence as genesis. Nonempty root is withheld.
        need(os.listdir(root_fd)==[] and member(root_fd) is None)
        need(full(directory(root_fd))==full(before))
        return Observed(epoch,generation,root,None,None)
    safe_member(first,before)
    fd=os.open(NAME,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=root_fd)
    try:
        f=os.fstat(fd);safe_member(f,before);need(full(f)==full(first))
        raw=bytearray()
        while len(raw)<=LIMIT:
            chunk=os.read(fd,min(65536,LIMIT+1-len(raw)))
            if not chunk:break
            raw.extend(chunk)
        need(0<len(raw)<=LIMIT and len(raw)==f.st_size)
        end=os.fstat(fd);same=member(root_fd)
        need(same is not None and full(end)==full(same)==full(f)
             and full(directory(root_fd))==full(before))
        data=bytes(raw);bare(data)
        return Observed(epoch,generation,root,stamp(f),data)
    finally:os.close(fd)

def compare_once(root_fd,expected,state,genesis=None):
    """Read once then compare exact relation, not CAS or a post-return lock."""
    return preflight(expected,observe(root_fd,expected.epoch,expected.generation),state,genesis)
