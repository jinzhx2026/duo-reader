"""Fresh simulator only, exact historic stage0 read-only probe with strict identity and bounds."""
import hashlib,importlib.util,math,os,platform,re,subprocess as sp,sys,time,types
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
HOST='duo-devicectl-cap-workflow-draft/host.py';HOST_SHA='af392f255ac1a35d4a8da27dc58b41367b5338b4626b49e616fcad73f7f50316'
PROBE='duo-devicectl-cap-probe-draft/probe.py';PROBE_SHA='c70e70dcb4bdb7a7d79af56cf79ebb4ef83625ac4c73b1855c8966572e475e89'
V2='exact-uuid-cleanup-v2-draft/cleanup.py';V2_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
AB='start-ab/ab.py';AB_SHA='9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2'
DERIVED_SHA='d8fcd0857e87e3eaee77fbabca451fd1bb3a63c64c2823e28a45a0398ab46948'
RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(name,digest):
    p=CI/name;need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1,'unsafe exact source');raw=p.read_bytes();need(sha(raw)==digest,'exact source drift '+name);return raw
def module(name,path,digest):
    raw=pin(path,digest);m=types.ModuleType(name);m.__file__=str(CI/path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
v2=module('hardened_stage0_v2',V2,V2_SHA)
probe=module('hardened_stage0_probe',PROBE,PROBE_SHA)
def strict_inventory(obj):
    need(type(obj) is dict and type(obj.get('devices')) is dict and RUNTIME in obj['devices'],'complete runtime inventory required')
    seen={}
    for runtime,rows in obj['devices'].items():
        need(type(runtime) is str and bool(runtime) and type(rows) is list,'invalid inventory runtime/rows')
        for row in rows:
            need(type(row) is dict and row.get('state') in v2.STATES and type(row.get('name')) is str and bool(row['name']),'invalid inventory row')
            uid=v2.identity(row.get('udid'));need(uid not in seen,'duplicate canonical inventory UUID');seen[uid]=(runtime,row)
    return seen
def bounded_execute(argv, timeout):
    need(type(timeout) in (int,float) and math.isfinite(timeout) and 0<timeout<=180,'invalid stage0 command bound')
    p=v2.bounded_run(argv,timeout=timeout,check=False,capture_output=True,text=True)
    return p.returncode,v2.decode(p.stdout),v2.decode(p.stderr)
def bounded_boot(report,label,argv,timeout):
    expected={'command':(['xcrun','simctl','boot'],90),'status':(['xcrun','simctl','bootstatus'],180)}
    need(label in expected and argv[:3]==expected[label][0] and timeout==expected[label][1] and v2.identity(argv[3])==v2.identity(report['udid']) and (len(argv)==4 if label=='command' else argv[4:]==['-b']),'exact fresh simulator boot command')
    row={'step':label};report['stage']='boot-'+label;report.setdefault('bootSteps',[]).append(row);start=time.monotonic()
    try:
        rc,_,_=bounded_execute(argv,timeout);row['code']=rc;row['status']='ok' if rc==0 else 'nonzero';need(rc==0,'actual boot step failed')
    except sp.TimeoutExpired:row['status']='timeout';raise
    except Exception:row.setdefault('status','error');raise
    finally:row['seconds']=round(time.monotonic()-start,3)
def strict_cleanup(udid,report):
    need(v2.identity(udid)==v2.identity(report['udid']) and report.get('deviceCreated') is True,'cleanup only actual created UUID')
    result=v2.cleanup(udid);report['cleanupReport']=result;report['cleanupConfirmed']=result['cleanupConfirmed'] is True

def once(s,a,b):need(s.count(a)==1,'exact historical host anchor drift');return s.replace(a,b,1)
def derive(raw):
    need(sha(raw)==HOST_SHA,'exact historical host drift');s=raw.decode()
    s=once(s,'execute=probe.execute,boot=ab.boot_step,cleanup=ab.cleanup_device,','execute=bounded_execute,boot=bounded_boot,cleanup=strict_cleanup,')
    s=once(s,'report={"kind":"duo-devicectl-capability-readonly","recordingAttempted":False,','report={"kind":"duo-devicectl-capability-readonly","deviceScope":"fresh-disposable-simulator-only","physicalDeviceEvidence":False,"recordingAttempted":False,')
    s=once(s,'existing=probe.parse(get("preboot-devices",sim+["list","devices","-j"],45))["devices"]\n        probe.require(not any(row.get("name")==probe.NAME for rows in existing.values() for row in rows),','existing=strict_inventory(probe.parse(get("preboot-devices",sim+["list","devices","-j"],45)))\n        probe.require(not any(row.get("name")==probe.NAME for _,row in existing.values()),')
    s=once(s,'probe.require(not any(row.get("udid")==canonical for rows in existing.values() for row in rows),','probe.require(canonical.lower() not in existing,')
    result=s.encode();need(sha(result)==DERIVED_SHA,'exact hardened host postimage drift');return result

def run(*,out=Path('citation-proof'),execute=bounded_execute,boot=bounded_boot,cleanup=strict_cleanup,system=platform.system(),arch=platform.machine()):
    pin(AB,AB_SHA);raw=derive(pin(HOST,HOST_SHA));m=types.ModuleType('derived_hardened_stage0');m.__file__=str(CI/HOST)
    m.__dict__.update(bounded_execute=bounded_execute,bounded_boot=bounded_boot,strict_cleanup=strict_cleanup,strict_inventory=strict_inventory)
    previous=sys.modules.get('probe');sys.modules['probe']=probe;orig=probe.device_identity
    def identity(devices,runtimes,udid,model,os_version):
        inventory=strict_inventory(devices);need(v2.identity(udid) in inventory and inventory[v2.identity(udid)][0]==RUNTIME,'wrong or duplicate fresh postboot identity')
        return orig(devices,runtimes,udid,model,os_version)
    probe.device_identity=identity
    try:
        exec(compile(raw,m.__file__,'exec'),m.__dict__)
        report=m.run(out=out,execute=execute,boot=boot,cleanup=cleanup,system=system,arch=arch)
        need(report['fullEvidencePass'] is False and report['recordingAttempted'] is False and report['physicalDeviceEvidence'] is False,'diagnostic-only classification')
        return report
    finally:
        probe.device_identity=orig
        if previous is None:sys.modules.pop('probe',None)
        else:sys.modules['probe']=previous
if __name__=='__main__':
    os.umask(0o077);run();raise SystemExit(2)
