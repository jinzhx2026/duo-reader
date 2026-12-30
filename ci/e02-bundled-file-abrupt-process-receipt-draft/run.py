"""Run only the pinned generated benign Linux fixture, in private disposable directories."""
import os
import re
import resource
import stat
import subprocess
import tempfile

BIN = "/tmp/abrupt-fixture"
CAP = 1 << 20
TEMP = re.compile(r"record\.tmp\.[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}\Z")


def check(ok):
    if not ok:
        raise ValueError("ABRUPT_RUN_BLOCKED")


def signature(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,
            s.st_size,s.st_mtime_ns,s.st_ctime_ns)


def member(dfd,name):
    fd = os.open(name, os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC, dir_fd=dfd)
    try:
        s = os.fstat(fd)
        check(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600
              and s.st_uid==os.geteuid() and s.st_nlink==1 and 0<s.st_size<=CAP)
        start=signature(s)
        check(signature(os.stat(name,dir_fd=dfd,follow_symlinks=False))==start)
        b=bytearray()
        while True:
            a=os.read(fd,min(65536,CAP+1-len(b)))
            if not a: break
            b.extend(a); check(len(b)<=CAP)
        check(len(b)==s.st_size and signature(os.fstat(fd))==start)
        check(signature(os.stat(name,dir_fd=dfd,follow_symlinks=False))==start)
        return (start,bytes(b))
    finally:
        os.close(fd)


def snapshot(path,staged):
    dfd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        s=os.fstat(dfd); v=os.lstat(path)
        check(stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==0o700
              and s.st_uid==os.geteuid() and signature(s)==signature(v))
        names=sorted(os.listdir(dfd))
        check(len(names)==(2 if staged else 1) and "record.json" in names)
        temps=[n for n in names if n!="record.json"]
        check((len(temps)==1 and TEMP.fullmatch(temps[0]) is not None) if staged else not temps)
        items={n:member(dfd,n) for n in names}
        check(names==sorted(os.listdir(dfd)))
        check(signature(os.fstat(dfd))==signature(os.lstat(path))==signature(s))
        return (items,temps)
    finally:
        os.close(dfd)


def execute(args,status,pattern):
    # Bound child writes using inherited RLIMIT_FSIZE, no unbounded pipe.
    # Direct self-authored fixture never starts a subprocess. Timeout is a
    # failure, not a simulated abrupt checkpoint; only this owned child is reaped.
    with tempfile.TemporaryFile(dir="/tmp") as out,tempfile.TemporaryFile(dir="/tmp") as err:
        p=subprocess.Popen([BIN,*args],stdin=subprocess.DEVNULL,stdout=out,stderr=err,
                           cwd="/tmp",close_fds=True)
        try:
            rc=p.wait(timeout=12)
        except subprocess.TimeoutExpired:
            p.kill(); p.wait(timeout=3)
            raise ValueError("ABRUPT_TIMEOUT")
        out.seek(0); err.seek(0)
        data=out.read(512); errors=err.read(1)
        check(rc==status and not errors and len(data)<512)
        m=re.fullmatch(pattern,data)
        check(m is not None and int(m[1])==p.pid and p.pid>0)
        return p.pid


def main():
    check(os.path.realpath(BIN)==BIN)
    s=os.lstat(BIN)
    check(stat.S_ISREG(s.st_mode) and s.st_uid==os.geteuid() and s.st_nlink==1
          and not (stat.S_IMODE(s.st_mode)&0o022) and bool(s.st_mode&stat.S_IXUSR))
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(CAP,CAP))
    for label,point in (("GRACEFUL",0),("PRE_RENAME",1),("POST_RENAME_PRE_DIRSYNC",2),("POST_DIRSYNC_PRE_READBACK",3)):
        with tempfile.TemporaryDirectory(prefix="duo-record-file.",dir="/tmp") as path:
            if point:
                mode={1:"writer-pre",2:"writer-renamed",3:"writer-synced"}[point]
                writer=execute([mode,path],70+point,
                  rb"E02_ABRUPT_POINT_"+str(point).encode()+rb" pid=([1-9][0-9]*)\n")
            else:
                writer=execute(["writer",path],0,
                  rb"E02_FILE_PROCESS_WRITER_OK pid=([1-9][0-9]*) fileSync=2 dirSync=2 rename=2\n")
            before,temps=snapshot(path,point==1)
            if point==1:
                reader=execute(["reader-pre",path,str(writer),temps[0]],0,
                  rb"E02_ABRUPT_PRE_READER_OK pid=([1-9][0-9]*)\n")
            else:
                reader=execute(["reader",path,str(writer)],0,
                  rb"E02_FILE_PROCESS_READER_OK pid=([1-9][0-9]*)\n")
            check(reader!=writer)
            after,aftertemps=snapshot(path,point==1)
            check(after==before and aftertemps==temps)
        print("ABRUPT_CASE="+label+" RESULT=PASS DISTINCT_PROCESSES=YES MEMBERS_READONLY=YES",flush=True)
    print("ABRUPT_RECEIPT_OK CASES=4 POWER_LOSS=NOT_TESTED APP=NOT_RUN")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("ABRUPT_RUN_BLOCKED")
        raise SystemExit(1)
