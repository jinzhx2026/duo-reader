"""Authenticated old V5 replay plus distinct V6 failure-only validation."""
import argparse,json,sys,types,uuid
from pathlib import Path
import bind
def additional(report,loc):
 bind.need(report.get('runnerFailureOriginVersion')==bind.VERSION,'exact V6 origin marker')
 bind.need('failureOrigin' not in report)
 if 'phases' not in report:
  bind.need('setupLedger' not in report and report.get('blocker')=='UnexpectedInvocationExit' and report.get('diagnosticCompleted') is False)
 phases=report.get('phases',[]);bind.need(type(phases) is list and len(phases)<=2)
 names=[p.get('phase') for p in phases];bind.need(names==['legacy','candidate'][:len(names)])
 out=[]
 for p in phases:
  bind.need(type(p) is dict and type(p.get('complete')) is bool)
  device=report['device'];root=Path(report['deviceRoot'])
  bind.need(str(uuid.UUID(device)).upper()==device and root.is_absolute() and '..' not in root.parts and root.parts[-2:]==(device,'data'))
  x=loc.validate(p,device,root)
  if x is not None:
   bind.need(report.get('diagnosticCompleted') is False and p is phases[-1])
   out.append(dict(phase=p['phase'],exception=x['exception'],popenReturned=x['popenReturned'],frames=x['frames'],queryCount=x['queryCount'],queryResults=[dict(kind=r['argv'][-1],rc=r.get('rc'),error=r.get('error'),errorCode=r.get('errorCode'),ownedPathObserved=r.get('ownedPath') is not None) for r in x['lastQueries']]))
 return out
def parse(raw,run,commit,repo,mods=None,loc=None):
 if mods is None:mods,loc=bind.load(repo)
 old=mods['receipt'];result=old.parse(raw,run,commit,repo)
 report=mods['support'].modules(repo)[1].obj(raw)
 extra=additional(report,loc)
 return {**result,'failureLocalization':extra}
def verify(zip_path,zip_sha,cipher_sha,run,commit,repo,identity,age):
 repo=Path(repo).resolve();bind.tracked(repo,commit);mods,loc=bind.load(repo);old=mods['receipt']
 # Original verify checks exact V5 module files and privately authenticates bytes.
 # Its only changed global is parse, and its module self-reference is pinned.
 name='f02_v6_exact_v5_receiver';prior=sys.modules.get(name);sys.modules[name]=old
 try:
  env=dict(old.__dict__,__name__=name,parse=lambda raw,r,c,p:parse(raw,r,c,p,mods,loc))
  fn=types.FunctionType(old.verify.__code__,env,old.verify.__name__,old.verify.__defaults__,old.verify.__closure__)
  return fn(zip_path,zip_sha,cipher_sha,run,commit,repo,identity,age)
 finally:
  if prior is None:sys.modules.pop(name,None)
  else:sys.modules[name]=prior
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('zip',type=Path);a.add_argument('--zip-sha',required=True);a.add_argument('--cipher-sha',required=True);a.add_argument('--run',required=True);a.add_argument('--commit',required=True);a.add_argument('--repo',type=Path,required=True);a.add_argument('--identity',type=Path,required=True);a.add_argument('--age',required=True);v=a.parse_args()
 try:print(json.dumps(verify(v.zip,v.zip_sha,v.cipher_sha,v.run,v.commit,v.repo,v.identity,v.age),sort_keys=True,separators=(',',':')))
 except Exception:print('F02 F03 PRIVATE MIGRATION V6 RECEIPT REJECTED');raise SystemExit(1)
