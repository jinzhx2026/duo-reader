"""Dormant full renamed public DOCX source typecheck after exact same-host import-path proof."""
import argparse,hashlib,json,math,subprocess as sp,tempfile,time,types
from pathlib import Path
ACT='b88a75205f0b3428f4be8b347888adf50d58574e';ACT_TREE='290c43575326e13567dfbc7e2cedb44049a98638';PARENT='5d5f349fd361111dc54e97bf979dc102f73f5a31'
WORKFLOW='.github/workflows/duo-docx-xctest-searchpath-v1.yml';WF_SHA='107c975948973369ec7239dbffe4712ad05d4de381bfe3e5f9eaa6a8ecb2737c'
SOURCE='ci/docx-xctest-searchpath-draft/probe.py';SOURCE_REF='2093ce7d49fa96cd19a998ffdcbfea2fc61714cc';SOURCE_TREE='8bbe2c8a0aff410b76b4abde095ebc9c1e55ebcb';SOURCE_SHA='c2421d5386e973ebe58d0829f68d542cf25e77231e61685d74d2afb57e30ee5a'
DOC='d2a76b186016f0bd32ede5d92fe9a742e3167901';DOC_TREE='5f2b886a726b5ff6b5bd31e9bf916d2b65750a73';NOTE='docs/testing/DUO_273_PARALLEL_CHECKPOINT_20261228_1235.md';NOTE_SHA='d35d8edf3b79981b38ad0a23b6ed9fdb50a51b9f69bccffde82745e79d48d76e'
OLD_SHA='e39982fb4b8e7dee3f06fc69df601c95a07c9b9cd1e2d6082c2c06b63d22e96f';BODY_SHA='419fe20bf1651dc3f2d8ff022109ba6f9f516a1b41c9c73a6534078376ac79d1'
PRIOR_CAPS=(30,45,45,45,45);FULL_CAP=75;CHILD_EXIT_RESERVE=2;TERMINAL_RESERVE=30
PRIOR_BOUND=sum(PRIOR_CAPS)+len(PRIOR_CAPS)*CHILD_EXIT_RESERVE
FULL_BOUND=FULL_CAP+CHILD_EXIT_RESERVE
REQUIRED=PRIOR_BOUND+FULL_BOUND+TERMINAL_RESERVE  # 327s before same-host compiler/setting admission
REASONS=('initial-budget-blocked','prior-budget-blocked','minimum-or-micro-blocked','full-budget-blocked','physical-recheck-blocked')
FULL='renamed-driver-with-verified-include'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,stderr=sp.DEVNULL)
def preflight(repo):
 repo=Path(repo).resolve()
 for ref in (ACT,PARENT,SOURCE_REF,DOC):git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==ACT_TREE and git(repo,'show','-s','--format=%P',ACT).decode().strip()==PARENT and git(repo,'diff-tree','--no-commit-id','--name-status','-r',ACT).decode().strip()=='A\t'+WORKFLOW,'exact actual search-path one-file activation')
 wf=git(repo,'show',ACT+':'+WORKFLOW);need(sha(wf)==WF_SHA and wf==git(repo,'show','HEAD:'+WORKFLOW),'unchanged exact actual search-path workflow')
 note=git(repo,'show',DOC+':'+NOTE);need(git(repo,'rev-parse',DOC+'^{tree}').decode().strip()==DOC_TREE and sha(note)==NOTE_SHA and b'52236473877' in note and b'reported=1' in note and b'compatible=1' in note,'exact owner actual search-path terminal evidence')
 p=repo/SOURCE;raw=p.read_bytes();need(git(repo,'rev-parse',SOURCE_REF+'^{tree}').decode().strip()==SOURCE_TREE and p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(raw)==SOURCE_SHA and raw==git(repo,'show',SOURCE_REF+':'+SOURCE)==git(repo,'show','HEAD:'+SOURCE),'exact prior effective search-path source')
 search=types.ModuleType('docx_full_exact_searchpath');search.__file__=str(p);exec(compile(raw,str(p),'exec'),search.__dict__)
 assertions,lines,old,micro,runner=search.preflight(repo)
 prior_sources,_=old.preflight(repo);history,body=prior_sources[3:5];lines.body_check(history,body)
 need(sha(history)==OLD_SHA and sha(body)==BODY_SHA and len(body.splitlines())==368,'exact only renamed full public test')
 need(old.TIMEOUTS[4]==FULL_CAP and tuple(search.CAPS)+(search.SETTINGS_CAP,search.ASSERTION_CAP)==PRIOR_CAPS,'unchanged original full/conditional admission caps')
 return search,assertions,lines,old,micro,body,runner
def blocked(reason):
 need(reason in REASONS,'fixed reason');return dict(status='not-run',reason=reason)
def run(search,assertions,lines,old,micro,body,runner,sdk,frameworks,root,deadline,now=time.monotonic):
 root=Path(root).resolve();need(root.is_dir() and not any(root.iterdir()) and sha(body)==BODY_SHA and len(body.splitlines())==368,'fresh retained exact renamed test only')
 need(type(deadline) in (int,float) and math.isfinite(deadline) and deadline-now()<=720,'required remaining whole-job deadline')
 if deadline-now()<REQUIRED:return [],None,blocked('initial-budget-blocked')
 prior_root=root/'same-host';prior_root.mkdir(mode=0o700);captured=[];old_discover=search.discover;prior_budget=False
 def discover(raw,sdk_arg,fw_arg):
  result,path=old_discover(raw,sdk_arg,fw_arg)
  if path is not None:
   need(len(captured)==0 and result['status']=='unique-compatible-xctest-module','one actual settings discovery')
   captured.append((raw,path,result))
  return result,path
 def prior_runner(argv,*,timeout,**kw):
  nonlocal prior_budget
  need(timeout in PRIOR_CAPS,'exact prior command cap')
  if deadline-now()<timeout+CHILD_EXIT_RESERVE+FULL_BOUND+TERMINAL_RESERVE:
   prior_budget=True;raise RuntimeError('fixed reserve blocked before command')
  return runner(argv,timeout=timeout,**kw)
 search.discover=discover
 try:rows,discovery=search.run(assertions,lines,old,micro,prior_runner,sdk,frameworks,prior_root)
 finally:search.discover=old_discover
 ready=search.validate(assertions,lines,old,rows,discovery)
 if prior_budget:return rows,discovery,blocked('prior-budget-blocked')
 if not ready:return rows,discovery,blocked('minimum-or-micro-blocked')
 need(len(captured)==1 and captured[0][2]==discovery and discovery['compatible']==1,'same-host prior assertion path proved')
 # Repeat physical/canonical validation on unchanged actual settings bytes;
 # no second settings command and no printed path.
 raw,path,observed=captured[0];new_observed,new_path=old_discover(raw,sdk,frameworks)
 if new_observed!=observed or new_path!=path:return rows,discovery,blocked('physical-recheck-blocked')
 if deadline-now()<FULL_BOUND+TERMINAL_RESERVE:return rows,discovery,blocked('full-budget-blocked')
 layer=root/'renamed';layer.mkdir(mode=0o700);cache=layer/'modcache';cache.mkdir(mode=0o700)
 p=layer/'DOCXFormalBaselineRestoreTests.swift'
 with p.open('xb') as f:f.write(body)
 argv=old.FLAGS+['-sdk',sdk,'-F',frameworks,'-I',str(path),'-module-cache-path',str(cache),'-typecheck',str(p)]
 category,result=search.typed(old,runner,argv,p,FULL_CAP);need(category in old.CATEGORIES and p.read_bytes()==body,'exact renamed source and fixed category')
 full=dict(status='attempted',phase=FULL,category=category)
 if result is not None:
  try:
   summary=lines.validate_summary(lines.summary(result,p,body))
   need(category!='source-diagnostic' or summary['sourceErrors']>0,'actual body source error lines')
   need(category!='pass' or summary['sourceErrors']==summary['externalErrorHeaders']==0,'contradictory pass evidence')
   full['localization']=dict(status='localized',summary=summary)
  except ValueError:full['localization']=dict(status='bounded-summary-rejected')
 return rows,discovery,full
def validate(search,assertions,lines,old,rows,discovery,full):
 need(type(full) is dict and full.get('status') in ('not-run','attempted'),'fixed full typecheck status')
 if not rows:
  need(discovery is None and full==blocked('initial-budget-blocked'),'budget blocks before commands');return False
 ready=search.validate(assertions,lines,old,rows,discovery)
 if full['status']=='not-run':
  need(set(full)=={'status','reason'} and full['reason'] in REASONS[1:],'fixed no typecheck reason')
  need((full['reason'] in ('full-budget-blocked','physical-recheck-blocked'))==ready,'full only after same-host proof');return False
 need(ready and set(full) in ({'status','phase','category'},{'status','phase','category','localization'}) and full['phase']==FULL and full['category'] in old.CATEGORIES,'only admitted exact renamed test')
 if 'localization' in full:
  z=full['localization'];need(type(z) is dict and (set(z)=={'status'} and z['status']=='bounded-summary-rejected' or set(z)=={'status','summary'} and z['status']=='localized'),'fixed body localization')
  if z['status']=='localized':
   summary=lines.validate_summary(z['summary'])
   if full['category']=='pass':need(summary['sourceErrors']==summary['externalErrorHeaders']==0,'no body error headers on pass')
 else:need(full['category'] in ('timeout-owned-child-exited','owned-child-exit-unconfirmed','output-limit','command-error'),'actual result requires localized disposition')
 return full['category']=='pass' and full.get('localization',{}).get('status')=='localized'
def emit(search,assertions,lines,old,rows,discovery,full):
 complete=validate(search,assertions,lines,old,rows,discovery,full)
 for row in rows[:3]:print('DOCX RENAMED '+json.dumps(row,sort_keys=True,separators=(',',':')))
 if discovery is not None:print('DOCX RENAMED '+json.dumps(discovery,sort_keys=True,separators=(',',':')))
 if len(rows)==4:print('DOCX RENAMED '+json.dumps(rows[3],sort_keys=True,separators=(',',':')))
 print('DOCX RENAMED '+json.dumps(full,sort_keys=True,separators=(',',':')))
 print('DOCX RENAMED NO APP OR SIMULATOR; EPHEMERAL SCRATCH RETAINED')
 return 0 if complete else 2
class RetainedTemporaryDirectory:
 def __init__(self,suffix=None,prefix=None,dir=None):self.name=tempfile.mkdtemp(suffix=suffix,prefix=prefix,dir=dir)
 def __enter__(self):return self.name
 def __exit__(self,*_):return False
 def cleanup(self):pass
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--execute',action='store_true');p.add_argument('--remaining-seconds',type=int);a=p.parse_args()
 try:
  # An exact future outer supplies remaining whole-job seconds, never 12m anew.
  deadline=None
  if a.execute:
   need(type(a.remaining_seconds) is int and 0<a.remaining_seconds<=720,'explicit remaining whole-job budget')
   deadline=time.monotonic()+a.remaining_seconds;tempfile.TemporaryDirectory=RetainedTemporaryDirectory
  search,assertions,lines,old,micro,body,runner=preflight(a.repo)
  if not a.execute:print('DOCX RENAMED EXACT SOURCE ONLY OK')
  else:
   # Three original 30s SDK commands plus bounded direct-child exits.
   need(deadline-time.monotonic()>=96+REQUIRED,'whole-job reserve before SDK admission')
   sdk,frameworks=old.admit(runner);work=tempfile.mkdtemp(prefix='docx-renamed-')
   rows,discovery,full=run(search,assertions,lines,old,micro,body,runner,sdk,frameworks,work,deadline)
   raise SystemExit(emit(search,assertions,lines,old,rows,discovery,full))
 except Exception:print('DOCX RENAMED PREFLIGHT OR EVIDENCE BLOCKED; EPHEMERAL SCRATCH RETAINED');raise SystemExit(1)
