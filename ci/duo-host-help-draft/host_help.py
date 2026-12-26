"""Dormant host-only help diagnostic. No device inventory/creation/boot/capture."""
import argparse
import json
import os
from pathlib import Path
import platform
import stat
import subprocess
import tempfile
import time

TOOLCHAIN=("Xcode 27.3","Build version 27C47","27.3")
DEVELOPER="/Applications/Xcode_27.3.app/Contents/Developer"
COMMANDS=(
    ("version",("xcodebuild","-version")),
    ("sdk",("xcrun","--sdk","iphonesimulator","--show-sdk-version")),
    ("recorder-help",("xcrun","devicectl","device","capture","screen-record","--help")),
    ("display-help",("xcrun","devicectl","device","info","displays","--help")),
    ("details-help",("xcrun","devicectl","device","info","details","--help")),
)
MARKER="COREDEVICE_HOST_HELP_V1"
MAX=256<<10

def execute(argv,timeout):
    # No shell; stdout/stderr never inherit the workflow console.
    with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        result=subprocess.run(argv,stdout=out,stderr=err,timeout=timeout,check=False)
        size=os.fstat(out.fileno()).st_size+os.fstat(err.fileno()).st_size
        if size>MAX: raise ValueError("diagnostic output size")
        out.seek(0);err.seek(0)
        return result.returncode,out.read(MAX+1).decode("utf8","strict"),err.read(MAX+1).decode("utf8","strict")

def run(log,*,executor=execute,clock=time.monotonic,system=platform.system(),arch=platform.machine(),developer=None):
    # Existing private D09 run.log only. Never create or follow a public log.
    log=Path(log)
    folder=log.parent.lstat()
    if (log.name!="run.log" or not stat.S_ISDIR(folder.st_mode)
            or folder.st_mode&0o077 or folder.st_uid!=os.getuid()):raise ValueError("private log directory required")
    fd=os.open(log,os.O_WRONLY|os.O_APPEND|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"a") as stream:
        info=os.fstat(fd)
        if not (stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid==os.getuid()
                and not info.st_mode&0o077):raise ValueError("private regular log required")
        def emit(row):
            print(MARKER+" "+json.dumps(row,sort_keys=True,ensure_ascii=True),file=stream,flush=True)
        start=clock();deadline=start+50
        summary={"type":"summary","kind":"host-help-only","commandsAttempted":0,"deviceTouched":False,
                 "recordingAttempted":False,"capabilityEvidence":False,"productEvidence":False,"complete":False}
        try:
            if system!="Darwin" or arch!="arm64" or developer!=DEVELOPER:raise ValueError("unexpected host/toolchain path")
            values=[]
            for label,argv in COMMANDS:
                remaining=deadline-clock()
                if remaining<=0:raise TimeoutError("host-help deadline")
                summary["commandsAttempted"]+=1
                rc,raw,err=executor(argv,min(10,remaining))
                if type(rc) is not int or type(raw) is not str or type(err) is not str or len(raw.encode())+len(err.encode())>MAX:
                    raise ValueError("invalid diagnostic output")
                emit({"type":"command","label":label,"argv":argv,"returnCode":rc,"stdout":raw,"stderr":err})
                if rc:raise RuntimeError("command failed")
                values.append(raw.strip())
                if label=="sdk" and tuple(values[0].splitlines()+values[1].splitlines())!=TOOLCHAIN:
                    raise ValueError("toolchain mismatch")
            if clock()>deadline:raise TimeoutError("host-help deadline")
            summary["complete"]=True
        except (OSError,ValueError,RuntimeError,TimeoutError,subprocess.TimeoutExpired) as exc:
            # Error type only; raw data has already been confined to private log.
            summary["blocker"]=type(exc).__name__
        finally:
            summary["seconds"]=round(clock()-start,3)
            emit(summary)
        return summary["complete"]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--log",required=True,type=Path)
    args=p.parse_args()
    try:
        return 0 if run(args.log,developer=os.environ.get("DEVELOPER_DIR")) else 2
    except (OSError,ValueError):return 2

if __name__=="__main__":raise SystemExit(main())
