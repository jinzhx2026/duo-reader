"""Exact V3 Duo pose source with conditional official Metal component before build."""
import argparse,hashlib,importlib.util,os,re,subprocess as sp,types
from pathlib import Path
OLD='ci/duo-pose-afterboot-retry-draft/run.py'
OLD_SHA='9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b'
V3_SHA='35b4274e40443958ecf66d0d79cdcb30f53f7f7f717f087dc7abd518907b497e'
FREEZE='9fa185f46f262776da22faec6cbe62d9a0375069';TREE='c43b62f38400ceef5674100239debd16bee65011'
ACT='d428928c758b8cdac95a9593de473a4637b30d48';ACT_TREE='556bba848003a2148abe34c97e4c059467c84035'
KIND='duo-native-pose-mapping-metal-toolchain-v4'
PROBE=['xcrun','--sdk','iphonesimulator','metal','--version']
INSTALL=['xcodebuild','-downloadComponent','MetalToolchain']
PROBE_TIMEOUT=45;INSTALL_TIMEOUT=540
MISSING="cannot execute tool 'metal' due to missing Metal Toolchain; use: xcodebuild -downloadComponent MetalToolchain"
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,path,h):
 p=repo/path;b=p.read_bytes()
 need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and b==git(repo,'show',ref+':'+path) and sha(b)==h,'exact frozen source '+path)
 return b
def module(raw,path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def once(text,a,b):
 need(text.count(a)==1,'exact V3 source transform anchor');return text.replace(a,b,1)
def metal_status(code,stdout,stderr):
 need(type(code) is int and type(stdout) is type(stderr) is str and max(len(stdout.encode()),len(stderr.encode()))<=1<<20,'invalid bounded Metal probe outcome')
 lines=[x.strip() for x in (stdout+'\n'+stderr).splitlines() if x.strip()]
 version=any(re.fullmatch(r'Apple (?:metal|LLVM) version [0-9][^\r\n]*',s,re.I) for s in lines)
 if code==0 and version and not any(MISSING in s for s in lines):return 'ready'
 if 1<=code<=255 and not version and len(lines)==1 and lines[0] in (MISSING,'error: '+MISSING,'xcrun: error: '+MISSING):return 'missing'
 return 'unknown'
def ensure_metal(v2,run,emit,report):
 """One exact missing-component install, never generic retry or build retry."""
 def call(label,args,timeout):
  p=run(args,timeout=timeout,check=False,capture_output=True,text=True)
  a,b=v2.decode(p.stdout),v2.decode(p.stderr)
  emit({'label':label,'argv':args,'code':p.returncode,'stdout':a,'stderr':b})
  return p.returncode,a,b
 report['metalInitialStatus']=metal_status(*call('metal-probe',PROBE,PROBE_TIMEOUT))
 if report['metalInitialStatus']=='ready':
  report['metalPostStatus']='not-needed';report['metalReady']=True;return
 need(report['metalInitialStatus']=='missing','Metal probe did not prove ready or exact missing component')
 report['metalInstallAttempted']=True
 code,_,_=call('metal-install',INSTALL,INSTALL_TIMEOUT);need(code==0,'official Metal component install failed')
 report['metalPostStatus']=metal_status(*call('metal-post-install',PROBE,PROBE_TIMEOUT))
 need(report['metalPostStatus']=='ready','Metal toolchain unavailable after bounded official download')
 report['metalReady']=True
def derive(v3text):
 need(sha(v3text.encode())==V3_SHA,'exact prior V3 derived native')
 text=once(v3text,"'kind':'duo-native-pose-mapping-afterboot-retry-v3'","'kind':'"+KIND+"','metalInitialStatus':'unknown','metalPostStatus':'unknown','metalReady':False,'metalInstallAttempted':False")
 line="            cmd('xcodegen',['xcodegen','generate'],60)"
 text=once(text,line,line+"\n            ensure_metal(v2,strict_inventory_run,emit,report)")
 return text
def previous(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for c,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  git(repo,'merge-base','--is-ancestor',c,ref);need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact V3 source/actual activation')
 raw=exact(repo,ref,OLD,OLD_SHA);need(raw==git(repo,'show',FREEZE+':'+OLD),'exact V3 frozen native adapter')
 old=module(raw,repo/OLD,'v3_metal_base');old.load(repo)
 v2raw=old.exact(repo,ref,old.OLD,old.OLD_SHA);v2=module(v2raw,repo/old.OLD,'v2_metal_base')
 base=old.exact(repo,ref,v2.OLD,v2.SHA);v3text=old.derive(v2.derive(base))
 return old,v2,v3text
def load(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 old,v2,v3text=previous(repo)
 text=derive(v3text)
 run=old.strict_bounded(old.exact(repo,ref,old.CLEAN,old.CLEAN_SHA))
 m=types.ModuleType('duo_pose_metal_toolchain');m.__file__=str(repo/v2.OLD);m.__dict__.update(ensure_runtime=v2.ensure_runtime,afterboot=old.afterboot,strict_inventory_run=run,ensure_metal=ensure_metal)
 exec(compile(text,m.__file__,'exec'),m.__dict__);m.ROOT=repo;return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run'));a=p.parse_args();m=load(Path.cwd())
 if a.mode=='check':m.check()
 else:os.umask(0o077);raise SystemExit(m.run())
