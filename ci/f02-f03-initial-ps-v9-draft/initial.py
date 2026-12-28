"""Single initial owned app process inventory retry after confirmed reap."""
import ast,hashlib,subprocess as sp,uuid
from pathlib import Path
ACTUAL='c1e8a01c116a99a6ca95cdcc941524251dc748cc'
COLLECT='ci/exact-uuid-cleanup-v2-draft/cleanup.py';COLLECT_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
BRIDGE='ci/f02-f03-files-migration-native-draft/bridge.py';BRIDGE_SHA='1a38764de67c8ad70b96013f34e9c8f881bfd9863a3cc7c451a5f1f613bf494d'
PS=['/bin/ps','-ww','-axo','pid=,comm='];KW=dict(timeout=5,check=False,capture_output=True,text=False)
class ReapUnconfirmed(RuntimeError):pass
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def exact(repo,path,digest):
 p=repo/path;raw=p.read_bytes()
 def git(*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=60)
 git('merge-base','--is-ancestor',ACTUAL,'HEAD')
 need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==digest and raw==git('show',ACTUAL+':'+path)==git('show','HEAD:'+path),'exact prior process source')
 return raw
def strict_source(raw):
 need(sha(raw)==COLLECT_SHA,'exact reviewed collector')
 tree=ast.parse(raw);node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='bounded_run')
 source=ast.get_source_segment(raw.decode(),node)
 anchor='except subprocess.TimeoutExpired:pass'
 need(source.count(anchor)==1,'exact original wait/reap catch')
 changed=source.replace(anchor,'except subprocess.TimeoutExpired:raise ReapUnconfirmed("owned initial ps reap unconfirmed")')
 need(changed.replace('except subprocess.TimeoutExpired:raise ReapUnconfirmed("owned initial ps reap unconfirmed")',anchor)==source,'exact collector change')
 return changed
def strict_runner(repo,collector):
 raw=exact(repo,COLLECT,COLLECT_SHA);path=repo/COLLECT
 need(Path(collector.__file__).resolve()==path and collector.bounded_run.__code__.co_filename==str(path) and collector.bounded_run.__name__=='bounded_run','exact original collector method')
 env=dict(collector.__dict__,ReapUnconfirmed=ReapUnconfirmed)
 exec(compile(strict_source(raw),str(path),'exec'),env)
 return env['bounded_run']
def owner(h,native,exe):
 root=native.root;lease=native.lease
 uid=lease.udid
 need(type(uid) is str and str(uuid.UUID(uid)).upper()==uid and lease.issued is True and isinstance(root,Path) and root.is_absolute() and root.resolve()==root and root.is_dir() and root.parts[-2:]==(uid,'data'),'exact initial owned root')
 need(str(exe)==h.target_executable(root,exe) and Path(exe).resolve()==exe and Path(exe).is_file(),'exact initial owned app executable')
 native.host.confined(exe,root)
 r=root.stat();x=Path(exe).stat()
 return root,(r.st_dev,r.st_ino),(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns)
def probe(h,native,exe,strict):
 collector=native.lease.v;old=collector.bounded_run;root=owner(h,native,exe)
 def exact_ps(args,*a,**kw):
  need(args==PS and not a and kw==KW,'only exact original initial ps command')
  return strict(args,*a,**kw)
 collector.bounded_run=exact_ps
 try:
  try:return h.process(native,exe)
  except sp.TimeoutExpired as e:
   # The derived exact collector has either already observed poll/reap
   # or confirmed wait after kill; ReapUnconfirmed never enters this catch.
   need(e.cmd==PS and e.timeout==5,'only exact observed initial timeout')
   need(owner(h,native,exe)==root,'unchanged initial owned identity')
   return h.process(native,exe) # one identical retry; no retry of this call
 finally:collector.bounded_run=old
def initial_inventory(repo,h,native,exe):
 repo=Path(repo).resolve();exact(repo,BRIDGE,BRIDGE_SHA)
 need(Path(h.__file__).resolve()==repo/BRIDGE and h.PS==PS and h.process.__code__.co_filename==str(repo/BRIDGE),'exact original process gate')
 return probe(h,native,exe,strict_runner(repo,native.lease.v))
