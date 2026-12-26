"""Read-only native A01 per-clip LCD/app/process/append-only geometry observations."""
import hashlib,math,os,re,stat,subprocess as sp,time,uuid
from pathlib import Path
def need(ok,msg):
    if not ok:raise ValueError(msg)
def uid(v):
    need(type(v) is str and re.fullmatch('[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',v),'exact native UUID')
    return str(uuid.UUID(v))
def num(v):
    need(type(v) in (int,float) and math.isfinite(v),'actual native epoch');return float(v)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def regular(path,limit):
    path=Path(path);need(path.resolve(strict=True)==path,'unsafe native observer path')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'unsafe native observation member')
        raw=f.read(limit+1);b=os.fstat(f.fileno())
        need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),'native observation changed during read')
        return raw
def capture(root,phone,clip,phase,signal,orientation):
    root=Path(root);u=uid(phone)
    need(root.is_absolute() and root.resolve(strict=True)==root and root.name=='data' and uid(root.parent.name)==u,'actual native data root')
    t=num(float(regular(signal,64)));a=time.time()
    text,parsed=orientation.native_map(phone)
    data=Path(sp.check_output(['xcrun','simctl','get_app_container',phone,'com.jin.duoreader','data'],text=True,timeout=8).strip())
    need(data.is_absolute() and data.resolve(strict=True)==data and data.is_dir() and data.parent==root/'Containers/Data/Application','exact native application container')
    tmp=data/'tmp';need(tmp.is_dir() and tmp.resolve(strict=True)==tmp,'actual native temporary directory')
    raw=regular(tmp/'a01-geometry.jsonl',64<<10)
    proc=sp.check_output(['/bin/ps','-ww','-axo','pid=,comm='],text=True,timeout=5)
    pids=sorted(int(p) for p,path in re.findall(r'(?m)^\s*(\d+)[ \t]+([^\n]+)$',proc) if path.startswith(str(root)+'/') and path.endswith('/DuoReader.app/DuoReader'))
    need(len(pids)==1 and raw.endswith(b'\n'),'one actual app process and complete passive log')
    return dict(clip=clip,phase=phase,udid=u,containerUUID=uid(data.name),pid=pids[0],signalEpoch=t,readStart=a,readEnd=time.time(),mapping=text,display=parsed[0],label=parsed[1],pixels=list(parsed[2]),bytes=len(raw),sha256=sha(raw)),raw,data
def verify(rows,raw,phone,display,label,clips,orientation):
    need(type(rows) is list and len(rows)==2*len(clips) and type(raw) is bytes and 0<len(raw)<=64<<10 and raw.endswith(b'\n'),'exact per-clip geometry observation inventory')
    expected=[(clip,phase) for clip in clips for phase in ('start','end')]
    previous=0
    for row,(clip,phase) in zip(rows,expected):
        need(type(row) is dict and set(row)=={'clip','phase','udid','containerUUID','pid','signalEpoch','readStart','readEnd','mapping','display','label','pixels','bytes','sha256'},'actual observation schema')
        need(row['clip']==clip and row['phase']==phase and row['udid']==uid(phone) and row['containerUUID']==uid(row['containerUUID']),'actual observation identity')
        t,a,b=map(num,(row['signalEpoch'],row['readStart'],row['readEnd']));need(t<=a<=b<=t+25,'bounded actual observation interval')
        need(type(row['bytes']) is int and previous<=row['bytes']<=len(raw) and row['bytes']>0,'append-only geometry byte count')
        prefix=raw[:row['bytes']];need(prefix.endswith(b'\n') and row['sha256']==sha(prefix),'actual passive prefix hash')
        previous=row['bytes']
        screen,name,pixels=orientation.mapping(row['mapping'])
        need(row['display']==screen==display and row['label']==name==label and type(row['pixels']) is list and all(type(v) is int for v in row['pixels']) and row['pixels']==list(pixels),'actual same native LCD mapping')
        need(type(row['pid']) is int and row['pid']>0,'actual process')
    need(previous==len(raw) and len({r['containerUUID'] for r in rows})==1 and len({r['pid'] for r in rows})==1,'exact final log/same app process/container')
    need(all(a['readEnd']<b['signalEpoch'] for a,b in zip(rows,rows[1:])),'actual observation chronology')
    for a,b in zip(rows[::2],rows[1::2]):
        need(a['pixels']==b['pixels'],'native LCD mapping changed during a clip')
    return dict(containerUUID=rows[0]['containerUUID'],pid=rows[0]['pid'],geometrySHA256=sha(raw),sameLCD=True,appendOnlyObserved=True)
