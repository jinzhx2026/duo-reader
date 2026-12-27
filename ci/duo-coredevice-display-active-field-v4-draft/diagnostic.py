"""Exact V3 + the newly observed uniform boolean display field, nothing else."""
import argparse,hashlib,os,re,subprocess as sp,types
from pathlib import Path
OLD='ci/duo-coredevice-display-boot-observation-v3-draft/diagnostic.py';OLD_SHA='42dc331a01af78900a00a0c89cf26f4ab651cad71072387339749e6f56aad28b'
V3_SHA='7dbcd1096eb0c3798d14ad66217ade3232fc4c1e21861cf1a4d31b8e716c7ad8'
FREEZE='8f822bbeee7e05464800a99f469db7e61012f62d';TREE='7f00f9c2bc7192d9fe11e690e56d152ec32c14b1'
ACT='40f45a0e73de5482d70a53951d4c908f8f7552bd';ACT_TREE='10db319f8e44b35c4ab5b14bb2b4d3f77cdb4238'
EVALUATOR='ci/duo-coredevice-display-bracketed-v2-draft/diagnostic.py';EVALUATOR_SHA='7b8c7443d7de52a9b8fa28236d2d946e6b5338c7dbc49725693271e3ffc8d77d'
DISPLAY_EVAL_SHA='092ef2bea8c59fb792943350ae05acb08031e9125a51b10b95077ebca351d884'
OLD_KIND='duo-coredevice-display-boot-observation-v3';KIND='duo-coredevice-display-active-field-v4'
OLD_NAME='DuoCoreDeviceDisplayBootObserved';NAME='DuoCoreDeviceDisplayActiveField'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V3/V2 evaluator transform anchor');return s.replace(a,b,1)
def derive(text):
 need(sha(text.encode())==V3_SHA,'exact immutable V3 native/receiver')
 # All actual command, timing, boot readiness, identity and cleanup code
 # remains identical. The sole evaluator difference is separately pinned.
 return once(once(text,"KIND='"+OLD_KIND+"'","KIND='"+KIND+"'"),"NAME='"+OLD_NAME+"'","NAME='"+NAME+"'")
def derive_display(text):
 need(sha(text.encode())==DISPLAY_EVAL_SHA,'exact reviewed V2 display evaluator')
 a="""  rows=result['displays'];need(type(rows) is list and len(rows)==2,'exact two observed integrated displays')
  panels={};ids=set();unique=set()
  for r in rows:
   fields(r,DISPLAY_KEYS);n=r['name'];need(type(n) is str and n in PANELS and n not in panels,'exact distinct actual LCD names')"""
 b="""  rows=result['displays'];need(type(rows) is list and len(rows)==2,'exact two observed integrated displays')
  # Two actual v6/699.4 responses differ only in uniform presence of
  # active. Never infer this field from primary/backlight or pose.
  active_keys=DISPLAY_KEYS|{'active'}
  legacy=all(type(r) is dict and set(r)==DISPLAY_KEYS for r in rows)
  active_variant=all(type(r) is dict and set(r)==active_keys and type(r['active']) is bool for r in rows)
  need(legacy or active_variant,'exact uniform observed display field schema')
  panels={};ids=set();unique=set()
  for r in rows:
   fields(r,active_keys if active_variant else DISPLAY_KEYS);n=r['name'];need(type(n) is str and n in PANELS and n not in panels,'exact distinct actual LCD names')"""
 s=once(text,a,b)
 a="   panels[n]=dict(name=n,displayId=d,uniqueIdSHA256=sha(u.encode()),nativeSize=size,bounds=bounds,physicalSize=physical,pointScale=r['pointScale'],primary=r['primary'],backlightState=r['backlightState'],currentOrientation=r['currentOrientation'],nativeOrientation=r['nativeOrientation'])"
 s=once(s,a,a+"\n   if active_variant:panels[n]['active']=r['active']")
 a="  return 'observed-v6-699.4-integrated-displays',dict(deviceSelfIdentifying=False,rawSHA256=row['json']['sha256'],backlightState=result['backlightState'],orientation=orient,panels=[panels[n] for n in ('LCD','LCD-1')],uniqueIdsDistinct=True)"
 b="  return ('observed-v6-699.4-integrated-displays-active-field' if active_variant else 'observed-v6-699.4-integrated-displays'),dict(deviceSelfIdentifying=False,rawSHA256=row['json']['sha256'],backlightState=result['backlightState'],orientation=orient,panels=[panels[n] for n in ('LCD','LCD-1')],uniqueIdsDistinct=True)"
 return once(s,a,b)
def previous(repo,ref):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out source')
 for c,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact source/actual V3 tree');git(repo,'merge-base','--is-ancestor',c,ref)
 folder=OLD.rsplit('/',1)[0];need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r',FREEZE,'--',folder),'exact immutable V3 package')
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+OLD)==git(repo,'show',FREEZE+':'+OLD) and sha(raw)==OLD_SHA,'exact V3 source')
 m=types.ModuleType('coredevice_active_v3');m.__file__=str(p);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 v2,text=m.previous(repo,ref);v3text=m.derive(text);need(sha(v3text.encode())==V3_SHA,'exact prior V3 derived text')
 p2=repo/EVALUATOR;raw2=p2.read_bytes();need(p2.resolve()==p2 and p2.is_file() and p2.stat().st_nlink==1 and raw2==git(repo,'show',ref+':'+EVALUATOR)==git(repo,'show',FREEZE+':'+EVALUATOR) and sha(raw2)==EVALUATOR_SHA and Path(v2.__file__).resolve()==p2,'exact reviewed V2 evaluator source')
 text2=raw2.decode();start=text2.index('def display_evidence(row):');end=text2.index('def timing_observation(row):',start);segment=text2[start:end]
 need(sha(segment.encode())==DISPLAY_EVAL_SHA,'exact evaluator segment')
 return m,v2,v3text,segment
def load(repo,ref):
 old,v2,text,segment=previous(repo,ref);derive(text);scope=types.ModuleType('coredevice_display_observed_active_field');scope.__dict__.update(v2.__dict__)
 exec(compile(derive_display(segment),str(Path(repo).resolve()/EVALUATOR),'exec'),scope.__dict__)
 base=old.derive;old.derive=lambda t:derive(base(t))
 m=old.load(Path(repo).resolve(),ref);m.__dict__['display_evidence']=scope.display_evidence;return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='check':m.modules(a.repo,a.ref);print('DUO_COREDEVICE_DISPLAY_ACTIVE_FIELD_V4_SOURCE_ONLY_OK')
 elif a.mode=='run':
  need(a.out is not None and os.environ.get('GITHUB_SHA')==a.ref and re.fullmatch('[1-9][0-9]*',os.environ.get('GITHUB_RUN_ID','')),'authorized exact native invocation required')
  m.run(a.repo,a.ref,a.out);raise SystemExit(2)
 else:print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
