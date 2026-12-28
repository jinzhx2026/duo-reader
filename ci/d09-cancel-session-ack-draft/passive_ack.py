"""Bounded synthetic host-side primitive; does not observe or claim native callbacks."""
import ctypes
import json
import os
import re
import stat
import sys
import time
import uuid
from dataclasses import dataclass

ORDER=("baseline","cancel-1","cancel-2","settled")
EVENTS=("picked","cancelled","cancelled","none")
UUID=r"[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}"
MAX_REQUEST=2048

def need(ok):
    if not ok: raise ValueError("passive ACK precondition rejected")
def stamp(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read_request(fd,name):
    f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd)
    try:
        before=os.fstat(f)
        need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<before.st_size<=MAX_REQUEST)
        raw=os.read(f,MAX_REQUEST+1)
        after=os.fstat(f)
        need(len(raw)==before.st_size and stamp(before)==stamp(after))
        need(stamp(os.stat(name,dir_fd=fd,follow_symlinks=False))==stamp(after))
        return raw,stamp(after)
    finally: os.close(f)
def rename_exclusive(fd,src,dst):
    libc=ctypes.CDLL(None,use_errno=True)
    if sys.platform=="darwin":
        rename=getattr(libc,"renameatx_np",None); flags=0x00000004 # RENAME_EXCL
    elif sys.platform.startswith("linux"):
        rename=getattr(libc,"renameat2",None); flags=1 # RENAME_NOREPLACE, reference only
    else:rename=None;flags=0
    need(rename is not None)
    rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    rename.restype=ctypes.c_int
    if rename(fd,os.fsencode(src),fd,os.fsencode(dst),flags):
        err=ctypes.get_errno()
        raise OSError(err,"exclusive ACK rename rejected")

@dataclass(frozen=True)
class Receipt:
    # The actual authorized observer that constructs this object is not supplied.
    session:str
    expected_session:str
    step:int
    event:str
    prior:float
    callback:float
    snapshot:float
    approved_stores:bool
    before:tuple
    after:tuple

def publish(fd, stage, nonce, receipt, deadline, *, expected_session, now=time.monotonic, cancelled=lambda:False):
    need(type(stage) is str and stage in ORDER and type(nonce) is str and re.fullmatch(UUID,nonce))
    root=os.fstat(fd)
    need(stat.S_ISDIR(root.st_mode) and root.st_uid==os.geteuid() and root.st_mode&0o077==0)
    i=ORDER.index(stage)
    # Independently pre-admitted by the host, not supplied from request or receipt.
    need(type(expected_session) is str and re.fullmatch(UUID,expected_session))
    need(type(receipt.session) is str and type(receipt.expected_session) is str
         and receipt.session==receipt.expected_session==expected_session and type(receipt.step) is int
         and receipt.step==i and receipt.event==EVENTS[i] and receipt.approved_stores is True)
    need(receipt.before==receipt.after and len(receipt.before)==4) # remains immutable through cancellation
    t=now();need(not cancelled() and receipt.prior<receipt.callback<=receipt.snapshot<=t<deadline<=t+75)
    name=stage+".json"; ack=name+".ack"; raw,identity=read_request(fd,name)
    def unique(items):
        o=dict(items);need(len(items)==len(o));return o
    request=json.loads(raw,object_pairs_hook=unique)
    need(type(request) is dict and set(request)=={"stage","nonce","session","epoch"}
         and request["stage"]==stage and request["nonce"]==nonce
         and type(request["session"]) is str and request["session"]==receipt.session==expected_session)
    import math
    need(type(request["epoch"]) in (float,int) and math.isfinite(request["epoch"]) and request["epoch"]>0)
    leaf=".ack-"+uuid.uuid4().hex
    f=os.open(leaf,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd)
    owned=os.fstat(f)
    try:
        data=nonce.encode("ascii");need(os.write(f,data)==36);os.fsync(f)
        need(stamp(os.stat(leaf,dir_fd=fd,follow_symlinks=False))==stamp(os.fstat(f)))
        need(read_request(fd,name)==(raw,identity) and not cancelled() and now()<deadline)
        rename_exclusive(fd,leaf,ack)
        need(now()<=deadline and not cancelled())
        return "published-exact-ack"
    finally:
        os.close(f)
        try: actual=os.stat(leaf,dir_fd=fd,follow_symlinks=False)
        except FileNotFoundError:pass
        else:
            if (actual.st_dev,actual.st_ino)==(owned.st_dev,owned.st_ino):os.unlink(leaf,dir_fd=fd)
