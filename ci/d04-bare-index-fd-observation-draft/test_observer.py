"""Synthetic private temporary directory only. No real catalogue or user data."""
import os,sys,stat,tempfile,json
from preflight import Observed,OwnerState,GenesisGrant,Refused,LIMIT
from observer import observe,compare_once,NAME
count=0
def case(fn,expected):
    global count
    try:r=fn()
    except (Refused,OSError):r="HOLD"
    assert r==expected,(count,r,expected)
    count+=1

raw=b'{"groups":[{"id":"inbox","name":"Inbox","words":[]}],"volumes":[],"automatic":true}'
raw2=raw.replace(b"true",b"false")
def write(fd,data):
    f=os.open(NAME,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600,dir_fd=fd)
    with os.fdopen(f,"wb") as out:out.write(data)

with tempfile.TemporaryDirectory(prefix="duo-bare-observation-") as root:
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        state=OwnerState("synthetic",True,True,True,True)
        empty=observe(fd,"synthetic",0)
        grant=GenesisGrant(empty.epoch,empty.root,True,True,True,True)
        case(lambda:compare_once(fd,empty,state,grant),"genesis-context-only")
        case(lambda:compare_once(fd,empty,state),"HOLD")
        case(lambda:compare_once(fd,empty,state,GenesisGrant(empty.epoch,empty.root,True,False,True,True)),"HOLD")
        os.mkdir("unresolved",dir_fd=fd)
        case(lambda:compare_once(fd,empty,state,grant),"HOLD")
        os.rmdir("unresolved",dir_fd=fd)
        write(fd,raw)
        current=observe(fd,"synthetic",1)
        assert current.raw==raw
        def stable():
            st=os.stat(NAME,dir_fd=fd,follow_symlinks=False)
            r=compare_once(fd,current,state)
            after=os.stat(NAME,dir_fd=fd,follow_symlinks=False)
            assert (st.st_ino,st.st_mtime_ns,st.st_ctime_ns,st.st_size)==(after.st_ino,after.st_mtime_ns,after.st_ctime_ns,after.st_size)
            return r
        case(stable,"current-context-only")
        case(lambda:compare_once(fd,empty,state,grant),"HOLD")
        case(lambda:compare_once(fd,current,state,grant),"HOLD")
        case(lambda:compare_once(fd,current,OwnerState("synthetic",True,False,True,True)),"HOLD")
        case(lambda:compare_once(fd,current,OwnerState("wrong",True,True,True,True)),"HOLD")
        # Same inode and changed bytes.
        out=os.open(NAME,os.O_WRONLY|os.O_TRUNC,dir_fd=fd)
        with os.fdopen(out,"wb") as f:f.write(raw2)
        assert os.stat(NAME,dir_fd=fd).st_ino==current.member[1]
        case(lambda:compare_once(fd,current,state),"HOLD")
        # Replace with original bytes, guaranteed different inode by holding old file open.
        old=os.open(NAME,os.O_RDONLY,dir_fd=fd)
        try:
            os.unlink(NAME,dir_fd=fd);write(fd,raw)
            assert os.stat(NAME,dir_fd=fd).st_ino!=current.member[1]
            case(lambda:compare_once(fd,current,state),"HOLD")
        finally:os.close(old)
        current2=observe(fd,"synthetic",2)
        os.unlink(NAME,dir_fd=fd)
        case(lambda:compare_once(fd,current2,state),"HOLD")
        os.symlink("missing",NAME,dir_fd=fd)
        case(lambda:compare_once(fd,empty,state,grant),"HOLD")
        os.unlink(NAME,dir_fd=fd)
        write(fd,raw);os.rename(NAME,"other",src_dir_fd=fd,dst_dir_fd=fd)
        os.symlink("other",NAME,dir_fd=fd)
        case(lambda:observe(fd,"synthetic",2),"HOLD")
        os.unlink(NAME,dir_fd=fd)
        os.link("other",NAME,src_dir_fd=fd,dst_dir_fd=fd)
        case(lambda:observe(fd,"synthetic",2),"HOLD")
        os.unlink(NAME,dir_fd=fd);os.unlink("other",dir_fd=fd)
        os.mkfifo(NAME,0o600,dir_fd=fd)
        case(lambda:observe(fd,"synthetic",2),"HOLD")
        os.unlink(NAME,dir_fd=fd);os.mkdir(NAME,dir_fd=fd)
        case(lambda:observe(fd,"synthetic",2),"HOLD")
        os.rmdir(NAME,dir_fd=fd);write(fd,b"")
        case(lambda:observe(fd,"synthetic",2),"HOLD")
        os.unlink(NAME,dir_fd=fd);write(fd,b'{"generation":1,"index":{}}')
        case(lambda:observe(fd,"synthetic",2),"HOLD")
        os.unlink(NAME,dir_fd=fd);write(fd,raw)
        os.chmod(NAME,0o644,dir_fd=fd)
        case(lambda:observe(fd,"synthetic",2),"HOLD")
        os.unlink(NAME,dir_fd=fd);write(fd,b"x"*(LIMIT+1))
        case(lambda:observe(fd,"synthetic",2),"HOLD")
        os.unlink(NAME,dir_fd=fd);write(fd,raw)
        os.fchmod(fd,0o755)
        case(lambda:observe(fd,"synthetic",2),"HOLD")
        os.fchmod(fd,0o700)
        with tempfile.TemporaryDirectory(prefix="duo-bare-foreign-") as foreign:
            other=os.open(foreign,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
            try:
                write(other,raw)
                case(lambda:compare_once(other,current2,state),"HOLD")
            finally:os.close(other)
    finally:os.close(fd)
print("D04_BARE_CATALOG_FD_SYNTHETIC_ONLY_OK controls="+str(count)+" production=NOT_TESTED darwin=NOT_RUN")
