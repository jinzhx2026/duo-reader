import os,tempfile
from unittest.mock import patch
from preflight import OwnerState,Refused
from observer import observe,NAME
from replace import FixtureAttempt,STAGE

raw=b'{"groups":[{"id":"inbox","name":"Inbox","words":[]}],"volumes":[],"automatic":true}'
new=raw.replace(b"true",b"false")
external=raw.replace(b"Inbox",b"Competing")
state=OwnerState("synthetic",True,True,True,True)
count=0

def hold(fn):
    global count
    try:fn()
    except (Refused,OSError):count+=1;return
    raise AssertionError("unexpected pass")

def write(fd,name,data,flags=os.O_CREAT|os.O_EXCL):
    x=os.open(name,os.O_WRONLY|flags|os.O_NOFOLLOW,0o600,dir_fd=fd)
    with os.fdopen(x,"wb") as f:f.write(data)

def run_case(fn):
    with tempfile.TemporaryDirectory(prefix="duo-bare-replace-") as path:
        fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            write(fd,NAME,raw)
            fn(fd,observe(fd,"synthetic",1))
        finally:os.close(fd)

def fresh_process_read(fd,wanted):
    # A distinct actual PID performs a fresh descriptor-relative read. No restart authority.
    pid=os.fork()
    if pid==0:
        try:
            got=observe(fd,wanted.epoch,wanted.generation)
            os._exit(0 if got==wanted else 9)
        except BaseException:os._exit(8)
    actual,status=os.waitpid(pid,0);assert actual==pid and os.WIFEXITED(status) and os.WEXITSTATUS(status)==0

def success(fd,old):
    global count
    at=FixtureAttempt(old,state)
    found=at.replace(fd,new)
    assert found.raw==new and found.generation==2 and found.root==old.root
    assert found.member[:2]!=old.member[:2] and observe(fd,"synthetic",2)==found
    assert os.listdir(fd)==[NAME]
    fresh_process_read(fd,found);count+=1
    hold(lambda:at.replace(fd,raw))
    hold(lambda:FixtureAttempt(old,state).replace(fd,new))
    assert observe(fd,"synthetic",2)==found

def refused(fd,old):
    hold(lambda:FixtureAttempt(old,state).replace(fd,raw))
    hold(lambda:FixtureAttempt(old,state).replace(fd,b"bad"))
    hold(lambda:FixtureAttempt(old,OwnerState("synthetic",True,True,False,True)).replace(fd,new))
    assert observe(fd,"synthetic",1)==old
    write(fd,STAGE,b"other stage")
    hold(lambda:FixtureAttempt(old,state).replace(fd,new))
    assert set(os.listdir(fd))=={NAME,STAGE}
    os.unlink(STAGE,dir_fd=fd)
    os.unlink(NAME,dir_fd=fd)
    hold(lambda:FixtureAttempt(old,state).replace(fd,new))
    assert os.listdir(fd)==[]

def before_replace(fd,old):
    global count
    at=FixtureAttempt(old,state)
    with patch("os.replace",side_effect=OSError("controlled before rename")):
        hold(lambda:at.replace(fd,new))
    assert observe(fd,"synthetic",1)==old and os.listdir(fd)==[NAME]
    fresh_process_read(fd,old);count+=1
    hold(lambda:at.replace(fd,new))

def before_compare_conflict(fd,old):
    global count
    fsync=os.fsync
    def cut(x):
        result=fsync(x)
        if x!=fd:write(fd,NAME,external,os.O_TRUNC)
        return result
    at=FixtureAttempt(old,state)
    with patch("os.fsync",side_effect=cut):
        hold(lambda:at.replace(fd,new))
    changed=observe(fd,"synthetic",1)
    assert changed.member[:2]==old.member[:2] and changed.raw==external and os.listdir(fd)==[NAME]
    hold(lambda:at.replace(fd,new))
    fresh_process_read(fd,changed);count+=1

def after_replace(fd,old):
    global count
    at=FixtureAttempt(old,state)
    fsync=os.fsync
    def cut(x):
        if x==fd:raise OSError("controlled directory fsync after rename")
        return fsync(x)
    with patch("os.fsync",side_effect=cut):
        hold(lambda:at.replace(fd,new))
    now=observe(fd,"synthetic",1)
    assert now.raw==new and now.member[:2]!=old.member[:2] and os.listdir(fd)==[NAME]
    # Fresh observation proves visibility only, not durability/ACK or authorization.
    fresh_process_read(fd,now);count+=1
    hold(lambda:at.replace(fd,raw))
    hold(lambda:FixtureAttempt(old,state).replace(fd,new))
    assert observe(fd,"synthetic",1)==now

for f in (success,refused,before_replace,before_compare_conflict,after_replace):run_case(f)
print("D04_BARE_CATALOG_REPLACE_SYNTHETIC_ONLY_OK controls="+str(count)+" production=NOT_TESTED external_CAS=NOT_PROVEN")
