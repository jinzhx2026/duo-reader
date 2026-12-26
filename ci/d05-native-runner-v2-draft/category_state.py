"""Read-only native synthetic D05 state snapshots; no app/storage mutation."""
import base64,hashlib,json,math,os,re,stat,subprocess as sp,time,uuid
from pathlib import Path
STATES=('initial','cancelled','saved','final')
TITLE='D05ABCDEFGHIJKLMNOPQRSTU'
WORDS=['orbit','draft']
TWIN_NAMES=('星港深空观测与航行档案甲','星港深空观测与航行档案乙')
SOURCE='样本\n仅供楼层定位'.encode()
DEFAULTS=[
 ('literature','文学',['文学','小说','散文','诗词','桃花源','陋室','岳陽樓','登鹳雀楼','静夜思','novel','fiction','poetry']),
 ('geography','地理',['河流','地理','地貌','geography']),
 ('astronomy','天文',['星系','星空','天文','astronomy']),
 ('maps','地图',['地图','航海图','测绘','cartography']),
 ('history','历史',['历史','史记','朝代','传记','history','biography']),
 ('science','自然科学',['科学','生物','物理','science']),
 ('tech','技术',['编程','程序设计','算法','计算机','pro git','programming','javascript','python']),
 ('inbox','待整理',[])]
def need(ok,msg):
    if not ok:raise ValueError(msg)
def uid(s):
    need(type(s) is str and re.fullmatch('[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',s),'invalid native UUID')
    return str(uuid.UUID(s))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(pairs):
    result={}
    for k,v in pairs:need(k not in result,'duplicate state JSON key');result[k]=v
    return result
def parse(b):return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite state JSON')))
def num(v):need(type(v) in (int,float) and math.isfinite(v),'invalid state timestamp');return float(v)
def sha(b):return hashlib.sha256(b).hexdigest()
def regular(path,maxbytes):
    path=Path(path);need(path.resolve(strict=True)==path,'unsafe synthetic state path')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=maxbytes,'unsafe synthetic state member')
        raw=f.read(maxbytes+1);b=os.fstat(f.fileno())
        need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),'synthetic state changed during read')
        return raw
def encode(raw):return {'data':base64.b64encode(raw).decode('ascii'),'sha256':sha(raw)}
def decode(obj,maxbytes):
    need(type(obj) is dict and set(obj)=={'data','sha256'} and type(obj['data']) is str and len(obj['data'])<=4*((maxbytes+2)//3),'state encoding schema')
    raw=base64.b64decode(obj['data'],validate=True)
    need(0<len(raw)<=maxbytes and encode(raw)==obj,'state bytes or SHA mismatch')
    return raw
def group(id,name,words):return dict(id=id,name=name,words=words)
def expected_groups():return [group('orbit-d05',TWIN_NAMES[0],[]),group('orbit-d14',TWIN_NAMES[1],[])]+[group(*v) for v in DEFAULTS]
def volume(i):
    return dict(id=f'{i:064x}',title='Orbit'+str(i),author='目录测试',file=f'sample{i}.txt',hints=SOURCE.decode(),group=('orbit-d05','orbit-d14')[i-1],manual=True)
def verify_snapshot(row,stage,phone):
    need(type(row) is dict and set(row)=={'stage','udid','containerUUID','fixtureUUID','signalEpoch','readStart','readEnd','manifest','sources'},'snapshot schema')
    need(row['stage']==stage and uid(row['udid'])==uid(phone) and row['udid']==uid(phone),'snapshot device or stage')
    for n in ('containerUUID','fixtureUUID'):need(row[n]==uid(row[n]),'noncanonical sandbox identity')
    t,a,b=map(num,(row['signalEpoch'],row['readStart'],row['readEnd']))
    need(t<=a<=b<=t+30,'state observation outside bounded signal wait')
    sources=row['sources'];need(type(sources) is dict and set(sources)=={'sample1.txt','sample2.txt'},'exact synthetic sources')
    for v in sources.values():need(decode(v,1024)==SOURCE,'synthetic book original changed')
    raw=decode(row['manifest'],16384);m=parse(raw)
    need(type(m) is dict and set(m) in ({'groups','volumes','automatic'},{'groups','volumes','automatic','removed'}) and m['automatic'] is True and m.get('removed') in (None,[]),'exact synthetic catalog schema')
    books=m['volumes'];need(type(books) is list and len(books)==2,'exact two catalog rows')
    for i,b in enumerate(books,1):
        need(type(b) is dict and set(b) in (set(volume(i)),set(volume(i))|{'source'}) and b.get('source') is None and canon({k:b[k] for k in volume(i)})==canon(volume(i)),'original book identity/assignment changed')
    groups=m['groups'];wanted=expected_groups();new=None
    need(type(groups) is list,'actual groups list')
    if stage in ('saved','final'):
        need(len(groups)==len(wanted)+1 and type(groups[0]) is dict and set(groups[0])=={'id','name','words'},'exact one new group')
        new=groups[0]['id'];need(uid(new) not in (uid(row['containerUUID']),uid(row['fixtureUUID'])) and canon(groups[0])==canon(group(new,TITLE,WORDS)),'new exact named group/keywords')
        groups=groups[1:]
    need(canon(groups)==canon(wanted),'original classifications/order changed')
    return raw,new
def verify(rows,phone,new_id=None):
    need(type(rows) is list and len(rows)==4,'four actual state snapshots required')
    outputs=[verify_snapshot(row,stage,phone) for row,stage in zip(rows,STATES)]
    need(len({(r['containerUUID'],r['fixtureUUID']) for r in rows})==1,'synthetic state root changed')
    need(all(a['readEnd']<b['signalEpoch'] for a,b in zip(rows,rows[1:])),'state checkpoint chronology')
    need(outputs[0][0]==outputs[1][0] and outputs[2][0]==outputs[3][0],'cancel altered actual persisted manifest bytes')
    need(outputs[0][0]!=outputs[2][0] and outputs[2][1]==outputs[3][1],'missing stable explicit create')
    if new_id is not None:need(uid(outputs[2][1])==uid(new_id),'actual visible UUID and persisted group differ')
    return dict(groupUUID=uid(outputs[2][1]),initialSHA256=sha(outputs[0][0]),savedSHA256=sha(outputs[2][0]),cancelByteIdentical=True,originalBooksUnchanged=True)
def capture(device_root,phone,stage,signal):
    # Root is the actual simctl device inventory's canonical dataPath.
    u=uid(phone);device_root=Path(device_root)
    need(device_root.is_absolute() and device_root.resolve(strict=True)==device_root and device_root.name=='data' and uid(device_root.parent.name)==u,'exact native device data root')
    signal=Path(signal);need(signal.resolve(strict=True)==signal,'unsafe signal')
    t=num(float(regular(signal,64)));a=time.time()
    path=Path(sp.check_output(['xcrun','simctl','get_app_container',phone,'com.jin.duoreader','data'],text=True,timeout=8).strip())
    need(path.is_absolute() and path.resolve(strict=True)==path and path.is_dir() and path.parent==device_root/'Containers/Data/Application','exact fresh app container')
    container=uid(path.name);tmp=path/'tmp';need(tmp.is_dir() and tmp.resolve(strict=True)==tmp,'exact fixture parent')
    candidates=list(tmp.glob('FiveRacks-*'))
    need(len(candidates)==1 and candidates[0].is_dir() and candidates[0].resolve(strict=True)==candidates[0],'one actual disposable twin fixture')
    folder=candidates[0];fid=uid(folder.name.removeprefix('FiveRacks-'))
    raw=regular(folder/'index.json',16384)
    sources={n:encode(regular(folder/n,1024)) for n in ('sample1.txt','sample2.txt')}
    need(regular(folder/'index.json',16384)==raw,'manifest changed across state read')
    row=dict(stage=stage,udid=u,containerUUID=container,fixtureUUID=fid,signalEpoch=t,readStart=a,readEnd=time.time(),manifest=encode(raw),sources=sources)
    verify_snapshot(row,stage,phone);return row
