"""Nonblocking cooperative stage access; does not launch or stop any native command."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from coordinator import load_module, ADMISSION, require, sha

DRAFT="ci/pdf-deadline-coordinator-draft/stage.py"
OLD="ci/pdf-deadline-admission-draft/admission.py"
OLD_DERIVED="96d8dde99781534d08daa2b544ea59f6788085edd10d43595648e4d2364f7376"
DERIVED="925e8565daf77433cc6b227f70569690e2ccee2fff43f230c34e62913eb3a260"

def transform(raw,a):
    first=a.transform(raw)
    require(sha(first)==OLD_DERIVED,"committed admission transform drift")
    text=first.decode()
    note='  python3 -I -B '+OLD+' cleanup "$PHONE_UDID" || rc=1\n'
    anchor='  then rc=1; fi\n  exit "$rc"\n'
    require(text.count(note)==1 and text.count(anchor)==1,"original cleanup anchor drift")
    # Ledger failure cannot obstruct starting the actual EXIT cleanup.
    text=text.replace(note,"",1).replace(anchor,'  then rc=1; fi\n'+note+'  exit "$rc"\n',1)
    require(text.count(OLD)==14,"unexpected admitted stage count")
    return text.replace(OLD,DRAFT).encode()

def access(root,a,path,mode,value,*,clock=time.monotonic):
    a.check_parent(path)
    flags=(os.O_WRONLY|os.O_EXCL|os.O_CREAT if mode=="init" else os.O_RDWR)|os.O_NOFOLLOW|os.O_NONBLOCK
    fd=os.open(path,flags,0o600)
    with os.fdopen(fd,"wb" if mode=="init" else "r+b") as f:
        # No waiting on another writer, including during cleanup note.
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        st=os.fstat(f.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o600 and st.st_size<=a.MAX_LEDGER,
                "unsafe ledger file")
        if mode=="init":
            row=a.init_row(root,float(value),a.clock(clock()))
            timeline=a.helper(root).Plan(**a.PLAN).timeline(row["now"])
        else:
            raw=f.read(a.MAX_LEDGER+1)
            require(len(raw)==st.st_size and raw.endswith(b"\n"),"ledger truncated")
            rows=[json.loads(line,object_pairs_hook=a.unique_pairs) for line in raw.decode().splitlines()]
            timeline,*_=a.replay(root,rows)
            # Resample only after lock/read/replay (not before lock).
            row=a.next_row(root,rows,mode,a.clock(clock()),value)
        encoded=(json.dumps(row,sort_keys=True,allow_nan=False)+"\n").encode()
        require(st.st_size+len(encoded)<=a.MAX_LEDGER,"ledger too large")
        f.seek(0,os.SEEK_END);f.write(encoded);f.flush();os.fsync(f.fileno())
        # Admission log is an attempt, not evidence of command start. If
        # append/fsync consumed the allowance, fail before launching command.
        after=a.clock(clock());require(after>=row["now"],"monotonic regression")
        if row["kind"]=="admitted":
            require(a.decision(timeline,after,row["allowance"]),"full phase allowance lost after durable admission")
        elif row["kind"]=="init":
            require(after-row["setup_start"]<=a.PLAN["setup_margin"],"setup margin lost during ledger initialization")
    return row

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("admit","register","cleanup"))
    p.add_argument("value");args=p.parse_args();root=Path.cwd()
    a=load_module(root,ADMISSION,"pdf_admission")
    path=os.environ.get(a.ENV);require(path is not None,"private ledger required")
    row=access(root,a,Path(path),args.mode,args.value)
    return 1 if row["kind"]=="denied" else 0
if __name__=="__main__":raise SystemExit(main())
