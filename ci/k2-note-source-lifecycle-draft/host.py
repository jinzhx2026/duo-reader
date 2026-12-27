"""Actual owned native stage capture; no product data other than known leaf."""
import datetime as dt,os,subprocess as sp,tempfile,time
from pathlib import Path
import support as s,mutation
PREFIX='k2-note-source-';SUBSYSTEM='com.jin.k2note.probe'
def callbacks(h,raw,paths,since):
 rows=h.obj(raw);h.need(type(rows) is list and len(rows)<=3,'bounded actual callback array');out=[]
 for rr in rows:
  msg=rr.get('eventMessage','').split('|');path=rr.get('processImagePath')
  h.need(len(msg)==4 and msg[0]=='K2NOTE' and path in paths,'actual owned callback process image')
  t=dt.datetime.fromisoformat(rr['timestamp']).timestamp();h.need(t>=since,'actual callback chronology')
  out.append(dict(bundle=paths[path],event=msg[1],file=msg[2],digest=msg[3],time=t))
 return out
class Host:
 def __init__(self,mods,native,container,exe,paths,test,deadline):
  self.mods=mods;self.c=mods[1];self.h=mods[3];self.n=native;self.container=container;self.exe=exe;self.paths=paths;self.test=test;self.deadline=deadline;self.rows=[];self.prior={};self.nonces=set();self.folder=None;self.runner=None;self.pid=None;self.baseline=None
 def guard(self):
  s.need(self.test.poll() is None and time.monotonic()<self.deadline,'actual test alive/deadline')
  self.n.refresh();s.need(self.n.app(s.BUNDLE,'app')==self.exe and self.n.app(s.BUNDLE,'data')==self.container,'same actual owned app')
  runner=self.n.runner();s.need(self.runner in (None,runner),'same actual runner container');self.runner=runner
  return runner
 def state(self):
  return self.n.state(self.container,self.exe,False)
 def proc(self):
  r=self.h.process(self.n,self.exe);return r,self.h.process_ids(r,self.n.root,self.exe)
 def callback_raw(self):
  t=dt.datetime.fromtimestamp(self.n.since-1).strftime('%Y-%m-%d %H:%M:%S')
  return self.n.command('spawn',self.n.lease.udid,'log','show','--style','json','--start',t,'--predicate','subsystem == "'+SUBSYSTEM+'" AND category == "callback"').encode()
 def inspect(self,stage):
  if self.runner is None:
   s.need(self.test.poll() is None and time.monotonic()<self.deadline,'actual test alive/deadline')
   self.n.refresh()
   apps=self.n.lease.cmd('listapps',self.n.lease.udid)
   if s.RUNNER not in apps:return None
  runner=self.guard();docs=runner/'Documents';self.n.host.confined(docs,runner)
  folders=list(docs.glob(PREFIX+'*'));s.need(len(folders)<=1,'exact unique runner directory')
  if not folders:return None
  folder=folders[0];self.n.host.confined(folder,runner);self.h.uid(folder.name.removeprefix(PREFIX));s.need(folder.is_dir() and self.folder in (None,folder),'actual runner directory drift');self.folder=folder
  path=folder/(stage+'.request');expected={n+x for n in self.prior for x in ('.request','.ack')};names={p.name for p in folder.iterdir()}
  s.need(expected<=names<=expected|{path.name},'exact actual request/ACK inventory')
  for n,(raw,nonce) in self.prior.items():
   s.need(self.n.host.safe(folder/(n+'.request'),1024,folder)==raw and self.n.host.safe(folder/(n+'.ack'),128,folder)==nonce.encode(),'actual prior request/ACK drift')
  if path.name not in names:return None
  raw=self.n.host.safe(path,1024,folder);r=self.h.obj(raw)
  s.need(set(r)=={'name','nonce','time'} and r['name']==stage and type(r['time']) is str,'exact actual request')
  nonce=self.h.uid(r['nonce']);t=self.h.num(float(r['time']));mtime=path.stat().st_mtime
  s.need(nonce not in self.nonces and self.n.since<=t<=time.time()+2 and time.time()-t<=75 and abs(mtime-t)<=5,'fresh real nonce/clock')
  return path,raw,nonce,t,mtime
 def capture(self,stage,req):
  path,raw,nonce,t,mtime=req;self.guard();p0,ids=self.proc();export=stage=='export-confirmed'
  s.need(ids==[] if export else len(ids)==1 and self.pid in (None,ids[0]),'same real live app process')
  if ids:self.pid=ids[0]
  before=None if export else self.state();time.sleep(.2);s.need(before==(None if export else self.state()),'stable real before data')
  rawcb=self.callback_raw();observed=callbacks(self.h,rawcb,self.paths,self.n.since);n=2 if export else 3
  s.need(len(observed)==n and (not self.rows or observed[:len(self.rows[-1]['normalizedCallbacks'])]==self.rows[-1]['normalizedCallbacks']),'actual cumulative callback prefix')
  for e,want in zip(observed,self.c.CALLBACKS[:n]):
   s.need((e['bundle'],e['event'],e['file'],e['digest'])==want and self.n.since<=e['time']<=t+2,'actual callback identity/clock')
  if stage=='import-returned':self.c.snapshot(before,self.c.TXT,import_only=True)
  elif stage in self.c.EXPECTED:
   f=self.c.snapshot(before,self.c.EXPECTED[stage],self.baseline)
   if self.baseline is None:self.baseline=f
  elif stage in self.c.MUTATIONS:
   old,new=self.c.MUTATIONS[stage];s.need(self.baseline is not None,'verified note before fault');self.c.snapshot(before,old,self.baseline)
   def guard():
    s.need(self.inspect(stage)==req and self.state()==before and self.proc()[1]==ids,'actual request/container/process/baseline before known leaf mutation')
   mutation.perform(self.container,self.c,stage,old,guard)
  else:s.need(export,'unknown stage')
  after=None if export else self.state();time.sleep(.2);s.need(after==(None if export else self.state()),'stable real after data')
  if stage in self.c.MUTATIONS:self.c.snapshot(after,self.c.MUTATIONS[stage][1],self.baseline)
  else:s.need(before==after,'nonmutation checkpoint did not change state')
  p1,ids1=self.proc();s.need(ids1==ids and self.inspect(stage)==req and (None if export else self.state())==after,'actual state and process before ACK')
  again=self.callback_raw();s.need(callbacks(self.h,again,self.paths,self.n.since)==observed,'actual callback drift before ACK')
  p2,ids2=self.proc();s.need(ids==ids2 and time.time()-t<85,'actual process/cutoff')
  metadata=self.n.host.safe(self.container/'.com.apple.mobile_container_manager.metadata.plist',1<<20,self.container)
  ack=path.with_suffix('.ack');self.n.host.confined(ack,path.parent);fd,tmp=tempfile.mkstemp(prefix='.ack-',dir=path.parent)
  try:
   with os.fdopen(fd,'wb') as f:f.write(nonce.encode());f.flush();os.fsync(f.fileno())
   os.link(tmp,ack,follow_symlinks=False)
  finally:os.unlink(tmp)
  receipt=self.n.host.safe(ack,128,path.parent);s.need(receipt==nonce.encode(),'actual exclusive ACK')
  self.rows.append(dict(stage=stage,device=self.n.lease.udid,appContainer=str(self.container),appExecutable=str(self.exe),appBinarySHA256=self.n.binaries[s.BUNDLE],appDataMetadata=self.h.blob(metadata),runnerBinarySHA256=self.n.binaries[s.RUNNER],runnerPluginSHA256=self.n.plugin,directory=path.parent.name,runnerContainer=self.runner.name,request=self.h.blob(raw),mtime=mtime,ack=self.h.blob(receipt),ackAt=time.time(),processBefore=p0,processAfter=p1,processFinal=p2,before=None if before is None else self.h.encode_state(before),after=None if after is None else self.h.encode_state(after),callbacks=self.h.blob(again),normalizedCallbacks=observed))
  self.prior[stage]=(raw,nonce);self.nonces.add(nonce)
 def run(self):
  for stage in self.c.STAGES:
   limit=min(time.monotonic()+300,self.deadline)
   while time.monotonic()<limit:
    try:req=self.inspect(stage)
    except (FileNotFoundError,sp.CalledProcessError):
     if self.folder is not None:raise
     req=None
    if req is not None:break
    time.sleep(.25)
   else:raise TimeoutError('actual stage request not observed')
   self.capture(stage,req)
  return self.rows
