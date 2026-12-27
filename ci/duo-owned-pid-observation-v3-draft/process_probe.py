"""Bounded exact returned PID OS observations, no foreground inference."""
import errno,math,time,subprocess as sp
from pathlib import Path
HOST='duo-host-process-probe';SECONDS=2;WAIT=10
def need(ok,msg):
 if not ok:raise ValueError(msg)
def num(x):return type(x) in (float,int) and math.isfinite(x) and x>0
def artifact_path(work,old):return old.vpath(work)/HOST
def compile_args(work,old):
 p=old.vpath(work)
 return ['xcrun','--sdk','macosx','clang','-std=c11','-Wall','-Wextra','-Werror','-O2',str(p/'ProcessProbe.c'),'-o',str(p/HOST)]
def helper_metadata(work,old):
 p=artifact_path(work,old);raw=old.safe_read(p,4<<20)
 need(raw[:4]==b'\xcf\xfa\xed\xfe','actual host Mach-O helper')
 return dict(path=str(p),sha256=old.sha(raw),bytes=len(raw))
def validate_artifact(row,work,old):
 import re
 need(type(row) is dict and set(row)=={'path','sha256','bytes'} and row['path']==str(artifact_path(work,old)) and type(row['sha256']) is str and re.fullmatch('[a-f0-9]{64}',row['sha256']) and type(row['bytes']) is int and 0<row['bytes']<=4<<20,'exact helper artifact metadata')
 return row
def new_window():
 m=time.monotonic();return dict(startEpoch=time.time(),startMonotonic=m,deadlineMonotonic=m+WAIT)
def validate_window(w):
 need(type(w) is dict and set(w)=={'startEpoch','startMonotonic','deadlineMonotonic'} and all(num(x) for x in w.values()) and w['deadlineMonotonic']==w['startMonotonic']+WAIT,'original ten second observation window');return w
def budget(phase,w,start):
 validate_window(w);need(num(start) and start>=w['startMonotonic'],'sample within owned launch epoch')
 if phase=='before-marker-wait':return max(0,min(SECONDS,math.floor(w['deadlineMonotonic']-start)))
 need(phase=='after-marker-wait','exact sample phase');return SECONDS
def sample_argv(work,app,pid,old):
 need(type(pid) is int and 0<pid<=2147483647,'exact actual returned positive PID')
 return [str(artifact_path(work,old)),str(pid),str(app/old.NAME)]
def actual_sample(driver,phase,w,work,app,pid,old):
 start=time.monotonic();wall=time.time();limit=budget(phase,w,start)
 row=dict(phase=phase,startMonotonic=start,startEpoch=wall,timeoutSeconds=limit,argv=sample_argv(work,app,pid,old),status='budget-exhausted-no-query' if limit==0 else 'command-error',code=None,stdout='',stderr='')
 if limit:
  try:
   p=driver.m.strict_run(row['argv'],timeout=limit,check=False,capture_output=True,text=True)
   a,b=driver.m.clean.decode(p.stdout),driver.m.clean.decode(p.stderr)
   if max(len(a.encode()),len(b.encode()))>4096:row['status']='invalid-output'
   else:row.update(status='returned',code=p.returncode,stdout=a,stderr=b)
  except sp.TimeoutExpired:row['status']='timeout-owned-child-exited'
  except Exception:pass
 row.update(endMonotonic=time.monotonic(),endEpoch=time.time())
 return row
def validate_sample(row,phase,w,work,app,pid,old):
 need(type(row) is dict and set(row)=={'phase','startMonotonic','startEpoch','timeoutSeconds','argv','status','code','stdout','stderr','endMonotonic','endEpoch'} and row['phase']==phase and all(num(row[k]) for k in ('startMonotonic','startEpoch','endMonotonic','endEpoch')) and row['startMonotonic']<=row['endMonotonic'] and row['startEpoch']<=row['endEpoch'] and w['startEpoch']<=row['startEpoch'],'actual bounded sample clocks')
 need(type(row['timeoutSeconds']) is int and row['timeoutSeconds']==budget(phase,w,row['startMonotonic']) and row['argv']==sample_argv(work,app,pid,old),'exact returned PID/executable/budget query')
 need(row['status'] in ('returned','budget-exhausted-no-query','timeout-owned-child-exited','command-error','invalid-output') and type(row['stdout']) is type(row['stderr']) is str and max(len(row['stdout'].encode()),len(row['stderr'].encode()))<=4096,'bounded actual query')
 if row['status']!='returned':
  need(row['code'] is None and row['stdout']==row['stderr']=='' and (row['timeoutSeconds']==0)==(row['status']=='budget-exhausted-no-query'),'unavailable actual OS proof')
  return dict(status=row['status'])
 need(row['timeoutSeconds']>0 and type(row['code']) is int and -255<=row['code']<=255,'actual query returned status')
 if row['code']!=0:return dict(status='helper-returned-nonzero')
 need(row['stderr']=='','unexpected helper stderr')
 j=old.obj(row['stdout']);need(type(j) is dict and type(j.get('pid')) is int and j['pid']==pid,'exact returned PID sample')
 state=j.get('status')
 if state!='matched':
  need(set(j)=={'pid','status','errno'} and state in ('identity-mismatch-redacted','identity-race-redacted','pid-not-observed','path-unavailable','task-unavailable') and type(j['errno']) is int and 0<=j['errno']<=255,'exact unavailable/mismatch shape, no other paths')
  need((state!='pid-not-observed' or j['errno']==errno.ESRCH) and (state not in ('identity-mismatch-redacted','identity-race-redacted') or j['errno']==0),'exact not-observed/mismatch reason')
  return dict(status=state,errno=j['errno'])
 need(set(j)=={'pid','status','pathBracketMatched','effectiveUIDMatchesHost','startSec','startUsec','bsdStatus','processState','userCPU','systemCPU'} and j['pathBracketMatched'] is True and j['effectiveUIDMatchesHost'] is True and j['processState'] in ('non-zombie','zombie','unknown'),'exact bounded matched process')
 need(all(type(j[k]) is int and 0<=j[k]<1<<64 for k in ('startSec','startUsec','bsdStatus','userCPU','systemCPU')) and j['startSec']>0 and j['startUsec']<1000000 and j['bsdStatus']<1<<32,'exact kernel fields')
 need(j['startSec']+j['startUsec']/1e6<=row['endEpoch']+1,'kernel process start not after sample')
 return j
def marker_window(begin,deadline):
 return dict(beginMonotonic=begin,deadlineMonotonic=deadline,returnedMonotonic=time.monotonic())
def validate_marker_window(w,before,timing):
 need(type(timing) is dict and set(timing)=={'beginMonotonic','deadlineMonotonic','returnedMonotonic'} and all(num(v) for v in timing.values()) and timing['deadlineMonotonic']==w['deadlineMonotonic'] and before['endMonotonic']<=timing['beginMonotonic']<=timing['returnedMonotonic'],'actual unchanged original marker window')
 return dict(originalSeconds=WAIT,availableMarkerWaitSeconds=max(0,w['deadlineMonotonic']-timing['beginMonotonic']),markerReadReturnedWithinOriginalWindow=timing['returnedMonotonic']<=w['deadlineMonotonic'],firstObservationEndedWithinOriginalWindow=before['endMonotonic']<=w['deadlineMonotonic'])
def summarize(before,after,w,timing,work,app,pid,old):
 first=validate_sample(before,'before-marker-wait',w,work,app,pid,old);second=validate_sample(after,'after-marker-wait',w,work,app,pid,old)
 marker=validate_marker_window(w,before,timing);need(after['startMonotonic']>=timing['returnedMonotonic'],'second sample strictly after original marker result')
 a=first.get('status');b=second.get('status');same=None;delta=None;continuity='not-established'
 if a=='matched' and b=='matched':
  same=(first['startSec'],first['startUsec'])==(second['startSec'],second['startUsec'])
  if same:
   need(first['userCPU']<=second['userCPU'] and first['systemCPU']<=second['systemCPU'],'same process CPU counters nondecreasing')
   delta=dict(userCPU=second['userCPU']-first['userCPU'],systemCPU=second['systemCPU']-first['systemCPU']);continuity='same-matched-pid-and-start'
  else:continuity='different-returned-pid-start-time-no-continuity'
 elif a=='matched' and b=='pid-not-observed':continuity='previously-matched-pid-no-longer-observed'
 elif a=='matched' and b in ('identity-mismatch-redacted','identity-race-redacted'):continuity='identity-lost-or-reused-no-continuity'
 return dict(classification='owned-pid-os-observation-only',first=first,second=second,processContinuity=continuity,sameProcessAtBothSamples=same,cpuCounterDelta=delta,positiveMatchedCPUCounterObserved=any(q.get('status')=='matched' and (q['userCPU']>0 or q['systemCPU']>0) for q in (first,second)),matchedNonZombieProcessObserved=any(q.get('status')=='matched' and q['processState']=='non-zombie' for q in (first,second)),markerWindow=marker,swiftMainProofFromPID=False,swiftCallbackProofFromPID=False,foregroundProofFromPID=False,causeOfMissingForegroundMarker='not-established')
