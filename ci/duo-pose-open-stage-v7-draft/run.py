"""Exact V6 + opened pre-marker stage-only instrumentation. No new native action."""
import argparse,hashlib,itertools,json,math,os,re,stat,subprocess as sp,time,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD='ci/duo-pose-query-window-v6-draft/run.py';OLD_SHA='215106d4476a08e9fd0cd62fe360b69ddd64bb37bf1dc7ba5566169dc442980e'
V6_SHA='f2fb5461a243910a37efa41b73139b9fc15df30116fd2bcf0e7fc285101020d6'
FREEZE='93f6b67d9a9ee9bfeea0448705e29f5cc62c6638';TREE='b78802e9d6a3792751d0732aeaa7aa5832ab04bb'
ACT='25ec8d5717f8573acca4791c749522868e675c84';ACT_TREE='cf4fa68caf81965606e60bc4613da1ed24ac643d'
OLD_KIND='duo-native-pose-mapping-query-window-v6';KIND='duo-native-pose-mapping-open-stage-v7'
OLD_FIX='24ecea098ce93e88b1f6470f7e531e941fa169cdf35f9f6bdf087c5ff603bad2';FIX='16ca97cc44a417c42a470aad8fcbc00bab26d1a6a98526b46e8e5ebbe5f33bee'
LIMIT=2048;MAX_RAW=1024;GLOBAL=300
STAGE=re.compile(r'opened-stage-(\d{4})\.json')
SESSION=re.compile(r'duo-pose-[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}')
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,path,h):
 p=repo/path;b=p.read_bytes();need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(b)==h and b==git(repo,'show',ref+':'+path),'exact frozen source '+path);return b
def module(raw,path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def once(t,a,b):
 need(t.count(a)==1,'exact V6 transform anchor');return t.replace(a,b,1)
def pairs(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate stage JSON key');d[k]=v
 return d
def parse(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def finite(*values):return all(type(n) in (int,float) and math.isfinite(n) for n in values)
def raw_member(directory,path,limit):
 need(path.parent==directory and directory.resolve(strict=True)==directory and not path.is_symlink(),'unsafe stage path')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'bounded regular stage file');raw=f.read(limit+1);b=os.fstat(f.fileno())
 c=path.lstat();need(len(raw)==a.st_size==b.st_size and (a.st_ino,a.st_dev,a.st_mtime_ns,a.st_ctime_ns)==(b.st_ino,b.st_dev,b.st_mtime_ns,b.st_ctime_ns)==(c.st_ino,c.st_dev,c.st_mtime_ns,c.st_ctime_ns),'stage changed during capture')
 return dict(name=path.name,raw=raw.decode('utf8','strict'),sha256=sha(raw))
def collect_opened(directory,test,since,last,deadline,wait_wall,wait_mono,exc):
 """Capture only same observed test session; never query simulator or write a marker."""
 end_wall=time.time();end_mono=time.monotonic();status=test.poll();poll_epoch=time.time()
 row=dict(version='DUO-OPEN-STAGES-1',phase='opened',session=directory.name,testSince=since,closedEndEpoch=last,waitStartEpoch=wait_wall,waitEndEpoch=end_wall,captureEndEpoch=end_wall,elapsedBeforeWait=wait_mono-(deadline-GLOBAL),elapsedAtWaitEnd=end_mono-(deadline-GLOBAL),globalLimit=GLOBAL,waitError=type(exc).__name__,processExit=status,processPollEpoch=poll_epoch,markers=[],startMarker=None,captureError=None)
 try:
  need(directory.is_absolute() and directory.resolve(strict=True)==directory and directory.is_dir() and SESSION.fullmatch(directory.name),'exact actual stage session')
  # Enumerate only the new named journal. A concurrent next atomic file can
  # appear after this snapshot; absence from this prefix is not causal proof.
  found=[]
  with os.scandir(directory) as entries:
   for index,x in enumerate(entries):
    need(index<LIMIT+16,'bounded stage session inventory')
    if x.name.startswith('opened-stage-'):
     need(STAGE.fullmatch(x.name) and len(found)<LIMIT,'bounded exact stage names');found.append(Path(x.path))
  found.sort(key=lambda p:p.name)
  need(all(p.name==f'opened-stage-{i:04d}.json' for i,p in enumerate(found)),'exact contiguous stage prefix')
  row['markers']=[raw_member(directory,p,MAX_RAW) for p in found]
  marker=directory/'opened.start.json'
  if os.path.lexists(marker):row['startMarker']=raw_member(directory,marker,8192)
 except (OSError,ValueError,RuntimeError):
  row.update(markers=[],startMarker=None,captureError='invalid-stage-files')
 row['captureEndEpoch']=time.time();return row
def unpack(member,name,limit):
 need(type(member) is dict and set(member)=={'name','raw','sha256'} and member['name']==name and type(member['raw']) is str,'exact actual raw stage member')
 raw=member['raw'].encode('utf8');need(0<len(raw)<=limit and sha(raw)==member['sha256'],'raw stage member digest/cap');return parse(raw)
def verify_observation(o,previous):
 """Pure strict replay; classify only the last observed stage, never a root cause."""
 fields={'version','phase','session','testSince','closedEndEpoch','waitStartEpoch','waitEndEpoch','captureEndEpoch','elapsedBeforeWait','elapsedAtWaitEnd','globalLimit','waitError','processExit','processPollEpoch','markers','startMarker','captureError'}
 need(type(o) is dict and set(o)==fields and (o['version'],o['phase'],o['globalLimit'])==('DUO-OPEN-STAGES-1','opened',GLOBAL) and type(o['session']) is str and SESSION.fullmatch(o['session']),'exact opened observation envelope')
 need(type(previous) is dict and previous.get('phase')=='closed-before' and len(previous.get('end',{}).get('post',[]))==2,'actual first closed pose must precede observation')
 last=previous['end']['post'][-1]['epoch'];ts=[o[k] for k in ('testSince','closedEndEpoch','waitStartEpoch','waitEndEpoch','captureEndEpoch','elapsedBeforeWait','elapsedAtWaitEnd')]
 need(finite(last,*ts) and last==o['closedEndEpoch'] and ts[0]<=last<=ts[2]<=ts[3]<=ts[4] and 0<=ts[5]<=ts[6] and finite(o['processPollEpoch']) and ts[3]<=o['processPollEpoch']<=ts[4],'actual closed/wait/capture chronology')
 need(type(o['waitError']) is str and re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,63}',o['waitError']) and (o['processExit'] is None or type(o['processExit']) is int),'actual failed wait outcome')
 if o['waitError']=='TimeoutError':need(o['elapsedAtWaitEnd']>=GLOBAL,'global marker timeout before original deadline')
 members=o['markers'];need(type(members) is list and len(members)<=LIMIT,'bounded raw stage journal')
 if o['captureError'] is not None:
  need(o['captureError']=='invalid-stage-files' and members==[] and o['startMarker'] is None,'contradictory failed capture')
  return dict(lastObservedStage=None,lastObservedByWaitEnd=None,completedSamples=0,acceptedSamples=0,startMarkerObserved=False,captureError=o['captureError'],cause='not-established')
 fixed=('phase-enter','from-call','from-return','set-call','set-return','verify-call','verify-return','stable-enter')
 expected=fixed[0];i0=0;attempt=0;count=0;accepted=0;streak=0;prior_t=last;prior_u=-1;last_name=None;frame=None;angle=None;state_time=None;stable_rows=[];stable_start=None;stable_limit=None;last_by_wait=None
 for i,member in enumerate(members):
  s=unpack(member,f'opened-stage-{i:04d}.json',MAX_RAW)
  need(type(s) is dict and set(s)=={'seq','stage','epoch','uptime','attempt','details'} and type(s['seq']) is int and s['seq']==i and type(s['attempt']) is int and s['attempt']>=0 and type(s['details']) is dict,'exact stage schema')
  name=s['stage'];d=s['details'];t=s['epoch'];u=s['uptime']
  need(type(name) is str and name in ({expected} if isinstance(expected,str) else expected) and finite(t,u) and prior_t<=t<=o['captureEndEpoch'] and 0<=u and prior_u<=u,'ordered actual stage prefix')
  prior_t=t;prior_u=u;last_name=name
  if t<=o['waitEndEpoch']:last_by_wait=name
  sample=name.startswith('sample-')
  if name=='sample-frame-call':attempt+=1
  need(s['attempt']==(attempt if sample else 0),'exact actual sample attempt sequence')
  def number(k):return k in d and (d[k] is None or finite(d[k]))
  if name in ('from-return','verify-return'):
   need(set(d)=={'radians'} and number('radians'),'actual hinge readback')
  elif name=='stable-enter':need(set(d)=={'limitUptime'} and finite(d['limitUptime']) and d['limitUptime']>=30 and d['limitUptime']-30-1e-6<=u,'actual unchanged stable loop deadline');stable_limit=d['limitUptime']
  elif name=='set-call':need(set(d)=={'targetRadians'} and type(d['targetRadians']) in (float,int) and d['targetRadians']==math.pi,'exact native target')
  elif name=='sample-angle-call':
   need(set(d)=={'width','height'} and number('width') and number('height'),'actual returned AX frame');frame=(d['width'],d['height'])
  elif name=='sample-state-call':
   need(set(d)=={'radians'} and number('radians'),'actual returned hinge angle');angle=d['radians'];state_time=t
  elif name=='sample-result':
   need(set(d)=={'foreground','accepted','sampleEpoch'} and type(d['foreground']) is bool and type(d['accepted']) is bool,'actual foreground/sample result')
   good=d['foreground'] and finite(angle,*frame) and abs(angle-math.pi)<=.05 and abs(min(frame)-669)<=2 and abs(max(frame)-951)<=2
   need(d['accepted'] is good,'actual sample predicate mismatch')
   if good:
    need(finite(d['sampleEpoch']) and state_time<=d['sampleEpoch']<=t,'actual accepted sample epoch')
    streak+=1;accepted+=1;stable_rows.append(dict(epoch=d['sampleEpoch'],radians=angle,width=frame[0],height=frame[1]));stable_rows=stable_rows[-2:]
   else:
    need(d['sampleEpoch'] is None,'rejected sample cannot have accepted epoch');streak=0;stable_rows=[]
   count+=1
  elif name=='stable-return':need(set(d)=={'count'} and type(d['count']) is int and d['count']==2 and streak==2,'two actual settled samples')
  else:need(d=={},'unexpected stage fields')
  if name in fixed:
   i0=fixed.index(name)
   if name=='stable-enter':stable_start=u;expected='sample-frame-call'
   elif name=='verify-return' and (d['radians'] is None or abs(d['radians']-math.pi)>.05):
    # Actual wrong readback can be recorded, but the unchanged strict
    # assertion must not admit a subsequent settled stage.
    expected=set()
   else:expected=fixed[i0+1]
  elif name=='sample-frame-call':expected='sample-angle-call'
  elif name=='sample-angle-call':expected='sample-state-call'
  elif name=='sample-state-call':expected='sample-result'
  elif name=='sample-result':expected='stable-return' if streak==2 else {'sample-frame-call','stable-timeout'}
  elif name=='stable-timeout':
   need(stable_start is not None and stable_limit is not None and u>=stable_limit,'actual stable timeout chronology');expected=set()
  elif name=='stable-return':expected='marker-write-call'
  elif name=='marker-write-call':expected='marker-write-return'
  elif name=='marker-write-return':expected=set()
 start=o['startMarker']
 if start is not None:
  p=unpack(start,'opened.start.json',8192);need(type(p) is dict and set(p)=={'phase','requestEpoch','fromRadians','toRadians','pre'} and p['phase']=='opened','actual opened start marker')
  need(finite(p['requestEpoch'],p['fromRadians'],p['toRadians']) and last<=p['requestEpoch']<=o['captureEndEpoch'] and abs(p['fromRadians'])<=.05 and abs(p['toRadians']-math.pi)<=.05,'actual opened request identity')
  pre=p['pre'];need(type(pre) is list and len(pre)==2,'actual opened pre samples')
  for row in pre:
   need(type(row) is dict and set(row)=={'epoch','radians','width','height'} and finite(*row.values()) and abs(row['radians']-math.pi)<=.05 and abs(min(row['width'],row['height'])-669)<=2 and abs(max(row['width'],row['height'])-951)<=2,'actual settled opened sample')
  need(p['requestEpoch']<=pre[0]['epoch']<pre[1]['epoch']<=o['captureEndEpoch'],'actual opened pre chronology')
  if last_name in ('stable-return','marker-write-call','marker-write-return'):need(pre==stable_rows,'actual marker matches observed settled samples')
 elif last_name=='marker-write-return':need(False,'observed published marker missing at capture')
 return dict(lastObservedStage=last_name,lastObservedByWaitEnd=last_by_wait,completedSamples=count,acceptedSamples=accepted,startMarkerObserved=start is not None,captureError=None,cause='not-established')
def derive(text):
 need(sha(text.encode())==V6_SHA,'exact frozen derived V6 native')
 x=once(text,"'kind':'"+OLD_KIND+"'","'kind':'"+KIND+"'")
 x=once(x,"SOURCE_SHA='"+OLD_FIX+"'","SOURCE_SHA='"+FIX+"'")
 old="                else:start=wait_marker(test,directory,phase+'.start.json',since,deadline,out/'run.log')"
 new="""                else:
                    if phase=='opened':
                        stage_wait_wall=time.time();stage_wait_mono=time.monotonic()
                        try:start=wait_marker(test,directory,phase+'.start.json',since,deadline,out/'run.log')
                        except Exception as wait_error:
                            report['openedObservation']=collect_opened(directory,test,since,last,deadline,stage_wait_wall,stage_wait_mono,wait_error)
                            raise
                    else:start=wait_marker(test,directory,phase+'.start.json',since,deadline,out/'run.log')"""
 return once(x,old,new)
def previous(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for c,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  git(repo,'merge-base','--is-ancestor',c,ref);need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact V6 source/actual activation')
 folder=OLD.rsplit('/',1)[0];need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r',FREEZE,'--',folder),'exact V6 package')
 raw=exact(repo,ref,OLD,OLD_SHA);need(raw==git(repo,'show',FREEZE+':'+OLD),'exact immutable V6 adapter');v6=module(raw,repo/OLD,'v7_stage_v6')
 base,v5text=v6.previous(repo);return v6,v6.derive(v5text)
def load(repo):
 old,text=previous(repo);derive(text);base=old.derive;old.derive=lambda v5:derive(base(v5))
 fixture=HERE/'DuoPoseMappingUITests.swift';need(fixture.resolve()==fixture and fixture.stat().st_nlink==1 and sha(fixture.read_bytes())==FIX,'exact diagnostic fixture')
 m=old.load(Path(repo).resolve());m.DIR=HERE;m.__dict__['collect_opened']=collect_opened;return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run'));a=p.parse_args();m=load(Path.cwd())
 if a.mode=='check':m.check()
 else:os.umask(0o077);raise SystemExit(m.run())
