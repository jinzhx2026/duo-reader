"""Blank ordinary iPhone capability only. No product, files, recording or keys."""
import json
import os
import platform
import re
import subprocess
import sys
import time

KIND="com.apple.CoreSimulator.SimDeviceType.iPhone-17"
MODEL="iPhone18,3"
BUILDS={"27.3":"27C47","27.2":"27B52"}
SIM=["xcrun","simctl"]

class Broken(Exception):
    pass

def call(label, args, seconds, env):
    before=time.monotonic()
    try:
        p=subprocess.run(args,env=env,capture_output=True,text=True,timeout=seconds)
        status="OK" if p.returncode==0 else "NONZERO"
        value=p.stdout if p.returncode==0 else None
    except subprocess.TimeoutExpired:
        status,value="TIMEOUT",None
    except (OSError,UnicodeError):
        status,value="ERROR",None
    print(label,status,round(time.monotonic()-before,1),flush=True)
    return value

def table(label,args,env):
    try: return json.loads(call(label,args,45,env))
    except (ValueError,TypeError): raise Broken()

def available(tag, runtime, version, env):
    rows=table(tag+"_INVENTORY",SIM+["list","runtimes","-j"],env)["runtimes"]
    return any(x["identifier"]==runtime and x["version"]==version and x.get("isAvailable") is True for x in rows)

def arm(version, provision):
    tag=version.replace(".","")
    runtime="com.apple.CoreSimulator.SimRuntime.iOS-"+version.replace(".","-")
    env=dict(os.environ,DEVELOPER_DIR=f"/Applications/Xcode_{version}.app/Contents/Developer")
    run=lambda name,args,t=45: call("IOS"+tag+"_"+name,args,t,env)
    key="IOS"+tag
    if run("XCODE",["xcodebuild","-version"]) != f"Xcode {version}\nBuild version {BUILDS[version]}\n":
        raise Broken()
    if run("SDK",["xcrun","--sdk","iphonesimulator","--show-sdk-version"]) != version+"\n":
        raise Broken()
    if not available(key,runtime,version,env):
        if provision:
            run("PROVISION",["xcodebuild","-downloadPlatform","iOS","-buildVersion",version],540)
        if not available(key,runtime,version,env):
            print(key+"_RUNTIME UNAVAILABLE",flush=True)
            return False
    raw=run("CREATE",SIM+["create","DuoBlankCapability"+tag,KIND,runtime],65)
    if not raw or not re.fullmatch(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}",raw.strip()):
        raise Broken()
    udid=raw.strip()
    try:
        boot=run("BOOT",SIM+["boot",udid],75)
        ready=run("BOOTSTATUS",SIM+["bootstatus",udid,"-b"],180)
        dev=table(key+"_DEVICES",SIM+["list","devices","-j"],env)["devices"]
        rows=[d for d in dev.get(runtime,[]) if d["udid"]==udid]
        if len(rows)!=1 or rows[0]["deviceTypeIdentifier"]!=KIND:
            raise Broken()
        if rows[0]["state"]!="Booted" or rows[0].get("isAvailable") is not True:
            return False
        if boot is None or ready is None:
            raise Broken()
        if run("MODEL",SIM+["getenv",udid,"SIMULATOR_MODEL_IDENTIFIER"]) != MODEL+"\n":
            raise Broken()
        if run("RUNTIME",SIM+["getenv",udid,"SIMULATOR_RUNTIME_VERSION"]) != version+"\n":
            raise Broken()
        return True
    finally:
        run("SHUTDOWN",SIM+["shutdown",udid],50)
        deleted=run("DELETE",SIM+["delete",udid],50)
        dev=table(key+"_AFTER_DELETE",SIM+["list","devices","-j"],env)["devices"]
        if deleted is None or any(d["udid"]==udid for rows in dev.values() for d in rows):
            raise Broken()

def compare():
    if platform.machine()!="arm64":
        raise Broken()
    if arm("27.3",True):
        print("NATIVE_273_READY")
        return 0
    print("NATIVE_273_UNAVAILABLE_ON_THIS_MAC")
    if arm("27.2",False):
        print("ORDINARY_272_READY_ONLY")
        return 0
    print("NO_BLANK_PHONE_READY")
    return 1

if __name__=="__main__":
    try: sys.exit(compare())
    except (Broken,ValueError,TypeError,KeyError):
        print("CAPABILITY_INCONCLUSIVE_NO_FALLBACK",flush=True)
        sys.exit(1)
