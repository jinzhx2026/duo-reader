"""Dormant exact F05 pre-phone phase evidence and same-UUID bootstatus remedy."""
import ast,hashlib,json,math,os,re,stat,subprocess as sp,time,types,uuid
from pathlib import Path
POLICY='F05-DIRECT-PREPHONE-1';CASE='DuoReaderUITests/F05DirectTopicTests/testDirectSourceChooser'
STEM='01-f05-direct';JOURNAL='prephone-phases.jsonl';MAX=64<<10
FAILED='ebebb89d2495f2d0f2f57829ce53d0ff07421347';FAILED_TREE='051ab94fa0d78640dbf092d0119c18e27d5c61d5'
OLD_RECEIPT='ci/f05-direct-topic-receipt-draft/receipt.py';OLD_RECEIPT_SHA='11b0e7007f98233e49a9e259403d37a1598e3a03546248b5d1b8b467d0f4f649'
OLD_RUNNER='ci/f05-direct-topic-native-runner-draft/runner.py';OLD_RUNNER_SHA='276a22617a045f906acc5cb35b56e01d96710016314e4a5637884c45fde63ec4'
OLD_LIFE_SHA='b08065aba938ed2b084875cfa75757e57e5b406261404a1988d0972bd20c8628'
BOOT='ci/epub-targeted-boot-retry-draft/boot_retry.py';BOOT_SHA='58c3da196816bf4e36c15c0d5792a329dc16621e93334cedbba34e2fead45de3'
BOOT_FREEZE='4684cd2a7122c6645ff08d50972e7b9168a79f4e';BOOT_TREE='c04b3af57a4716087ab9f4cc39eca9bba4aea5cd'
NEW_LIFE_SHA='121a5e3810c85526f4c15c0b56a591c01c1cb4790a3ef81deab91dc6a3a1752a'
LIFECYCLE=('created','record-request','record-ready','test-start','test-exit','record-stop','state-and-original-replay')
STAGES=('inventory-preboot','boot-command','bootstatus','inventory-postboot','listapps-fresh','install','native-init','native-preflight','display-enumerate','display-panel','phone-publish')
RETRY='bootstatus-retry'
LIMITS={'inventory-preboot':60,'boot-command':90,'bootstatus':240,RETRY:180,'inventory-postboot':60,'listapps-fresh':60,'install':120,'native-init':None,'native-preflight':None,'display-enumerate':60,'display-panel':None,'phone-publish':None}
OWNED=('bootstatus',RETRY)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON key');d[k]=v
 return d
def uid(x):
 need(type(x) is str and re.fullmatch('[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',x) and str(uuid.UUID(x)).upper()==x,'exact dedicated UUID');return x
def nameid(name):
 need(type(name) is str and name.startswith('DuoF05Direct-'),'exact F05 dedicated name')
 value=name.removeprefix('DuoF05Direct-');need(str(uuid.UUID(value))==value.lower(),'exact dedicated name UUID')
 return name
def num(x):need(type(x) in (int,float) and math.isfinite(x),'invalid phase timing');return x
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def exact(repo,ref,path,digest):
 p=repo/path;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'unsafe tracked F05 support')
 raw=p.read_bytes();need(sha(raw)==digest and raw==git(repo,'show',ref+':'+path)==git(repo,'show','HEAD:'+path),'exact F05 support drift '+path);return raw
def module(raw,path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def context(repo,commit):
 need(re.fullmatch('[a-f0-9]{40}',commit) and git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact F05 source commit')
 for ref,tree in ((FAILED,FAILED_TREE),(BOOT_FREEZE,BOOT_TREE)):
  git(repo,'merge-base','--is-ancestor',ref,commit);need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact historical source tree')
def status_helper(repo):
 raw=exact(repo,BOOT_FREEZE,BOOT,BOOT_SHA);m=module(raw,repo/BOOT,'f05_exact_epub_owned_status')
 need((m.FIRST,m.RETRY,m.REAP,m.ABSENCE)==(240,180,10,5),'exact existing owned bootstatus limits')
 return m
class Journal:
 """Private bounded fixed-schema markers; no raw commands/results/messages."""
 def __init__(self,out,udid,name,case):
  need(case==CASE,'exact F05 pre-phone case');self.udid=uid(udid);self.name=nameid(name);self.rows=[];self.size=0;self.last=None
  out=Path(out).resolve();need(out.is_dir() and out.stat().st_mode&0o077==0,'private phase directory')
  path=out/JOURNAL;fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600);self.file=os.fdopen(fd,'wb')
  try:self.write(dict(kind='header',version=POLICY,case=case,udid=self.udid,name=self.name,epoch=time.time()))
  except BaseException:self.file.close();raise
 def __enter__(self):return self
 def __exit__(self,*_):self.file.close()
 def write(self,row):
  raw=canonical(row)+b'\n';need(self.size+len(raw)<=MAX and len(self.rows)<64,'phase evidence bound')
  self.file.write(raw);self.file.flush();os.fsync(self.file.fileno());self.size+=len(raw);self.rows.append(row)
 def phase(self,stage,action,owned=None):
  need(stage in LIMITS and (owned is not None)==(stage in OWNED),'exact phase schema')
  start=time.monotonic();self.write(dict(kind='begin',stage=stage,epoch=time.time(),limit=LIMITS[stage]))
  outcome='error';code=observed=None
  try:
   result=action();outcome='ok';code=0 if LIMITS[stage] is not None else None;return result
  except sp.TimeoutExpired as ex:
   # A timeout while reaping an owned process is not an eligible
   # original bootstatus timeout. Preserve unconfirmed group diagnosis.
   rows=[] if owned is None else owned.get('bootSteps',[])
   if len(rows)==1 and rows[0].get('status')=='unreaped':outcome='error'
   else:outcome='timeout';observed=ex.timeout
   raise
  except sp.CalledProcessError as ex:outcome='nonzero';code=ex.returncode;raise
  except (KeyboardInterrupt,SystemExit):outcome='cancelled';raise
  finally:
   row=dict(kind='end',stage=stage,epoch=time.time(),seconds=round(time.monotonic()-start,3),outcome=outcome,exitCode=code,observedTimeout=observed)
   if owned is not None:
    r=owned.get('bootSteps',[]);row['ownedGroupReaped']=len(r)==1 and r[0].get('ownedGroupReaped') is True
    raw=r[0].get('status') if len(r)==1 else None;row['ownedOutcome']=raw if raw in ('ok','timeout','nonzero','unreaped','error') else 'unconfirmed'
   self.write(row);self.last=row
 def bootstatus(self,repo,sim,*,helper=None):
  b=status_helper(repo) if helper is None else helper
  need(tuple(sim)==('xcrun','simctl'),'exact actual simulator command')
  args=[*sim,'bootstatus',self.udid,'-b']
  def owned(stage,label,limit):
   rows={}
   return self.phase(stage,lambda:b.owned_status(args,rows,label,limit),rows)
  try:owned('bootstatus','status',240)
  except sp.TimeoutExpired:
   command=[r for r in self.rows if r.get('kind')=='end' and r.get('stage')=='boot-command']
   r=self.last
   need(len(command)==1 and command[0]['outcome']=='ok' and command[0]['exitCode']==0 and r['stage']=='bootstatus' and r['outcome']=='timeout' and r['ownedGroupReaped'] is True and r['ownedOutcome']=='timeout' and r['observedTimeout']==240 and r['seconds']>=239.9,'strict first timeout retry admission')
   owned(RETRY,'status-retry',180)
 def ready(self):
  self.write(dict(kind='ready',epoch=time.time(),udid=self.udid))
def prephone(repo,out,h,lease,paths,binaries,plugin,command,panel,save,native_class,sim,bundle,case,*,helper=None):
 """Only replacement for the exact prior F05 postbuild/prephone block."""
 u=uid(lease.udid);need(lease.issued and case==CASE and bundle=='com.jin.duoreader','actual owned fresh F05 lease')
 with Journal(out,u,lease.name,case) as j:
  def pre():
   need(h.own_row(h.inventory(),lease.name,u)['state']=='Shutdown','new F05 device not shut down')
  j.phase('inventory-preboot',pre)
  j.phase('boot-command',lambda:command([*sim,'boot',u],90))
  j.bootstatus(repo,sim,helper=helper)
  def post():
   row=h.own_row(h.inventory(),lease.name,u);need(row['state']=='Booted' and row.get('isAvailable') is True,'actual F05 boot failed')
  j.phase('inventory-postboot',post)
  def fresh():
   listing=command([*sim,'listapps',u]);need(all(b not in listing for b in binaries),'preexisting F05 apps')
  j.phase('listapps-fresh',fresh)
  j.phase('install',lambda:command([*sim,'install',u,str(paths[bundle])],120))
  native=j.phase('native-init',lambda:native_class(repo,h)(lease,time.time(),binaries,plugin))
  j.phase('native-preflight',native.preflight)
  mapping=j.phase('display-enumerate',lambda:command([*sim,'io',u,'enumerate']))
  display=j.phase('display-panel',lambda:panel(mapping))
  def publish():
   h.store(out,out/'displays.txt',mapping.encode(),64<<10)
   phone=dict(udid=u,name=lease.name,case=case,model='iPhone18,3',ios='27.3',display=display,pixels=[1206,2622]);save('phone.json',phone);return phone
  phone=j.phase('phone-publish',publish);j.ready()
 return native,display,phone
OLD_BLOCK="""  st.need(h.own_row(h.inventory(),lease.name,u)['state']=='Shutdown','new F05 direct device not shut down');command([*SIM,'boot',u],90);command([*SIM,'bootstatus',u,'-b'],240)
  row=h.own_row(h.inventory(),lease.name,u);st.need(row['state']=='Booted' and row.get('isAvailable') is True,'actual F05 direct boot failed')
  listing=command([*SIM,'listapps',u]);st.need(all(b not in listing for b in binaries),'preexisting F05 direct apps');command([*SIM,'install',u,str(paths[BUNDLE])],120)
  native=fhost.native_class(repo,h)(lease,time.time(),binaries,plugin);native.preflight();mapping=command([*SIM,'io',u,'enumerate']);display=panel(mapping);h.store(out,out/'displays.txt',mapping.encode(),64<<10);phone=dict(udid=u,name=lease.name,case=CASE,model='iPhone18,3',ios='27.3',display=display,pixels=[1206,2622]);save('phone.json',phone)
"""
NEW_BLOCK="  native,display,phone=prephone(repo,out,h,lease,paths,binaries,plugin,command,panel,save,fhost.native_class,SIM,BUNDLE,CASE)\n"
def derive(raw):
 need(sha(raw)==OLD_LIFE_SHA,'exact old F05 derived lifecycle');s=raw.decode();need(s.count(OLD_BLOCK)==1,'exact old pre-phone block')
 return s.replace(OLD_BLOCK,NEW_BLOCK).encode()
def modules(repo,commit):
 repo=Path(repo).resolve();context(repo,commit)
 old=module(exact(repo,FAILED,OLD_RECEIPT,OLD_RECEIPT_SHA),repo/OLD_RECEIPT,'f05_old_exact_receipt')
 exact(repo,FAILED,OLD_RUNNER,OLD_RUNNER_SHA);status_helper(repo)
 m=old.modules(repo,commit);raw=derive(m['runner'].lifecycle_source(repo));need(sha(raw)==NEW_LIFE_SHA,'exact new F05 pre-phone derived source')
 l=m['lifecycle'];nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='diagnostic'];need(len(nodes)==1,'exact lifecycle diagnostic')
 l.prephone=prephone;exec(compile(ast.get_source_segment(raw.decode(),nodes[0]),l.__file__,'exec'),l.__dict__)
 return m
def verify(raw,life,phone=None,*,positive=False):
 """Independent strict replay of positive completed journal or partial red prefix."""
 need(type(raw) is bytes and 0<len(raw)<=MAX and raw.endswith(b'\n'),'bounded canonical phase journal')
 rows=[]
 for line in raw.splitlines():
  row=json.loads(line,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite phase value')))
  need(type(row) is dict and canonical(row)==line,'canonical phase row');rows.append(row)
 need(0<len(rows)<65,'phase row bound')
 header=rows[0];need(set(header)=={'kind','version','case','udid','name','epoch'} and (header['kind'],header['version'],header['case'])==('header',POLICY,CASE),'exact pre-phone header')
 u=uid(header['udid']);name=nameid(header['name']);events=life['events']
 need(type(events) is list and 1<=len(events)<=len(LIFECYCLE) and tuple(e['event'] for e in events)==LIFECYCLE[:len(events)] and all(num(x['epoch'])<num(y['epoch']) for x,y in zip(events,events[1:])), 'exact lifecycle event prefix')
 need(set(events[0])=={'event','epoch','udid','name'},'exact lifecycle created fields')
 need(life['case']==CASE and life['udid']==u and life['name']==name and events and events[0]['event']=='created' and events[0]['udid']==u and events[0]['name']==name and 0<num(events[0]['epoch'])<=num(header['epoch']),'exact created lifecycle and pre-phone identity')
 if phone is not None:need(phone['udid']==u and phone['name']==name and phone['case']==CASE,'same F05 phone identity')
 schedule=list(STAGES);i=0;prev=header['epoch'];active=None;last=None;retry=False;ready=None;terminal=False
 for row in rows[1:]:
  stamp=num(row['epoch']);need(stamp>0 and stamp>=prev,'phase chronology');prev=stamp
  kind=row.get('kind')
  if kind=='ready':
   need(set(row)=={'kind','epoch','udid'} and row['udid']==u and active is None and not terminal and i==len(schedule) and ready is None,'exact ready boundary')
   ready=stamp;continue
  need(ready is None and not terminal and i<len(schedule),'stage after terminal/ready')
  stage=schedule[i]
  if kind=='begin':
   need(active is None and set(row)=={'kind','stage','epoch','limit'} and row['stage']==stage and (row['limit'] is None if LIMITS[stage] is None else type(row['limit']) is int and row['limit']==LIMITS[stage]),'exact phase begin')
   active=row;continue
  need(kind=='end' and active is not None and row.get('stage')==stage and set(row)=={'kind','stage','epoch','seconds','outcome','exitCode','observedTimeout'}|({'ownedGroupReaped','ownedOutcome'} if stage in OWNED else set()),'exact phase end')
  sec=num(row['seconds']);need(sec>=0 and abs(stamp-active['epoch']-sec)<=3,'measured phase duration')
  outcome=row['outcome'];code=row['exitCode'];obs=row['observedTimeout'];need(outcome in ('ok','timeout','nonzero','error','cancelled'),'fixed phase outcome')
  if outcome=='ok':need(obs is None and (type(code) is int and code==0 if LIMITS[stage] is not None else code is None),'successful phase exit')
  elif outcome=='timeout':need(code is None and 0<num(obs)<=720 and sec>=obs-.1 and (LIMITS[stage] is None or obs==LIMITS[stage]),'actual phase timeout duration')
  elif outcome=='nonzero':need(type(code) is int and code!=0 and obs is None,'actual nonzero phase exit')
  else:need(code is None and obs is None,'error/cancellation phase exit')
  if stage in OWNED:
   need(type(row['ownedGroupReaped']) is bool and row['ownedOutcome'] in ('ok','timeout','nonzero','unreaped','error','unconfirmed'),'exact group reap report')
   if outcome in ('ok','nonzero','timeout'):need(row['ownedOutcome']==outcome,'actual owned status outcome')
   if outcome in ('ok','nonzero'):need(row['ownedGroupReaped'] is True,'owned status group unconfirmed')
  active=None;last=row;i+=1
  if outcome!='ok':
   if stage=='bootstatus' and outcome=='timeout' and row['ownedGroupReaped'] is True:
    # All prior successful phases including initial boot command are
    # mandatory by ordered prefix. A successful retry is not presumed.
    schedule.insert(i,RETRY)
   else:terminal=True
  if stage==RETRY:retry=True
 if ready is not None:
  need(phone is not None,'actual published phone required')
  rec=[e for e in events if e['event']=='record-request']
  if rec:need(len(rec)==1 and ready<=num(rec[0]['epoch']),'pre-phone readiness before recorder')
 else:need(len(events)==1 and life['diagnosticCompleted'] is not True,'record/UI lifecycle without pre-phone readiness')
 if ready is None and positive:raise ValueError('actual pre-phone readiness missing')
 if positive:
  need(life['diagnosticCompleted'] is True and ready is not None and any(e['event']=='record-request' for e in events),'complete actual pre-phone lifecycle required')
  return dict(scope=POLICY,uid=u,retryUsed=retry,readyEpoch=ready)
 if ready is not None:return dict(scope=POLICY,uid=u,phase='pre-phone-complete',outcome='ready',retryUsed=retry)
 if active is not None:
  return dict(scope=POLICY,uid=u,phase=active['stage'],outcome='incomplete',retryUsed=retry or active['stage']==RETRY)
 if terminal:return dict(scope=POLICY,uid=u,phase=last['stage'],outcome=last['outcome'],retryUsed=retry)
 # An eligible timeout without retry begin is never represented as
 # completed or retried. Preserve last actually observed stage.
 return dict(scope=POLICY,uid=u,phase=last['stage'] if last else 'pre-phone',outcome=('prefix-complete' if last['outcome']=='ok' else last['outcome']) if last else 'not-started',retryUsed=retry)
