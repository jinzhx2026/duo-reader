"""Dormant exact-UUID cleanup adapter. No automatic integration or activation."""
import json, math, os, re, selectors, subprocess, time, uuid

RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
SIM=['xcrun','simctl']
OUTPUT_LIMIT=1<<20
STATES=('Shutdown','Booted','Booting','Shutting Down','Creating','Deleting')

class OutputLimit(RuntimeError):pass

def bounded_run(args,*,timeout,check,capture_output,text):
    # No unbounded capture, no raw diagnostics output, and each pipe independently capped.
    end=time.monotonic()+timeout
    proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    try:
        outputs={proc.stdout.fileno():bytearray(),proc.stderr.fileno():bytearray()}
        with selectors.DefaultSelector() as sel:
            for fd in outputs:sel.register(fd,selectors.EVENT_READ)
            while sel.get_map():
                left=end-time.monotonic()
                if left<=0:raise subprocess.TimeoutExpired(args,timeout)
                for key,_ in sel.select(left):
                    chunk=os.read(key.fd,min(65536,OUTPUT_LIMIT+1-len(outputs[key.fd])))
                    if not chunk:sel.unregister(key.fd);continue
                    outputs[key.fd].extend(chunk)
                    if len(outputs[key.fd])>OUTPUT_LIMIT:raise OutputLimit('bounded stream exceeded')
        left=end-time.monotonic()
        if left<=0:raise subprocess.TimeoutExpired(args,timeout)
        rc=proc.wait(timeout=left)
        if check and rc:raise subprocess.CalledProcessError(rc,args)
        return subprocess.CompletedProcess(args,rc,bytes(outputs[proc.stdout.fileno()]),bytes(outputs[proc.stderr.fileno()]))
    finally:
        if proc.poll() is None:
            try:proc.kill() # only owned command, no shared CoreSimulator service
            except ProcessLookupError:pass
            try:proc.wait(timeout=2)
            except subprocess.TimeoutExpired:pass
        proc.stdout.close();proc.stderr.close()

def decode(value):
    if isinstance(value,str):value=value.encode('utf-8','strict')
    if not isinstance(value,bytes) or len(value)>OUTPUT_LIMIT:raise OutputLimit('bounded stream exceeded')
    return value.decode('utf-8','strict')

def reject_constant(value):raise ValueError('nonfinite JSON')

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
    inv=json.loads(decode(raw), object_pairs_hook=pairs,parse_constant=reject_constant)
    devs=inv['devices']
    if not isinstance(devs,dict) or RUNTIME not in devs:
        raise ValueError('expected runtime missing')
    seen=set(); found=None
    for runtime,rows in devs.items():
        if not isinstance(runtime,str) or not isinstance(rows,list): raise ValueError('inventory shape')
        for row in rows:
            if not isinstance(row,dict) or row.get('state') not in STATES:raise ValueError('invalid inventory state')
            uid=identity(row['udid'])
            if uid in seen: raise ValueError('duplicate UUID')
            seen.add(uid)
            if uid==target:
                if runtime!=RUNTIME: raise ValueError('fresh UUID in unexpected runtime')
                state=row['state']
                found=state
    return found

def cleanup(fresh, run=bounded_run, now=time.monotonic):
    """Caller must bind fresh to this run's actual successful create, never an input UUID.

    A bounded shutdown timeout may be followed by a distinct positive
    exact-device Shutdown observation before deletion, recorded separately. All
    initial command/verification failures remain strict failure, even if later
    absence is confirmed. Final complete inventory absence independently required.
    Always attempt the exact UUID deletion even when shutdown verification fails.
    """
    identity(fresh)
    start=now()
    if not math.isfinite(start):raise ValueError('bad clock')
    deadline=start+280
    last=start
    clock_ok=True
    result={'steps':{},'observations':{},'shutdownConfirmed':False,'deleteConfirmed':False,
            'shutdownStateObserved':False,'cleanupAbsenceConfirmed':False,'cleanupConfirmed':False}
    def sample():
        nonlocal last,clock_ok
        t=now()
        if not math.isfinite(t) or t<last:
            clock_ok=False;return None
        last=t;return t
    def cmd(step,args,limit):
        before=sample()
        if before is None or not clock_ok:
            result['steps'][step]='invalid-clock';return None
        timeout=min(limit,deadline-before)
        if timeout<=0:
            result['steps'][step]='deadline';return None
        try:
            proc=run([*SIM,*args],timeout=timeout,check=True,capture_output=True,text=True)
            if proc.returncode!=0: raise subprocess.CalledProcessError(proc.returncode,args)
            out=decode(proc.stdout);decode(proc.stderr)
            after=sample()
            if after is None or not clock_ok:
                result['steps'][step]='invalid-clock';return None
            if after>deadline or after-before>timeout:
                result['steps'][step]='late';return None
            result['steps'][step]='ok';return out
        except (subprocess.SubprocessError,OSError,UnicodeError,OutputLimit) as e:
            after=sample()
            result['steps'][step]=type(e).__name__
            if after is None or not clock_ok:result['steps'][step]='invalid-clock'
            elif after>deadline:result['steps'][step]='late'
            return None
    def list_state(step,limit):
        raw=cmd(step,['list','devices','-j'],limit)
        if raw is None:
            result['observations'][step]='unknown';return False,None
        try:
            state=inventory_state(raw,fresh)
            after=sample()
            if after is None or not clock_ok or after>deadline:
                result['steps'][step]='invalid-clock' if after is None or not clock_ok else 'late-validation'
                result['observations'][step]='unknown'
                return False,None
            result['observations'][step]='absent' if state is None else state
            return True,state
        except (ValueError,TypeError,KeyError,AttributeError,OutputLimit):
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
    final=sample()
    complete=final is not None and clock_ok and final<=deadline
    if not complete:
        result['steps']['finalCutoff']='invalid-clock' if final is None or not clock_ok else 'late'
        # An earlier verified observation remains a neutral time-bounded fact,
        # not permission to claim strict success after the global cutoff.
    result['cleanupConfirmed']=complete and all(result[k] is True for k in ('shutdownConfirmed','deleteConfirmed','cleanupAbsenceConfirmed')) and result['steps'].get('cleanupVerify')=='ok'
    return result
