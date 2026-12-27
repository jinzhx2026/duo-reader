"""Passive app lifecycle journal, no active readiness inference."""
import base64,json,math,os,plistlib,re,time
from pathlib import Path
PHASES=('did-finish-enter','arguments-observed','did-finish-return','active-enter','active-guard-passed','marker-write-return')
BUNDLE='com.jin.duobootcapabilityprobe'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def num(x):return type(x) in (float,int) and math.isfinite(x) and x>0
def rec(path,old):
 if not os.path.lexists(path):return dict(status='absent',raw=None)
 try:return dict(status='observed',raw=old.blob(old.safe_read(path,4096)))
 except Exception:return dict(status='invalid',raw=None)
def snapshot(data,phase,old):
 a=time.time();m=time.monotonic()
 rows={n:rec(data/'Library/Caches'/('duo-stage-'+n+'.json'),old) for n in PHASES}
 return dict(phase=phase,container=str(data),captureStartEpoch=a,captureEndEpoch=time.time(),captureStartMonotonic=m,captureEndMonotonic=time.monotonic(),files=rows)
def unpack(row,data,phase,old):
 need(type(row) is dict and set(row)=={'phase','container','captureStartEpoch','captureEndEpoch','captureStartMonotonic','captureEndMonotonic','files'} and row['phase']==phase and row['container']==str(data),'exact passive stage capture route')
 need(all(num(row[k]) for k in ('captureStartEpoch','captureEndEpoch','captureStartMonotonic','captureEndMonotonic')) and row['captureStartEpoch']<=row['captureEndEpoch'] and row['captureStartMonotonic']<=row['captureEndMonotonic'],'actual capture interval')
 files=row['files'];need(type(files) is dict and set(files)==set(PHASES),'exact fixed stage inventory')
 out={}
 for phase,r in files.items():
  need(type(r) is dict and set(r)=={'status','raw'} and r['status'] in ('absent','invalid','observed'),'exact passive file outcome')
  if r['status']=='observed':out[phase]=old.obj(old.unblob(r['raw'],4096))
  else:need(r['raw'] is None,'unavailable stage raw');out[phase]=None
 return out
def parse_snapshot(before,after,data,uid,pid,old):
 b=unpack(before,data,'before-launch',old);a=unpack(after,data,'after-original-marker-wait',old)
 need(all(r['status']=='absent' for r in before['files'].values()) and all(x is None for x in b.values()),'fresh stage absence before launch')
 need(before['captureEndEpoch']<=after['captureStartEpoch'] and before['captureEndMonotonic']<=after['captureStartMonotonic'],'ordered actual snapshots')
 result={};last=None;args=None
 for phase in PHASES:
  row=a[phase]
  if row is None:continue
  need(type(row) is dict and set(row)=={'version','phase','pid','bundle','epoch','uptime','fields'} and row['version']=='DUO-BOOT-STAGES-1' and row['phase']==phase and type(row['pid']) is int and row['pid']==pid and row['bundle']==BUNDLE and num(row['epoch']) and num(row['uptime']),'actual diagnostic stage identity')
  # Stage writes can fail and active callback may occur repeatedly. Missing
  # predecessors or a later first observed callback are not proof of cause.
  if last is not None:need(row['uptime']>=last,'ordered app monotonic stage clocks')
  last=row['uptime'];f=row['fields'];need(type(f) is dict,'actual stage fields')
  if phase=='arguments-observed':
   need(set(f)=={'argCount','flagCount','flagIndex','trailingCount','shapedCandidate','acceptedNonce'} and type(f['argCount']) is int and 1<=f['argCount']<=4096 and type(f['flagCount']) is int and 0<=f['flagCount']<=f['argCount'],'bounded argv metadata')
   i=f['flagIndex'];t=f['trailingCount'];candidate=f['shapedCandidate'];accepted=f['acceptedNonce']
   if f['flagCount']!=1:need(i is None and t is None and candidate is None and accepted is None,'parser flag multiplicity')
   else:
    need(type(i) is int and 0<=i<f['argCount'],'exact flag index')
    if i+1>=f['argCount']:need(t is None and candidate is None and accepted is None,'missing next argv')
    else:
     need(type(t) is int and t==f['argCount']-i-2 and t>=0,'exact trailing count')
     need(candidate is None or type(candidate) is str and re.fullmatch('[0-9a-f]{32}',candidate),'only shaped candidate')
     need(accepted==(candidate if t==0 else None),'original unchanged parser rule')
   args=dict(argCount=f['argCount'],flagCount=f['flagCount'],trailingCount=t,candidateMatchesOwnedNonce=candidate==old.nonce(uid) if candidate is not None else None,parserAcceptedOwnedNonce=accepted==old.nonce(uid) if accepted is not None else False)
   result[phase]=args
  elif phase=='active-enter':
   need(set(f)=={'state','noncePresent','bundleMatches'} and f['state'] in ('active','inactive','background','unknown') and type(f['noncePresent']) is type(f['bundleMatches']) is bool,'actual first active callback fields')
   if args is not None:need(f['noncePresent'] is (a['arguments-observed']['fields']['acceptedNonce'] is not None),'same unchanged parser state')
   result[phase]=dict(f)
  elif phase=='marker-write-return':
   need(set(f)=={'result'} and f['result'] in ('succeeded','failed'),'actual marker write outcome')
   result[phase]=dict(f)
  else:need(f=={},'exact empty stage fields');result[phase]={}
 # Do not infer foreground success from active/guard/write records; these
 # may be captured after original wait. No host/app clock affinity assumed.
 return dict(classification='passive-app-stages-observed-diagnostic-only',observedPhases=list(result),stageFields=result,missingOrInvalid={k:r['status'] for k,r in after['files'].items() if r['status']!='observed'},causeOfMissingForegroundMarker='not-established',markerAvailabilityAtOriginalWaitEnd='not-inferred-from-stage-files')
def config(path,old):
 try:
  raw=old.safe_read(path,64<<10);return dict(status='observed',raw=base64.b64encode(raw).decode(),bytes=len(raw),sha256=old.sha(raw))
 except Exception:return dict(status='invalid',raw=None,bytes=None,sha256=None)
def config_review(row,installed,old):
 need(type(row) is dict and set(row)=={'status','raw','bytes','sha256'},'exact installed lifecycle config observation')
 if row['status']!='observed':
  need(row==dict(status='invalid',raw=None,bytes=None,sha256=None),'exact unavailable lifecycle config');return dict(status='unavailable',sceneManifestPresent=None)
 need(type(row['raw']) is str and type(row['bytes']) is int and 0<row['bytes']<=64<<10 and len(row['raw'])<=90000,'bounded installed plist bytes')
 raw=base64.b64decode(row['raw'],validate=True);need(base64.b64encode(raw).decode()==row['raw'] and len(raw)==row['bytes'] and old.sha(raw)==row['sha256']==installed['infoSHA256'],'actual exact installed plist hash')
 value=plistlib.loads(raw);need(type(value) is dict and value.get('CFBundleIdentifier')==BUNDLE and value.get('CFBundleExecutable')==old.NAME,'actual lifecycle config identity')
 present='UIApplicationSceneManifest' in value
 return dict(status='observed',sceneManifestPresent=present,sceneManifestIsDictionary=isinstance(value.get('UIApplicationSceneManifest'),dict) if present else None)
