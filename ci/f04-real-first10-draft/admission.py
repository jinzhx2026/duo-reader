"""Actual first ten owned Files/reader checkpoints; no UI/receipt claim or launch."""
import hashlib,json,math,os,plistlib,re,subprocess as sp,sys,time,types
from pathlib import Path
HOST_DIR='ci/f04-real-late-host-draft';FREEZE='506febca8653f8f37acae94d6dfea663066b4d1c';TREE='b768df7329fc79da35e74a7952e2a6ba9ad84fe2'
PINS={'native.py':'4114f7d29517127fd510455d5604de39423757b0ed5e017b3780529fb1efdf53','owned_fs.py':'ad7b730e89f1bd5807de2ee2f7d4147149f4ed7ca7b971b9928aed631b25ba11','transaction.py':'45fb3c71e0773d873d7948d305e6c97d439c4d242503d717eda414c77b2ab580','prepare_probe.py':'c4d943906a5d3bcb6e858ce48efeece6dda66738f9aed922a59acf95b85ad1c0'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(repo):
 repo=Path(repo).resolve()
 def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
 need(git('rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact frozen host tree');git('merge-base','--is-ancestor',FREEZE,'HEAD')
 folder=repo/HOST_DIR
 for fname,d in PINS.items():
  p=folder/fname;raw=p.read_bytes();need(p.resolve()==p and p.stat().st_nlink==1 and sha(raw)==d and raw==git('show',FREEZE+':'+HOST_DIR+'/'+fname)==git('show','HEAD:'+HOST_DIR+'/'+fname),'exact frozen host module')
 sys.path.insert(0,str(folder))
 try:
  import native as n,owned_fs as fs,transaction as t
 finally:sys.path.remove(str(folder))
 for module,fname in ((n,'native.py'),(fs,'owned_fs.py'),(t,'transaction.py')):
  need(Path(module.__file__).resolve()==folder/fname,'exact host module identity')
 return n,fs,t,t.contract(repo)
SCHEMA='F04-REAL-FILES-CALLBACK-1'
STAGES=('F04Tomato-export-confirmed','F04Company-export-confirmed','F04Fruit-export-confirmed',
        'F04Tomato-import-returned','F04Company-import-returned','F04Fruit-import-returned','A-dwell','B0-dwell','B1-dwell','C-dwell')
APP='com.jin.duoreader'
PLAN=[]
for role,title in (('c','F04Tomato'),('b','F04Company'),('a','F04Fruit')):
 PLAN.append((('com.jin.f04late.'+role,'export',title+'.txt','-'),('com.jin.f04late.'+role,'reopen',title+'.txt','-')))
for title in ('F04Tomato','F04Company','F04Fruit'):PLAN.append(((APP,'import',title+'.txt','-'),))
for title,p in (('F04Fruit','0'),('F04Company','0'),('F04Company','1'),('F04Tomato','0')):PLAN.append(((APP,'dwell',title+'.txt',p),))
class Pending(Exception):pass
def callback(raw,spec,token,since,request_epoch,mtime,c):
 r=c.parse(raw,2048);need(type(r) is dict and set(r)=={'schema','token','bundle','pid','epoch','event','file','digest','key','paragraph','recordSHA256'} and all(type(v) is str for v in r.values()),'exact actual callback schema')
 bundle,event,file,para=spec
 need((r['schema'],r['token'],r['bundle'],r['event'],r['file'],r['paragraph'])==(SCHEMA,token,bundle,event,file,para),'actual callback identity')
 need(re.fullmatch('[1-9][0-9]{0,9}',r['pid']) is not None and 0<int(r['pid'])<=2147483647,'actual callback PID')
 try:epoch=float(r['epoch'])
 except ValueError:raise ValueError('actual callback epoch')
 need(math.isfinite(epoch) and since<=epoch<=time.time()+1 and abs(epoch-mtime)<=5,'actual callback timestamp')
 # Dwell may legitimately follow reader checkpoint (real 1.4s commit). Files
 # callbacks must have completed before actual UI checkpoint request.
 if event!='dwell':need(epoch<=request_epoch+1,'actual Files callback after checkpoint')
 else:need(epoch<=request_epoch+60,'actual dwell missed checkpoint window')
 role=next(i for i,(_,title,_) in enumerate(c.ROWS) if file==title+'.txt')
 if event in ('export','reopen'):
  need(r['digest']==c.sha(c.RAW[role]) and r['key']==r['recordSHA256']=='-','actual donor payload/reopened digest')
 elif event=='import':
  need(r['digest']==r['key']==r['recordSHA256']=='-','actual picker callback no invented digest')
 else:
  need(r['digest']==c.sha(c.RAW[role]) and r['key']==c.KEYS[role] and len(r['recordSHA256'])==64 and all(x in '0123456789abcdef' for x in r['recordSHA256']),'actual dwell record digest')
 return r,epoch,role
def snapshot(tree,step,c):
 if step<3:return None
 col=('Library','Application Support','Collection');prefs=('Library','Preferences',APP+'.plist')
 try:cat=tree.read(col+('index.json',),2<<20)
 except FileNotFoundError:raise Pending('catalog not persisted')
 obj=c.parse(cat[0],2<<20);need(type(obj) is dict and type(obj.get('volumes')) is list and obj.get('removed') in (None,[]),'actual catalog structure')
 wanted=(2,) if step==3 else (1,2) if step==4 else (0,1,2)
 rows=obj['volumes']
 if len(rows)<len(wanted):raise Pending('catalog not yet committed')
 need(len(rows)==len(wanted) and all(type(x) is dict for x in rows),'exact expected imported count')
 need(all(row.get('id')==c.KEYS[i][6:] and row.get('file')==c.KEYS[i][6:]+'.txt' and row.get('title')==c.ROWS[i][1] and row.get('source') is None for row,i in zip(rows,wanted)),'actual reversed import order and exact identities')
 names=tree.names(col);need('citation-decisions-v1.json' not in names and {x for x in names if Path(x).suffix.lower() in ('.txt','.epub','.pdf','.docx','.doc')}=={c.KEYS[i][6:]+'.txt' for i in wanted},'actual original inventory')
 originals={}
 for i in wanted:
  k=c.KEYS[i];raw,stamp=tree.read(col+(k[6:]+'.txt',),256);need(raw==c.RAW[i],'actual committed original exact bytes');originals[k]=(raw,stamp)
 try:prefs_raw=tree.read(prefs,4<<20)[0]
 except FileNotFoundError:
  if step>=6:raise Pending('reader preferences not persisted')
  prefs_raw=None
 p=plistlib.loads(prefs_raw) if prefs_raw is not None else {}
 need(type(p) is dict,'actual preferences')
 expected={} if step<6 else {0:(0,)}
 if step>=7:expected[1]=(0,) if step==7 else (0,1)
 if step>=9:expected[2]=(0,)
 keys={k for k in p if k.startswith('owned.') and type(p[k]) is bytes}
 wantedkeys={c.KEYS[i] for i in expected}
 if keys<wantedkeys:raise Pending('reader records not persisted')
 need(keys==wantedkeys,'unexpected reader records')
 records={};anchors={};extracts={}
 for i,indices in expected.items():
  key=c.KEYS[i];raw=p[key];obj=c.parse(raw,1<<20);paras=c.ROWS[i][2].splitlines();revision='import-1:'+key[6:];anchor=indices[-1]
  need(type(obj) is dict and type(obj.get('paragraphCount')) is int and obj['paragraphCount']==len(paras),'actual paragraph count')
  rows=obj.get('extracts')
  if not isinstance(rows,list) or len(rows)<len(indices):raise Pending('dwell not yet committed')
  need(len(rows)==len(indices) and all(type(x) is dict and type(x.get('index')) is int for x in rows) and {x['index'] for x in rows}==set(indices),'actual exact committed extract inventory')
  for line in rows:
   j=line['index'];need(line.get('text')==paras[j] and line.get('capturedRevision')==revision,'actual source quote/revision')
   if line.get('dwellRevision')!=revision:raise Pending('actual dwell revision not persisted')
  if type(p.get(key+'.paragraph')) is not int or p[key+'.paragraph']!=anchor or type(obj.get('page')) is not int or obj['page']!=anchor:raise Pending('actual anchor not persisted')
  need(type(obj.get('visited')) is list and bool(obj['visited']) and not obj.get('annotations'),'actual reader visit/no authored notes')
  records[key]=raw;anchors[key]=anchor;extracts[key]=rows
 return dict(catalog=cat,originals=originals,records=records,anchors=anchors,extracts=extracts)
class Prefix:
 def __init__(self,tree,c,since):
  self.tree=tree;self.c=c;self.since=since;self.token=None;self.path=None;self.prior={}
 def locate(self):
  try:names=self.tree.names(('Documents',))
  except FileNotFoundError:return None
  found=[x for x in names if x.startswith('f04-late-runner-')]
  need(len(found)<=1,'ambiguous actual runner session')
  if not found:return None
  token=self.c.token(found[0].removeprefix('f04-late-runner-'));path=('Documents',found[0]);need(self.path is None or self.path==path,'actual runner session moved')
  self.token=token;self.path=path;return path
 def inspect(self,step,temp=None):
  need(step==len(self.prior),'exact next runner stage');path=self.locate()
  if path is None:return None
  stage=STAGES[step];known={s+e for s in self.prior for e in ('.request','.ack')};current=stage+'.request';names=self.tree.names(path)
  if temp is not None:known.add(temp)
  need(known<=names<=known|{current},'unexpected runner prefix inventory')
  for s,(raw,ack,stamp,ack_stamp) in self.prior.items():
   need(self.tree.read(path+(s+'.request',),1024)==(raw,stamp) and self.tree.read(path+(s+'.ack',),128)==(ack,ack_stamp),'actual immutable prior runner prefix')
  if current not in names:return None
  raw,stamp=self.tree.read(path+(current,),1024);r=self.c.parse(raw,1024)
  need(type(r) is dict and set(r)=={'schema','token','stage','nonce'} and (r['schema'],r['token'],r['stage'])==(self.c.SCHEMA,self.token,stage),'actual runner request')
  nonce=self.c.token(r['nonce']);need(nonce!=self.token and nonce.encode() not in {x[1] for x in self.prior.values()},'fresh unique actual runner nonce')
  epoch=stamp[5]/1e9;need(self.since<=epoch<=time.time()+1 and time.time()-epoch<65,'fresh actual runner request')
  return raw,stamp,nonce,epoch
def preflight(repo,native,deadline):
 n,fs,t,c=load(repo)
 need(type(native) is n.Native and native.fresh,'actual previously fresh owned native preflight')
 native.bindings(deadline)
 for b in (APP,*n.DONORS):
  path=native.container(b,'data',deadline);need(path==native.paths[(b,'data')],'actual donor/app preflight container')
  tree=fs.Tree(path)
  try:
   if (path/'Documents').exists():need(not any(x.startswith('f04-files-') for x in tree.names(('Documents',))),'preexisting real callback directory')
  finally:tree.close()
 native.f04_files_fresh=True
class Admission:
 def __init__(self,repo,native,test,deadline):
  n,fs,t,c=load(repo)
  need(type(native) is n.Native and native.fresh and getattr(native,'f04_files_fresh',False) is True and type(test) is sp.Popen and test.poll() is None,'actual owned preflight and test')
  self.n=n;self.fs=fs;self.t=t;self.c=c;self.native=native;self.test=test;self.deadline=deadline
  self.prefix=Prefix(native.runner,c,native.since);self.trees={APP:native.data};self.events={};self.processes={};self.states={};self.prior_epoch=native.since
  for b in n.DONORS:self.trees[b]=fs.Tree(native.paths[(b,'data')])
 def guard(self,end,r=None):
  need(self.test.poll() is None and time.monotonic()<min(end,self.deadline) and (r is None or time.time()-r[3]<65),'actual test/checkpoint deadline')
 def verify_bundles(self,end,bundle):
  self.native.bindings(end)
  if bundle!=APP:
   for kind in ('app','data'):need(self.native.container(bundle,kind,end)==self.native.paths[(bundle,kind)],'actual donor executable/container drift')
   self.trees[bundle].verify()
 def observe(self,bundle,pid,end):
  self.native.probe_bytes();exe=self.native.paths[(bundle,'app')]
  raw=self.n.command([str(self.native.probe),str(pid),str(exe)],end,2)
  actual=self.n.proc_result(raw,pid,self.native.since,time.time()+1)
  need(bundle not in self.processes or self.processes[bundle]==actual,'actual same app/donor PID and start')
  return actual
 def path(self,spec):
  bundle,event,file,para=spec
  return self.trees[bundle],('Documents','f04-files-'+self.prefix.token),event+'-'+file+('-'+para if event=='dwell' else '')+'.json'
 def callbacks(self,step,r):
  expected=[s for row in PLAN[:step+1] for s in row];latest=set(PLAN[step]);prior=set(self.events)
  out={};epoch=self.native.since
  for spec in expected:
   tree,folder,name=self.path(spec)
   try:raw,stamp=tree.read(folder+(name,),2048)
   except FileNotFoundError:raise Pending('actual callback not yet present')
   if spec in prior:need(self.events[spec][:2]==(raw,stamp),'actual immutable callback prefix')
   obj,tm,role=callback(raw,spec,self.prefix.token,self.native.since,r[3] if spec in latest else self.events[spec][4],stamp[5]/1e9,self.c)
   need(tm>=epoch,'actual callback chronology');epoch=tm
   out[spec]=(raw,stamp,obj,role,r[3] if spec in latest else self.events[spec][4])
  for bundle,tree in self.trees.items():
   expected_names={self.path(spec)[2] for spec in expected if spec[0]==bundle}
   folder=('Documents','f04-files-'+self.prefix.token)
   try:names=tree.names(folder)
   except FileNotFoundError:names=set()
   if expected_names-names:raise Pending('actual callbacks not committed')
   need(names==expected_names,'unexpected extra/duplicate/violation callback')
  return out
 def verify_state(self,step,current,events):
  if step<3:return
  need(current is not None,'actual live state')
  if self.states:
   last=self.states[max(self.states)]
   if last is not None:
    for key,prior in last['originals'].items():need(current['originals'].get(key)==prior,'actual prior original bytes/stamp drift')
    for key,prior in last['extracts'].items():
     now=current['extracts'].get(key,[])
     for line in prior:need(line in now,'actual earlier dwell lost or changed')
  if step>=6:
   latest=events[PLAN[step][0]][2];raw=current['records'][latest['key']]
   if sha(raw)!=latest['recordSHA256']:raise Pending('actual persisted record does not yet match real dwell callback')
 def run(self):
  for step,stage in enumerate(STAGES):
   end=min(self.deadline,time.monotonic()+300);r=None
   while time.monotonic()<end:
    self.guard(end);r=self.prefix.inspect(step)
    if r is not None:break
    time.sleep(.1)
   need(r is not None,'actual runner request missing')
   end=min(end,self.t.Transaction.local(r[3],self.deadline,65))
   bundle=PLAN[step][0][0];self.verify_bundles(end,bundle)
   while True:
    self.guard(end,r)
    try:
     events=self.callbacks(step,r);state=snapshot(self.native.data,step,self.c);self.verify_state(step,state,events);break
    except Pending:time.sleep(.1)
   samples={self.observe(bundle,int(events[spec][2]['pid']),end) for spec in PLAN[step]}
   need(len(samples)==1,'actual matched same donor/app PID')
   sample=samples.pop();need(sample[1]+sample[2]/1e6<=min(float(events[spec][2]['epoch']) for spec in PLAN[step]),'actual process start after callback')
   def final_guard(temp):
    self.guard(end,r);need(self.prefix.inspect(step,temp)==r and self.callbacks(step,r)==events,'actual callback/runner prefix modified before ACK')
    need(self.observe(bundle,sample[0],end)==sample and snapshot(self.native.data,step,self.c)==state,'actual process/state drift before ACK')
   path=self.prefix.path+(stage+'.ack',)
   self.native.runner.exclusive(path,r[2].encode(),128,guard_with_temp=final_guard)
   ack,ack_stamp=self.native.runner.read(path,128);need(ack==r[2].encode(),'actual ACK readback')
   self.prefix.prior[stage]=(r[0],ack,r[1],ack_stamp);self.events=events;self.states[step]=state;self.processes[bundle]=sample
  return {stage:(raw,ack) for stage,(raw,ack,_,_) in self.prefix.prior.items()}
 def check_final_prefix(self):
  for stage,(raw,ack,request_stamp,ack_stamp) in self.prefix.prior.items():
   need(self.native.runner.read(self.prefix.path+(stage+'.request',),1024)==(raw,request_stamp) and self.native.runner.read(self.prefix.path+(stage+'.ack',),128)==(ack,ack_stamp),'actual first10 runner evidence drift during late case')
  expected=[s for row in PLAN for s in row]
  need(set(self.events)==set(expected),'complete real first10 callback prefix')
  for spec in expected:
   tree,folder,name=self.path(spec)
   need(tree.read(folder+(name,),2048)==self.events[spec][:2],'actual first10 callback drift during late case')
  for bundle,tree in self.trees.items():
   names={self.path(spec)[2] for spec in expected if spec[0]==bundle}
   need(tree.names(('Documents','f04-files-'+self.prefix.token))==names,'unexpected callback during late case')
 def run_late(self):
  prior=self.run();expected=self.processes[APP];old=self.native.observe;bindings=self.native.bindings
  self.check_final_prefix()
  def observe(pid,end):
   self.check_final_prefix();actual=old(pid,end);need(actual==expected,'actual same app PID/start from first10 through late transaction');return actual
  def bound(end):
   bindings(end);self.check_final_prefix()
  self.native.observe=observe;self.native.bindings=bound
  try:
   tx=self.t.Transaction(self.native,self.test,self.deadline,self.prefix.token,prior,self.c)
   self.transaction=tx;return tx.run()
  finally:self.native.observe=old;self.native.bindings=bindings
 def close(self):
  for b,tree in self.trees.items():
   if b!=APP:tree.close()
