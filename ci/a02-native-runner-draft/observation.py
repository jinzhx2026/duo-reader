"""Exact read-only A02 passive log path observation on a fresh native device."""
import hashlib,math,os,re,stat,subprocess as sp,time,uuid
from pathlib import Path
STAGES=('initial','first','warm','stopped','cold')
LIMIT=64<<10
def need(ok,msg):
    if not ok:raise ValueError(msg)
def uid(s):
    need(type(s) is str and re.fullmatch('[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',s),'actual native UUID')
    return str(uuid.UUID(s))
def num(v):
    need(type(v) in (int,float) and math.isfinite(v),'invalid observation time')
    return float(v)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def regular(path,limit):
    path=Path(path);need(path.resolve(strict=True)==path,'unsafe native observer path')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'unsafe native observation member')
        raw=f.read(limit+1);b=os.fstat(f.fileno())
        need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),'native observation changed during read')
        return raw
def absent(path):
    try:path.lstat()
    except FileNotFoundError:return True
    return False
def check_row(row,stage,phone,raw):
    need(type(row) is dict and set(row)=={'stage','udid','containerUUID','signalEpoch','readStart','readEnd','present','bytes','sha256','pids'},'native observation schema')
    need(row['stage']==stage and row['udid']==uid(phone) and row['containerUUID']==uid(row['containerUUID']),'native device/container observation identity')
    t,a,b=map(num,(row['signalEpoch'],row['readStart'],row['readEnd']))
    need(t<=a<=b<=t+30,'native observation outside bounded signal interval')
    need(type(row['present']) is bool and type(row['bytes']) is int,'actual identity types')
    need(type(row['pids']) is list and all(type(p) is int and p>0 for p in row['pids']) and len(row['pids'])==(0 if stage=='stopped' else 1),'exact host process identity')
    if stage=='initial':
        need(raw is None and row['present'] is False and row['bytes']==0 and row['sha256'] is None,'fresh passive log was not absent')
    else:
        need(type(raw) is bytes and 0<len(raw)<=LIMIT and raw.endswith(b'\n') and row['present'] is True and row['bytes']==len(raw) and row['sha256']==sha(raw),'actual passive log bytes/hash/prefix evidence')
def capture(device_root,phone,stage,signal):
    # Data root comes exclusively from exact booted native simctl inventory.
    device_root=Path(device_root);u=uid(phone)
    need(stage in STAGES and device_root.is_absolute() and device_root.resolve(strict=True)==device_root and device_root.name=='data' and uid(device_root.parent.name)==u,'exact native data root')
    signal=Path(signal);t=num(float(regular(signal,64)));a=time.time()
    data=Path(sp.check_output(['xcrun','simctl','get_app_container',phone,'com.jin.duoreader','data'],text=True,timeout=8).strip())
    need(data.is_absolute() and data.resolve(strict=True)==data and data.is_dir() and data.parent==device_root/'Containers/Data/Application','exact fresh application container')
    cid=uid(data.name);tmp=data/'tmp'
    need(tmp.is_dir() and tmp.resolve(strict=True)==tmp,'exact app temporary directory')
    source=tmp/'a02-first-hint.jsonl';raw=None
    if stage=='initial':need(absent(source),'stale native passive log before initial action')
    else:raw=regular(source,LIMIT)
    # Read the host process inventory independently of app telemetry.
    proc=sp.check_output(['/bin/ps','-ww','-axo','pid=,comm='],text=True,timeout=5)
    pids=sorted(int(p) for p,path in re.findall(r'(?m)^\s*(\d+)[ \t]+([^\n]+)$',proc) if path.startswith(str(device_root)+'/') and path.endswith('/DuoReader.app/DuoReader'))
    row=dict(pids=pids,stage=stage,udid=u,containerUUID=cid,signalEpoch=t,readStart=a,readEnd=time.time(),present=raw is not None,bytes=len(raw) if raw else 0,sha256=sha(raw) if raw else None)
    check_row(row,stage,phone,raw);return row,raw
def verify(rows,phone,first,warm,stopped,cold):
    need(type(rows) is list and len(rows)==5,'exact five passive and external process observations')
    for row,stage,raw in zip(rows,STAGES,(None,first,warm,stopped,cold)):check_row(row,stage,phone,raw)
    need(len({r['containerUUID'] for r in rows})==1,'native app container changed')
    need(all(a['readEnd']<b['signalEpoch'] for a,b in zip(rows,rows[1:])),'native observation chronology')
    need(len(cold)>len(stopped)>=len(warm)>len(first) and warm.startswith(first) and stopped.startswith(warm) and cold.startswith(stopped),'native session prefix replaced or truncated')
    need(rows[0]['pids']==rows[1]['pids']==rows[2]['pids'] and rows[4]['pids']!=rows[0]['pids'],'host first/warm process changed or cold reused')
    return dict(initialAbsent=True,firstSHA256=sha(first),warmSHA256=sha(warm),stoppedSHA256=sha(stopped),coldSHA256=sha(cold),sameContainer=True,appendOnlyObserved=True,hostPIDs=[r['pids'] for r in rows])
