import os,tempfile
from unittest.mock import patch
from preflight import GenesisGrant,OwnerState,Refused
from observer import observe,NAME
from genesis import publish_genesis,propose_existing,STAGE

raw=b'{"groups":[{"id":"inbox","name":"Inbox","words":[]}],"volumes":[],"automatic":true}'
other=raw.replace(b"true",b"false")
state=OwnerState("synthetic",True,True,True,True)
count=0

def hold(fn):
    global count
    try:fn()
    except (Refused,OSError):count+=1;return
    raise AssertionError("unexpected pass")

def write(fd,name,data):
    out=os.open(name,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600,dir_fd=fd)
    with os.fdopen(out,"wb") as f:f.write(data)

def read(fd,name):
    x=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd)
    with os.fdopen(x,"rb") as f:return f.read()

def context(fd):
    old=observe(fd,"synthetic",0)
    return old,GenesisGrant(old.epoch,old.root,True,True,True,True)

def fresh_case(fn):
    with tempfile.TemporaryDirectory(prefix="duo-bare-genesis-") as path:
        fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:fn(fd)
        finally:os.close(fd)

def basic(fd):
    global count
    old,grant=context(fd)
    hold(lambda:publish_genesis(fd,old,state,None,raw))
    hold(lambda:publish_genesis(fd,old,state,GenesisGrant(old.epoch,old.root,True,False,True,True),raw))
    hold(lambda:publish_genesis(fd,old,state,grant,b'{"generation":1,"index":{}}'))
    hold(lambda:publish_genesis(fd,old,OwnerState("synthetic",True,False,True,True),grant,raw))
    assert os.listdir(fd)==[]
    found=publish_genesis(fd,old,state,grant,raw)
    assert found.raw==raw and found.generation==1 and found.root==old.root
    assert os.listdir(fd)==[NAME] and observe(fd,"synthetic",1)==found
    assert os.stat(NAME,dir_fd=fd,follow_symlinks=False).st_nlink==1
    count+=1
    hold(lambda:publish_genesis(fd,old,state,grant,other))
    assert observe(fd,"synthetic",1)==found
    assert propose_existing(fd,found,state,other)=="current-proposal-only"
    assert observe(fd,"synthetic",1)==found;count+=1
    hold(lambda:propose_existing(fd,found,state,b"bad"))
    assert observe(fd,"synthetic",1)==found
    os.unlink(NAME,dir_fd=fd)
    hold(lambda:propose_existing(fd,found,state,other))
    hold(lambda:publish_genesis(fd,found,state,grant,other))
    assert os.listdir(fd)==[]

def collision(fd):
    global count
    old,grant=context(fd)
    link=os.link
    # Test-controlled real competitor introduced immediately before actual link(2).
    def collide(*args,**kwargs):
        write(fd,NAME,other)
        return link(*args,**kwargs)
    with patch("os.link",side_effect=collide):
        hold(lambda:publish_genesis(fd,old,state,grant,raw))
    assert os.listdir(fd)==[NAME] and read(fd,NAME)==other
    assert os.stat(NAME,dir_fd=fd).st_nlink==1
    count+=1

def stale_stage(fd):
    old,grant=context(fd)
    write(fd,STAGE,b"owned by other fixture")
    hold(lambda:publish_genesis(fd,old,state,grant,raw))
    assert os.listdir(fd)==[STAGE] and read(fd,STAGE)==b"owned by other fixture"

def post_link_failure(fd):
    global count
    old,grant=context(fd)
    # Controlled fsync failure after stage unlink / visible fixed member.
    sync=os.fsync
    def failure(x):
        if x==fd:raise OSError("synthetic directory fsync failure")
        return sync(x)
    with patch("os.fsync",side_effect=failure):
        hold(lambda:publish_genesis(fd,old,state,grant,raw))
    assert os.listdir(fd)==[NAME] and read(fd,NAME)==raw
    # No rollback or automatic successful adoption.
    hold(lambda:publish_genesis(fd,old,state,grant,raw))
    count+=1

for f in (basic,collision,stale_stage,post_link_failure):fresh_case(f)
print("D04_BARE_CATALOG_GENESIS_SYNTHETIC_ONLY_OK controls="+str(count)+" production=NOT_TESTED external_CAS=NOT_PROVEN")
