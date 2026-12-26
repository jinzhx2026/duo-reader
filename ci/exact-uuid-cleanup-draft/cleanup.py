"""Dormant exact-UUID cleanup adapter. No automatic integration or activation."""
import json, re, subprocess, time, uuid

RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
SIM=['xcrun','simctl']

def identity(value):
    if not isinstance(value,str) or not re.fullmatch(r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}',value):
        raise ValueError('invalid UUID')
    return str(uuid.UUID(value)).lower()

def pairs(items):
    result={}
    for k,v in items:
        if k in result: raise ValueError('duplicate inventory member')
        result[k]=v
    return result

def inventory_state(raw, fresh):
    """Strict complete unfiltered inventory, exact runtime and UUID, no ambiguous rows."""
    target=identity(fresh)
    inv=json.loads(raw, object_pairs_hook=pairs)
    devs=inv['devices']
    if not isinstance(devs,dict) or RUNTIME not in devs:
        raise ValueError('expected runtime missing')
    seen=set(); found=None
    for runtime,rows in devs.items():
        if not isinstance(runtime,str) or not isinstance(rows,list): raise ValueError('inventory shape')
        for row in rows:
            uid=identity(row['udid'])
            if uid in seen: raise ValueError('duplicate UUID')
            seen.add(uid)
            if uid==target:
                if runtime!=RUNTIME: raise ValueError('fresh UUID in unexpected runtime')
                state=row['state']
                if state not in ('Shutdown','Booted','Booting','Shutting Down','Creating'): raise ValueError('unknown state')
                found=state
    return found

def cleanup(fresh, run=subprocess.run, now=time.monotonic):
    """Caller must bind fresh to this run's actual successful create, never an input UUID.

    A bounded shutdown timeout may be followed by a distinct positive
    exact-device Shutdown observation before deletion, recorded separately. All
    initial command/verification failures remain strict failure, even if later
    absence is confirmed. Final complete inventory absence independently required.
    Always attempt the exact UUID deletion even when shutdown verification fails.
    """
    identity(fresh)
    deadline=now()+280
    result={'steps':{},'observations':{},'shutdownConfirmed':False,'deleteConfirmed':False,
            'shutdownStateObserved':False,'cleanupAbsenceConfirmed':False,'cleanupConfirmed':False}
    def cmd(step,args,limit):
        timeout=min(limit,deadline-now())
        if timeout<=0:
            result['steps'][step]='deadline';return None
        try:
            proc=run([*SIM,*args],timeout=timeout,check=True,capture_output=True,text=True)
            if proc.returncode!=0: raise subprocess.CalledProcessError(proc.returncode,args)
            result['steps'][step]='ok';return proc.stdout
        except (subprocess.SubprocessError,OSError) as e:
            result['steps'][step]=type(e).__name__;return None
    def list_state(step,limit):
        raw=cmd(step,['list','devices','-j'],limit)
        if raw is None:
            result['observations'][step]='unknown';return False,None
        try:
            state=inventory_state(raw,fresh)
            result['observations'][step]='absent' if state is None else state
            return True,state
        except (ValueError,TypeError,KeyError,AttributeError):
            result['observations'][step]='unknown'
            result['steps'][step]='invalid-inventory';return False,None
    if cmd('shutdown',['shutdown',fresh],60) is not None:
        result['shutdownConfirmed']=True
    elif result['steps'].get('shutdown')=='TimeoutExpired':
        ok,state=list_state('shutdownVerify',40)
        # Absence or unrelated/unknown state alone cannot prove the shutdown.
        if ok and state=='Shutdown':result['shutdownStateObserved']=True
    result['deleteConfirmed']=cmd('delete',['delete',fresh],60) is not None
    ok,state=list_state('cleanupVerify',60)
    result['cleanupAbsenceConfirmed']=ok and state is None
    # One bounded read-only retry for timeout only. Never repeat deletion.
    if not ok and result['steps'].get('cleanupVerify')=='TimeoutExpired':
        ok,state=list_state('cleanupVerifyRetry',60)
        result['cleanupAbsenceConfirmed']=ok and state is None
    result['cleanupConfirmed']=all(result[k] is True for k in ('shutdownConfirmed','deleteConfirmed','cleanupAbsenceConfirmed')) and result['steps'].get('cleanupVerify')=='ok'
    return result
