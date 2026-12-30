"""Linux private synthetic bare-wire genesis only; no production owner or CAS."""
import os,stat
from preflight import bare,need
from observer import NAME,observe,compare_once,directory

STAGE=".index.genesis-stage"

def id_of(s):return (s.st_dev,s.st_ino)

def owned_stage(root_fd,fd):
    actual=os.stat(STAGE,dir_fd=root_fd,follow_symlinks=False)
    held=os.fstat(fd)
    need(id_of(actual)==id_of(held) and stat.S_ISREG(actual.st_mode)
         and actual.st_uid==os.geteuid()
         and stat.S_IMODE(actual.st_mode)==0o600)
    return held

def propose_existing(root_fd,expected,state,next_raw):
    """Comparison and lexical proposal only: no write for current-image paths."""
    bare(next_raw)
    need(compare_once(root_fd,expected,state)=="current-context-only")
    return "current-proposal-only"

def publish_genesis(root_fd,expected,state,grant,raw):
    """Private fixture root, cooperating same-process caller only.
    Any failure is HOLD/reconcile; a committed fixed member is NEVER removed.
    """
    bare(raw)
    need(compare_once(root_fd,expected,state,grant)=="genesis-context-only")
    need(id_of(directory(root_fd))==expected.root)
    fd=os.open(STAGE,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,
               0o600,dir_fd=root_fd)
    stage_live=True
    try:
        held=owned_stage(root_fd,fd);need(held.st_dev==expected.root[0] and held.st_nlink==1)
        written=0
        while written<len(raw):
            n=os.write(fd,raw[written:]);need(n>0);written+=n
        os.fsync(fd)
        # Verify complete staged bytes without publishing a partial index.
        os.lseek(fd,0,os.SEEK_SET)
        data=bytearray()
        while len(data)<=len(raw):
            chunk=os.read(fd,min(65536,len(raw)+1-len(data)))
            if not chunk:break
            data.extend(chunk)
        now=owned_stage(root_fd,fd)
        need(bytes(data)==raw and now.st_size==len(raw) and now.st_nlink==1
             and id_of(directory(root_fd))==expected.root)
        # Link fails atomically if index.json appears after admission. No overwrite.
        os.link(STAGE,NAME,src_dir_fd=root_fd,dst_dir_fd=root_fd,follow_symlinks=False)
        target=os.stat(NAME,dir_fd=root_fd,follow_symlinks=False)
        need(id_of(target)==id_of(now) and target.st_nlink==2)
        owned_stage(root_fd,fd)
        os.unlink(STAGE,dir_fd=root_fd);stage_live=False
        os.fsync(root_fd)
        found=observe(root_fd,expected.epoch,1)
        need(found.root==expected.root and found.raw==raw and found.member[:2]==id_of(now))
        return found
    finally:
        try:
            if stage_live:
                # Never unlink fixed index.json, and never clean an unrecognized stage.
                owned_stage(root_fd,fd)
                os.unlink(STAGE,dir_fd=root_fd)
                os.fsync(root_fd)
        finally:os.close(fd)
