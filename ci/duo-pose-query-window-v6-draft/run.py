"""Exact V5 Duo pose + one bounded read-only panel query within original ACK window."""
import argparse,hashlib,math,os,subprocess as sp,time,types
from pathlib import Path
OLD='ci/duo-pose-metal-prefix-v5-draft/run.py';OLD_SHA='f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86'
V5_SHA='a4d4016f5f08fa6c3fad3bdd561c127ee7e27e8503c32db6302c4d44cb1fe1d9'
FREEZE='68ea69846222a7edf5a37ee611438b54caa545ec';TREE='2b7d394ec6fe0976af4365b70fc7a6394f3a81b1'
ACT='207750b3958741bd0df1f4a4a2480ffc0af77223';ACT_TREE='01d95d29179ded9d04ba890a580d80e4eb63556d'
OLD_KIND='duo-native-pose-mapping-metal-prefix-v5'
KIND='duo-native-pose-mapping-query-window-v6'
CAP=40;FRESH=55
PHASES=('closed-before','opened','closed-after')
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,path,h):
 p=repo/path;b=p.read_bytes();need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(b)==h and b==git(repo,'show',ref+':'+path),'exact frozen source '+path);return b
def module(raw,path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def once(t,a,b):
 need(t.count(a)==1,'exact V5 transform anchor');return t.replace(a,b,1)
def finite(*values):return all(type(n) in (int,float) and math.isfinite(n) for n in values)
def query_budget(request,q0,deadline,mono):
 need(finite(request,q0,deadline,mono) and request<=q0,'invalid query clocks')
 budget=min(CAP,request+FRESH-q0,deadline-mono)
 need(budget>0,'request or global query deadline exhausted')
 return budget
def pose_query(v2,run,emit,label,args,request,q0,deadline):
 """Single exact read-only enum query. No retry or target substitution."""
 need(label in tuple('pose-'+x for x in PHASES) and type(args) is list and len(args)==5 and args[:3]==['xcrun','simctl','io'] and args[4]=='enumerate' and v2.identity(args[3]).upper()==args[3],'exact owned pose enumeration')
 timeout=query_budget(request,q0,deadline,time.monotonic())
 p=run(args,timeout=timeout,check=False,capture_output=True,text=True)
 a,b=v2.decode(p.stdout),v2.decode(p.stderr)
 emit({'label':label,'argv':args,'code':p.returncode,'stdout':a,'stderr':b})
 need(p.returncode==0,label+' failed')
 return a
def pose_window(request,settled,q0,q1,ack):
 need(finite(request,settled,q0,q1,ack) and request<=settled<=q0<=q1<=ack,'wrong request/query/ACK chronology')
 need(q1-q0<=CAP and ack-request<=FRESH,'pose query or ACK freshness exceeded')
def ack_fresh(test,request,ack,deadline):
 now=time.time()
 need(finite(now,request,ack,deadline) and test.poll() is None and ack<=now<=request+FRESH and time.monotonic()<=deadline,'stale pose ACK publication')
def derive(v5text):
 need(sha(v5text.encode())==V5_SHA,'exact V5 derived native')
 t=once(v5text,"'kind':'"+OLD_KIND+"'","'kind':'"+KIND+"'")
 old="                raw=cmd('pose-'+phase,SIM+['io',fresh,'enumerate'],20);q1=time.time();m=maps(raw,phase,rec)"
 new="                need(test.poll() is None,'native test exited before pose query')\n                raw=pose_query(v2,strict_inventory_run,emit,'pose-'+phase,SIM+['io',fresh,'enumerate'],r['requestEpoch'],q0,deadline);q1=time.time();m=maps(raw,phase,rec)"
 t=once(t,old,new)
 old="                acktime=time.time();need(q0<=q1<=acktime,'query clock order')"
 new=old+"\n                pose_window(r['requestEpoch'],times[-1],q0,q1,acktime);ack_fresh(test,r['requestEpoch'],acktime,deadline)"
 t=once(t,old,new)
 old="                need(not os.path.lexists(ack),'stale ACK');os.rename(temp,ack)"
 new="                need(not os.path.lexists(ack),'stale ACK');ack_fresh(test,r['requestEpoch'],acktime,deadline);os.rename(temp,ack);ack_fresh(test,r['requestEpoch'],acktime,deadline)"
 return once(t,old,new)
def previous(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for c,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  git(repo,'merge-base','--is-ancestor',c,ref);need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact V5 source/actual activation')
 folder=OLD.rsplit('/',1)[0];need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r',FREEZE,'--',folder),'exact V5 package tree')
 raw=exact(repo,ref,OLD,OLD_SHA);need(raw==git(repo,'show',FREEZE+':'+OLD),'exact immutable V5 adapter')
 v5=module(raw,repo/OLD,'query_window_v5_native');base=v5.adapter(repo)
 _,_,v3text=base.previous(repo);v5text=base.derive(v3text)
 return base,v5text
def load(repo):
 base,v5text=previous(repo);derive(v5text)
 original=base.derive;base.derive=lambda text:derive(original(text))
 m=base.load(Path(repo).resolve());m.__dict__.update(pose_query=pose_query,pose_window=pose_window,ack_fresh=ack_fresh);return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run'));a=p.parse_args();m=load(Path.cwd())
 if a.mode=='check':m.check()
 else:os.umask(0o077);raise SystemExit(m.run())
