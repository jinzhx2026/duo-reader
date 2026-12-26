"""Bounded, disposable stage-0 host only. Always returns diagnostic failure."""
import json
import os
from pathlib import Path
import platform
import stat
import subprocess
import sys
import time
import uuid

sys.path.insert(0,str(Path("ci/duo-devicectl-cap-probe-draft").resolve()))
sys.path.insert(0,str(Path("ci/start-ab").resolve()))
import probe
import ab

OUT=Path("citation-proof")
FILES={"run.log","toolchain.txt","checks.json"}

def validate_files(out):
    probe.require(out.is_dir() and not out.is_symlink(),"unsafe diagnostic root")
    names={p.name for p in out.iterdir()}
    probe.require(bool(names) and names<=FILES,"unexpected diagnostic artifact")
    for name in names:
        info=(out/name).lstat()
        probe.require(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and 0<info.st_size<=32<<20,
                      "unsafe diagnostic artifact")

def run(*,out=OUT,execute=probe.execute,boot=ab.boot_step,cleanup=ab.cleanup_device,
        system=platform.system(),arch=platform.machine()):
    probe.require(not out.exists() and not out.is_symlink(),"nonfresh diagnostic path")
    report={"kind":"duo-devicectl-capability-readonly","recordingAttempted":False,
            "nativeHingeVerified":False,"sameCaseEvidence":False,"fullEvidencePass":False,
            "deviceCreated":False,"bootAttempted":False,"cleanupConfirmed":None,"stage":"preflight"}
    events=[];cache={};udid=None
    def get(label,argv,timeout=20,memo=False):
        report["stage"]=label
        rc,raw,err=execute(argv,timeout)
        probe.require(type(raw) is str and type(err) is str and len(raw.encode())+len(err.encode())<=probe.MAX,
                      "preflight diagnostic size bound")
        events.append({"label":label,"argv":argv,"returncode":rc,"stdout":raw,"stderr":err})
        probe.require(rc==0,label+" failed")
        if memo: cache[tuple(argv)]=(rc,raw,err)
        return raw
    def staged_exec(argv,timeout):
        # Exact same host preflight help retained and consumed once rather than
        # run again after boot. Other device observations are live after boot.
        key=tuple(argv)
        if key in cache: return cache.pop(key)
        return execute(argv,timeout)
    lines=None
    try:
        probe.require(system=="Darwin" and arch=="arm64","exact native arm64 host required")
        v=get("xcode",["xcodebuild","-version"],memo=True)
        sdk=get("sdk",["xcrun","--sdk","iphonesimulator","--show-sdk-version"],memo=True)
        lines=v.strip().splitlines()+sdk.strip().splitlines()
        probe.require(lines==probe.TOOLCHAIN,"exact installed SDK/build required")
        prefix=["xcrun","devicectl","device"]
        rh=get("recorder-help",prefix+["capture","screen-record","--help"],memo=True)
        dh=get("displays-help",prefix+["info","displays","--help"],memo=True)
        ih=get("details-help",prefix+["info","details","--help"],memo=True)
        probe.check_help(rh,dh,ih)
        sim=["xcrun","simctl"]
        runtimes=probe.parse(get("preboot-runtime",sim+["list","runtimes","-j"],45))["runtimes"]
        matches=[r for r in runtimes if r.get("identifier")==probe.RUNTIME]
        probe.require(len(matches)==1 and matches[0].get("isAvailable") is True and
                      matches[0].get("version")=="27.3" and matches[0].get("buildversion")==probe.BUILD,
                      "exact installed runtime unavailable; no download")
        types=probe.parse(get("preboot-device-type",sim+["list","devicetypes","-j"],45))["devicetypes"]
        probe.require(len([d for d in types if d.get("identifier")==probe.TYPE and d.get("name")=="iPhone Duo"])==1,
                      "exact Duo device type unavailable")
        existing=probe.parse(get("preboot-devices",sim+["list","devices","-j"],45))["devices"]
        probe.require(not any(row.get("name")==probe.NAME for rows in existing.values() for row in rows),
                      "existing dedicated name; no reuse or deletion by name")
        report["creationAttempted"]=True
        raw=get("create",sim+["create",probe.NAME,probe.TYPE,probe.RUNTIME],45).strip()
        canonical=str(uuid.UUID(raw)).upper()
        probe.require(raw.upper()==canonical,"invalid returned disposable UUID")
        probe.require(not any(row.get("udid")==canonical for rows in existing.values() for row in rows),
                      "returned device was not fresh")
        udid=canonical
        report["deviceCreated"]=True
        report["udid"]=udid
        report["bootAttempted"]=True
        report["stage"]="boot"
        boot(report,"command",sim+["boot",udid],90)
        boot(report,"status",sim+["bootstatus",udid,"-b"],180)
        report["stage"]="read-only-discovery"
        observed=probe.run_discovery(udid,out,staged_exec,system,arch)
        report["discovery"]=observed
        report["stage"]=observed["stage"]
    except Exception as exc:
        report["blocker"]=str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__
    finally:
        if udid is not None:
            try:
                cleanup(udid,report)
            except Exception as exc:
                report["cleanupConfirmed"]=False
                report["cleanupError"]=type(exc).__name__
        elif report.get("creationAttempted"):
            # Creation may have timed out before returning a UUID; never guess
            # a target or delete by name. This is explicitly unconfirmed.
            report["cleanupConfirmed"]=False
        if not out.exists(): out.mkdir(mode=0o700,exist_ok=False)
        probe.require(out.is_dir() and not out.is_symlink(),"unsafe diagnostic root")
        if lines is not None and not (out/"toolchain.txt").exists():
            with (out/"toolchain.txt").open("x") as f:f.write("\n".join(lines)+"\n")
        with (out/"run.log").open("a") as log:
            for row in events: print(json.dumps(row,ensure_ascii=True),file=log)
            print(json.dumps({"stage0Host":report},sort_keys=True),file=log)
        with (out/"checks.json").open("w") as f:json.dump(report,f,sort_keys=True)
        validate_files(out)
    return report

if __name__=="__main__":
    os.umask(0o077)
    run()
    # Explicit even if probe reached schema-review-required and cleanup passed.
    raise SystemExit(2)
