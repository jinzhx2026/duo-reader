"""One actual owned late-list transaction. No native lifecycle or UI claim."""
import hashlib,json,os,plistlib,time,types
from pathlib import Path
from owned_fs import need
import native as n
CASE=n.CASE
STAGES=('F04Tomato-export-confirmed','F04Company-export-confirmed','F04Fruit-export-confirmed',
        'F04Tomato-import-returned','F04Company-import-returned','F04Fruit-import-returned',
        'A-dwell','B0-dwell','B1-dwell','C-dwell','healthy-baseline',
        'arm-late-list','late-only-BC','restore-A','restored-both')
COLLECTION=('Library','Application Support','Collection')
PREFS=('Library','Preferences',n.BUNDLE+'.plist')
SOURCE='ci/f04-real-late-endpoint-draft/contract.py';PIN='9750f9c527f9e4d984b6d4a9aa190f89b6c942553d05334f3302e69640d99864'
FREEZE='80bc0fcee5d9c200f55d36e2ba25d592d1a86833';TREE='2b77e847b09e4674c46e6a137f1bc2e50cccdaff'
def contract(repo):
 import subprocess as sp
 repo=Path(repo).resolve();path=repo/SOURCE;raw=path.read_bytes()
 def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
 need(path.resolve()==path and path.stat().st_nlink==1 and n.sha(raw)==PIN and raw==git('show',FREEZE+':'+SOURCE)==git('show','HEAD:'+SOURCE) and git('rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact frozen source contract')
 git('merge-base','--is-ancestor',FREEZE,'HEAD');m=types.ModuleType('f04_frozen_contract');m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def snapshot(tree,c):
 files=tree.names(COLLECTION);expected={k[6:]+'.txt' for k in c.KEYS}
 need({x for x in files if Path(x).suffix.lower() in ('.txt','.epub','.docx','.pdf','.doc')}==expected,'exact three original leaf inventory')
 catalog=tree.read(COLLECTION+('index.json',),2<<20);idx=c.parse(catalog[0],2<<20)
 need(type(idx) is dict and idx.get('removed') in (None,[]) and type(idx.get('volumes')) is list and len(idx['volumes'])==3,'exact live catalog')
 cat=idx['volumes']
 need(all(type(r) is dict for r in cat) and tuple('owned.'+r.get('id','') for r in cat)==c.KEYS and all(r.get('file')==k[6:]+'.txt' and r.get('title')==title and r.get('source') is None for r,k,(_,title,_) in zip(cat,c.KEYS,c.ROWS)),'exact fixture identity')
 prefs=plistlib.loads(tree.read(PREFS,4<<20)[0]);need(type(prefs) is dict,'actual preference shape')
 records={};anchors={}
 need({k for k in prefs if k.startswith('owned.') and type(prefs[k]) is bytes}==set(c.KEYS),'exact owned raw records')
 for k,(_,_,text),anchor in zip(c.KEYS,c.ROWS,(0,1,0)):
  raw=prefs[k];c.record(raw,k,text.splitlines());r=c.parse(raw,1<<20)
  need(type(prefs[k+'.paragraph']) is int and prefs[k+'.paragraph']==anchor and type(r.get('page')) is int and r['page']==anchor and type(r.get('visited')) is list and bool(r['visited']),'actual persisted source anchor')
  records[k]=raw;anchors[k]=anchor
 decision=tree.read(COLLECTION+('citation-decisions-v1.json',),64<<10) if 'citation-decisions-v1.json' in files else None
 need(decision is None,'disposable no decision history')
 originals={k:tree.read(COLLECTION+(k[6:]+'.txt',),256) for k in c.KEYS}
 return dict(catalog=catalog,volumes=cat,records=records,anchors=anchors,decision=decision,originals=originals)
def compare(base,current,c,changed):
 need(all(current[k]==base[k] for k in ('catalog','volumes','records','anchors','decision')),'actual index/reading/decision changed')
 for j,k in enumerate(c.KEYS):
  raw,s=current['originals'][k];before,stamp=base['originals'][k]
  need(raw==(c.CHANGED if j==0 and changed else before),'actual original bytes drift')
  if j!=0:need(s==stamp,'untouched B/C original stamp drift')
def evidence(s):
 return dict(catalogSHA256=n.sha(s['catalog'][0]),recordsSHA256={k:n.sha(v) for k,v in s['records'].items()},anchors=s['anchors'],decisionAbsent=s['decision'] is None,originalSHA256={k:n.sha(v[0]) for k,v in s['originals'].items()})
class Runner:
 '''Previous ten ACKs must have been validated by real host before this narrow stage.'''
 def __init__(self,tree,token,prior,c,started):
  c.token(token);self.tree=tree;self.token=token;self.path=('Documents','f04-late-runner-'+token);self.c=c;self.started=started;self.prior={}
  need(type(prior) is dict and tuple(prior)==STAGES[:10],'exact previously host-validated checkpoint prefix')
  for stage,(raw,ack) in prior.items():
   nonce=self.decode(stage,raw)
   need(ack==nonce.encode(),'actual previous nonce bytes')
   self.prior[stage]=(raw,nonce)
  self.inspect(STAGES[len(self.prior)],allow_absent=True)
 def decode(self,stage,raw):
  r=self.c.parse(raw,1024);need(type(r) is dict and set(r)=={'schema','token','stage','nonce'} and (r['schema'],r['token'],r['stage'])==(self.c.SCHEMA,self.token,stage),'exact real runner request')
  nonce=self.c.token(r['nonce']);need(nonce not in {x[1] for x in self.prior.values()} and nonce!=self.token,'unique request nonce');return nonce
 def inspect(self,stage,allow_absent=False):
  need(stage==STAGES[len(self.prior)],'exact next checkpoint')
  prior={s+ext for s in self.prior for ext in ('.request','.ack')}
  names=self.tree.names(self.path);leaf=stage+'.request'
  need(prior<=names<=prior|{leaf},'unexpected/stale/missing runner evidence')
  for s,(raw,nonce) in self.prior.items():
   need(self.tree.read(self.path+(s+'.request',),1024)[0]==raw and self.tree.read(self.path+(s+'.ack',),128)[0]==nonce.encode(),'prior runner request/ACK drift')
  if leaf not in names:
   need(allow_absent,'missing next runner request');return None
  raw,st=self.tree.read(self.path+(leaf,),1024);nonce=self.decode(stage,raw);epoch=st[5]/1e9
  need(self.started<=epoch<=time.time()+1 and time.time()-epoch<65,'actual fresh runner checkpoint')
  return raw,st,nonce,epoch
 def acknowledge(self,stage,request,guard):
  guard();need(self.inspect(stage)==request,'actual unchanged runner request')
  self.tree.exclusive(self.path+(stage+'.ack',),request[2].encode(),128,guard)
  need(self.tree.read(self.path+(stage+'.ack',),128)[0]==request[2].encode(),'actual ACK readback')
  self.prior[stage]=(request[0],request[2])
class Transaction:
 def __init__(self,native,test,deadline,token,prior,c):
  # Future actual lifecycle must supply its owned subprocess/test identity and
  # admitted prior ten ACKs. No mocks in entrypoint; tests isolate the methods.
  need(type(native) is n.Native and native.fresh and type(test) is __import__('subprocess').Popen and test.poll() is None,'actual owned native/test process required')
  self.native=native;self.test=test;self.deadline=deadline;self.c=c;self.token=token
  self.runner=Runner(native.runner,token,prior,c,native.since);self.control=('Documents','f04-late-'+token)
  self.base=None;self.process=None;self.arm_epoch=None;self.tamper_attempted=False;self.restored=False;self.events=[]
 @staticmethod
 def local(epoch,global_deadline,seconds):
  # Both elapsed monotonic budget and source mtime age; no deadline renewal.
  now=time.time();need(epoch<=now+1 and now-epoch<seconds,'actual checkpoint window expired')
  return min(global_deadline,time.monotonic()+max(0,seconds-max(0,now-epoch)))
 def guard(self,deadline):
  need(self.test.poll() is None and time.monotonic()<min(deadline,self.deadline),'owned test/deadline ended')
 def wait(self,stage):
  end=min(self.deadline,time.monotonic()+180)
  while time.monotonic()<end:
   self.guard(end);r=self.runner.inspect(stage,allow_absent=True)
   if r is not None:return r,self.local(r[3],end,65)
   time.sleep(.1)
  raise TimeoutError('missing actual runner checkpoint')
 def event(self,stage,state,**extra):
  self.events.append(dict(stage=stage,epoch=time.time(),state=evidence(state),**extra))
 def ack_runner(self,stage,r,end,state):
  def guard():
   self.guard(end);need(time.time()-r[3]<65 and snapshot(self.native.data,self.c)==state,'actual state/deadline changed before runner ACK')
  self.runner.acknowledge(stage,r,guard)
 def run(self):
  c=self.c;tree=self.native.data;a=COLLECTION+(c.KEYS[0][6:]+'.txt',)
  try:
   r,end=self.wait('healthy-baseline');self.native.bindings(end);s=snapshot(tree,c)
   need(tuple(s['originals'][k][0] for k in c.KEYS)==c.RAW,'actual baseline exact originals')
   self.base=s;self.ack_runner('healthy-baseline',r,end,s);self.event('healthy-baseline',s,runnerNonce=r[2])
   r,end=self.wait('arm-late-list');self.native.bindings(end);s=snapshot(tree,c);compare(self.base,s,c,False)
   need(s==self.base,'actual baseline leaf identity before arm')
   need(not tree.exists(self.control),'fresh app-local arm directory');tree.create_dir(self.control)
   tree.exclusive(self.control+('arm',),self.token.encode(),36,lambda:self.guard(end))
   # Timestamp before ACK: app cannot have opened armed list until runner ACK.
   self.arm_epoch=time.time();self.ack_runner('arm-late-list',r,end,s);self.event('arm-late-list',s,runnerNonce=r[2])
   limit=min(self.deadline,time.monotonic()+90)
   while time.monotonic()<limit:
    self.guard(limit);names=tree.names(self.control);need({'arm'}<=names<={'arm','request.json'},'unexpected pre-ACK app control')
    if 'request.json' in names:break
    time.sleep(.1)
   else:raise TimeoutError('missing actual late app request')
   req=tree.read(self.control+('request.json',),2048);when=req[1][5]/1e9
   need(self.arm_epoch<=when<=time.time()+1,'actual app callback before arm/future')
   end=self.local(when,limit,50);obj=c.parse(req[0],2048);pid=obj.get('pid') if type(obj) is dict else None
   # Independent kernel path/start proof before any original mutation.
   self.native.bindings(end);self.process=self.native.observe(pid,end)
   s=snapshot(tree,c);compare(self.base,s,c,False);need(s==self.base,'unchanged preimage')
   validated=c.request(req[0],self.token,pid,s['volumes'],{k:v[0] for k,v in s['originals'].items()},s['records'])
   def guard_pre():
    self.guard(end);need(time.time()-when<50,'actual callback wall deadline')
    need(tree.names(self.control)=={'arm','request.json'} and tree.read(self.control+('arm',),36)[0]==self.token.encode() and tree.read(self.control+('request.json',),2048)==req,'actual arm/callback drift')
    need(self.native.observe(pid,end)==self.process,'actual app process identity drift')
    need(snapshot(tree,c)==s,'actual original/state changed before mutation')
   guard_pre();self.tamper_attempted=True
   tree.replace(a,c.RAW[0],c.CHANGED,guard_pre)
   changed=snapshot(tree,c);compare(self.base,changed,c,True)
   ack=canonical(dict(schema=c.SCHEMA,nonce=self.token,stage=c.STAGE,changedSHA256=validated['changedSHA256']))
   def guard_post(tmp):
    self.guard(end);need(time.time()-when<50 and tree.names(self.control)=={'arm','request.json',tmp} and tree.read(self.control+('request.json',),2048)==req and tree.read(self.control+('arm',),36)[0]==self.token.encode(),'actual pre-ACK app callback identity')
    need(self.native.observe(pid,end)==self.process and snapshot(tree,c)==changed,'actual live changed state before ACK')
   tree.exclusive(self.control+('ack.json',),ack,1024,guard_with_temp=guard_post)
   self.event('app-late-ack',changed,requestSHA256=n.sha(req[0]),requestMtime=when,ackSHA256=n.sha(ack),pid=pid,processStart=list(self.process[1:]))
   r,end=self.wait('late-only-BC');self.native.bindings(end);s=snapshot(tree,c);compare(self.base,s,c,True)
   need(self.native.observe(pid,end)==self.process and tree.read(self.control+('request.json',),2048)==req and tree.read(self.control+('ack.json',),1024)[0]==ack,'actual late callback/ACK/process prefix')
   self.ack_runner('late-only-BC',r,end,s);self.event('late-only-BC',s,runnerNonce=r[2])
   r,end=self.wait('restore-A');self.native.bindings(end);s=snapshot(tree,c);compare(self.base,s,c,True)
   def guard_restore():
    self.guard(end);need(self.native.observe(pid,end)==self.process and snapshot(tree,c)==s and self.runner.inspect('restore-A')==r,'actual restore identity/state')
   tree.replace(a,c.CHANGED,c.RAW[0],guard_restore);self.restored=True
   restored=snapshot(tree,c);compare(self.base,restored,c,False)
   tree.remove_exact(self.control+('arm',),self.token.encode(),lambda:self.guard(end))
   self.ack_runner('restore-A',r,end,restored);self.event('restore-A',restored,runnerNonce=r[2])
   r,end=self.wait('restored-both');self.native.bindings(end);s=snapshot(tree,c);compare(self.base,s,c,False)
   need(tree.names(self.control)=={'request.json','ack.json'} and tree.read(self.control+('request.json',),2048)==req and tree.read(self.control+('ack.json',),1024)[0]==ack,'actual final callback prefix')
   self.ack_runner('restored-both',r,end,s);self.event('restored-both',s,runnerNonce=r[2])
   return dict(classification='actual-owned-source-transaction-only',actualUIAcceptance=False,actualNativeTest=False,events=self.events)
  except BaseException:
   # Rollback only known exact fixture bytes in the still verified dedicated
   # data container, even if test/process deadline expired. Never guess bytes.
   self.rollback(time.monotonic()+90);raise
 def rollback(self,end):
  if not self.tamper_attempted:return
  c=self.c;tree=self.native.data;a=COLLECTION+(c.KEYS[0][6:]+'.txt',)
  self.native.cleanup_binding(end);raw=tree.read(a,256)[0]
  need(raw in (c.RAW[0],c.CHANGED),'unexpected source; refuse rollback')
  if raw==c.CHANGED:tree.replace(a,c.CHANGED,c.RAW[0],lambda:self.native.cleanup_binding(end))
  need(tree.read(a,256)[0]==c.RAW[0],'restoration unconfirmed')
  self.restored=True

def cleanup_owned(lease,native=None,transaction=None):
 """Caller finally hook; separately report exact rollback and UUID deletion."""
 need(type(lease) is n.Lease and (native is None or native.lease is lease) and (transaction is None or transaction.native is native),'same actual owned cleanup identity')
 rollback='not-needed';cleanup=None
 try:
  if transaction is not None and transaction.tamper_attempted:
   try:transaction.rollback(time.monotonic()+90);rollback='original-restored'
   except Exception:rollback='restoration-unconfirmed'
 finally:
  try:
   if native is not None:native.close()
  finally:
   cleanup=lease.cleanup(time.monotonic()+180)
 return dict(rollback=rollback,cleanup=cleanup)
