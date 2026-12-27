"""Exact Duo pose source with one conditional, bounded official runtime provision."""
import argparse,hashlib,subprocess as sp,sys,types
from pathlib import Path
OLD='ci/duo-pose-mapping-preflight-draft/run.py';SHA='7cf468548018778010c8cb645c636b334645326093f36cd5e2722958ba47159c'
FREEZE='8023200435b7e842f48b01474d9af52dc5585b5c';TREE='7b3bf24b59898af80bcd48d7abbba7cc9781b6d1'
ACT='7fa3cc8999096c47b6a5f7b9b2cf65f7a4e1fc22';ACT_TREE='ea14127e39ec1069354ccd2d8b19e0baa0614029'
RT='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
LIST=['xcrun','simctl','list','runtimes','-j']
INSTALL=['xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3']
TIMEOUT=540
KIND='duo-native-pose-mapping-runtime-install-v2'
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def runtime_state(obj):
 """Complete runtime list: only known absent/unavailable exact runtime admits one install."""
 need(type(obj) is dict and type(obj.get('runtimes')) is list,'invalid runtime inventory')
 seen=set();hit=None
 for row in obj['runtimes']:
  need(type(row) is dict and type(row.get('identifier')) is str and row['identifier'] not in seen,'ambiguous runtime inventory')
  seen.add(row['identifier'])
  if row['identifier']==RT:hit=row
 if hit is None:return 'missing'
 need(hit.get('version')=='27.3' and hit.get('buildversion')=='24C64' and type(hit.get('isAvailable')) is bool,'contradictory exact runtime identity')
 return 'ready' if hit['isAvailable'] else 'unavailable'
def ensure_runtime(cmd,jsoncmd,report):
 report['runtimeInitialStatus']=runtime_state(jsoncmd('runtimes',LIST,45))
 if report['runtimeInitialStatus']=='ready':
  report['runtimePostStatus']='not-needed';report['runtimeReady']=True;return
 report['runtimeInstallAttempted']=True
 cmd('runtime-install',INSTALL,TIMEOUT)
 report['runtimePostStatus']=runtime_state(jsoncmd('runtimes-post-install',LIST,45))
 need(report['runtimePostStatus']=='ready','exact native runtime unavailable after bounded official download')
 report['runtimeReady']=True
def once(text,a,b):need(text.count(a)==1,'exact source transform anchor');return text.replace(a,b,1)
def derive(raw):
 need(sha(raw)==SHA,'exact old native source')
 text=raw.decode()
 text=once(text,"'kind':'duo-native-pose-mapping-preflight-v1'","'kind':'"+KIND+"','runtimeInitialStatus':'unknown','runtimePostStatus':'unknown','runtimeReady':False,'runtimeInstallAttempted':False")
 start="""            runtime=jsoncmd('runtimes',SIM+['list','runtimes','-j'],45)['runtimes']
            hits=[r for r in runtime if r.get('identifier')==RT];need(len(hits)==1 and hits[0].get('isAvailable') is True and hits[0].get('version')=='27.3' and hits[0].get('buildversion')=='24C64','native runtime unavailable')"""
 text=once(text,start,"            ensure_runtime(cmd,jsoncmd,report)")
 return text
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def load(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for commit,tree in ((FREEZE,TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',commit+'^{tree}').decode().strip()==tree,'official exact source/actual provenance');git(repo,'merge-base','--is-ancestor',commit,ref)
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+OLD)==git(repo,'show',FREEZE+':'+OLD),'exact tracked old source')
 m=types.ModuleType('duo_pose_runtime_install');m.__file__=str(p);m.__dict__['ensure_runtime']=ensure_runtime
 exec(compile(derive(raw),str(p),'exec'),m.__dict__);m.ROOT=repo
 return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run'));a=p.parse_args();m=load(Path.cwd())
 if a.mode=='check':m.check()
 else:
  import os
  os.umask(0o077);raise SystemExit(m.run())
