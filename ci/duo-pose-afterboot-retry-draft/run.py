"""Exact v2 pose with a single confirmed-timeout retry of after-boot inventory."""
import argparse,hashlib,importlib.util,os,re,subprocess as sp,types
from pathlib import Path
OLD='ci/duo-pose-runtime-install-draft/run.py';OLD_SHA='d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649'
V2_SHA='dbe2897ff4647f0f073965955b37e11ca9c53f50654d98784dd1438b76fd6d45'
CLEAN='ci/exact-uuid-cleanup-v2-draft/cleanup.py';CLEAN_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
FREEZE='a6351de1e69a93fae2b8ef6fded8af04e3927257';TREE='a7709e73cd6e0f9d279a5c4c1462f043480f76f3'
ACT='7d5962d20e9ff3260c387a16245b8f71bd44d2b0';ACT_TREE='7392b4e8f3d6cc57d2e4dad363722e367f3c2fd2'
KIND='duo-native-pose-mapping-afterboot-retry-v3'
LIST=['xcrun','simctl','list','devices','-j'];FIRST=45;RETRY=120
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,path,h):
 p=repo/path;b=p.read_bytes();need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(b)==h and b==git(repo,'show',ref+':'+path),'exact reviewed source '+path);return b
def once(text,a,b):need(text.count(a)==1,'exact source transform anchor');return text.replace(a,b,1)
def strict_bounded(raw):
 """Same old V2 bounded collector, except unconfirmed direct child exit raises a non-timeout."""
 need(sha(raw)==CLEAN_SHA,'exact bounded collector')
 text=raw.decode();start=text.index('def bounded_run(');end=text.index('\ndef decode(',start)
 body=text[start:end]
 old="""    finally:
        if proc.poll() is None:
            try:proc.kill() # only owned command, no shared CoreSimulator service
            except ProcessLookupError:pass
            try:proc.wait(timeout=2)
            except subprocess.TimeoutExpired:pass
        proc.stdout.close();proc.stderr.close()
"""
 new="""    except subprocess.TimeoutExpired as exc:
        raise subprocess.TimeoutExpired(args,timeout) from exc
    finally:
        try:
            if proc.poll() is None:
                try:proc.kill() # only owned command, no shared CoreSimulator service
                except ProcessLookupError:pass
                try:proc.wait(timeout=2)
                except subprocess.TimeoutExpired as exc:raise RuntimeError('owned inventory child exit unconfirmed') from exc
            if proc.poll() is None:raise RuntimeError('owned inventory child exit unconfirmed')
        finally:
            proc.stdout.close();proc.stderr.close()
"""
 body=once(body,old,new);m=types.ModuleType('strict_owned_inventory_command')
 exec(compile(text[:start]+body,'exact-owned-inventory-collector','exec'),m.__dict__);return m.bounded_run
def timeout_row(attempt,timeout):return dict(attempt=attempt,argv=list(LIST),timeoutSeconds=timeout,ownedChildExitConfirmed=True,scope='complete-unfiltered-inventory')
def afterboot(v2,run,emit,report):
 """Only one retry on TimeoutExpired from the strict owned-child collector."""
 for attempt,timeout in ((1,FIRST),(2,RETRY)):
  report['afterBootInventoryAttempts']=attempt
  if attempt==2:report['afterBootInventoryRetryAttempted']=True
  try:result=run(LIST,timeout=timeout,check=False,capture_output=True,text=True)
  except sp.TimeoutExpired as exc:
   need(exc.cmd==LIST and exc.timeout==timeout,'unexpected timeout scope')
   row=timeout_row(attempt,timeout);report['afterBootInventoryTimeouts'].append(row);emit({'inventoryTimeout':row})
   if attempt==1:continue
   raise
  a,b=v2.decode(result.stdout),v2.decode(result.stderr)
  emit({'label':'after-boot','argv':LIST,'code':result.returncode,'stdout':a,'stderr':b})
  need(result.returncode==0,'after-boot failed')
  return a
 raise RuntimeError('unreachable bounded inventory attempt')
def derive(v2text):
 need(sha(v2text.encode())==V2_SHA,'exact old v2 derived native')
 text=once(v2text,"'kind':'duo-native-pose-mapping-runtime-install-v2'","'kind':'"+KIND+"','afterBootInventoryAttempts':0,'afterBootInventoryRetryAttempted':False,'afterBootInventoryTimeouts':[],'afterBootInventoryReady':False")
 text=once(text,"after=inventory(cmd('after-boot',SIM+['list','devices','-j'],45),v2);runtime,row=after[uid]","after=inventory(afterboot(v2,strict_inventory_run,emit,report),v2);runtime,row=after[uid]")
 anchor="            need(runtime==RT and row.get('name')==NAME and row.get('isAvailable') is True and row.get('state')=='Booted' and row.get('deviceTypeIdentifier')==KIND,'fresh boot identity mismatch')"
 text=once(text,anchor,anchor+"\n            report['afterBootInventoryReady']=True")
 return text
def load(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for c,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact v2 source/actual activation');git(repo,'merge-base','--is-ancestor',c,ref)
 raw=exact(repo,ref,OLD,OLD_SHA);need(raw==git(repo,'show',FREEZE+':'+OLD),'exact frozen v2 source')
 m=types.ModuleType('runtime_v2_adapter');m.__file__=str(repo/OLD);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 m.load(repo) # provenance check only, no native tools
 old=exact(repo,ref,m.OLD,m.SHA);v2=m.derive(old);text=derive(v2)
 run=strict_bounded(exact(repo,ref,CLEAN,CLEAN_SHA))
 new=types.ModuleType('duo_pose_afterboot_retry');new.__file__=str(repo/m.OLD);new.__dict__.update(ensure_runtime=m.ensure_runtime,afterboot=afterboot,strict_inventory_run=run)
 exec(compile(text,new.__file__,'exec'),new.__dict__);new.ROOT=repo
 return new
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run'));a=p.parse_args();m=load(Path.cwd())
 if a.mode=='check':m.check()
 else:os.umask(0o077);raise SystemExit(m.run())
