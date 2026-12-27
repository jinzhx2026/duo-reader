"""One-device disjoint hinge/timeout route; source only, tighter whole-job 48m."""
import argparse,hashlib,os,re,subprocess as sp,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
HINGE='ci/duo-pose-coredevice-bracketed-draft/run.py';HINGE_SHA='d1d49c282e0e8836ef105fcda018d0fefe98db6a0d2dc13edd073bf508baa6ad'
HINGE_FREEZE='c508ccc29422fde81a0a539e0a6b0ab83a6392c5';HINGE_TREE='ab71ba81a7f1a436a2fa8c9e9df60b678a091a8f'
HINGE_DERIVED='056df075ea07d4149930458994ef50d46298947fa3d5f39f22ed69febdce46eb'
V4='ci/duo-owned-simulator-pid-v4-draft/diagnostic.py';V4_SHA='06eb2115e22bc9e4d386b257ba21ca9d88a7a6f0f123b7dc71321c376f4b877a'
V4_FREEZE='506febca8653f8f37acae94d6dfea663066b4d1c';V4_TREE='b768df7329fc79da35e74a7952e2a6ba9ad84fe2'
V4_ACT='edd1fbcc54507f9122c21f564db83b8c24e7e076';V4_ACT_TREE='bd502e4cc961c7ef6427cb955c373ae6e58f82cc'
ROUTING_SHA='4a283ebf5758d597e498046abd401fb7ad32651e1d9b1adf32f21ff4f47f2b4d'
KIND='duo-one-owned-boot-disjoint-hinge-or-timeout-v1'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def module(raw,p,name):
 m=types.ModuleType(name);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def once(s,a,b):need(s.count(a)==1,'exact original hinge run anchor');return s.replace(a,b)
def previous(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for c,t in ((HINGE_FREEZE,HINGE_TREE),(V4_FREEZE,V4_TREE),(V4_ACT,V4_ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact historical reviewed source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 for p,c,h in ((HINGE,HINGE_FREEZE,HINGE_SHA),(V4,V4_FREEZE,V4_SHA)):
  f=p.rsplit('/',1)[0];need(git(repo,'ls-tree','-r',ref,'--',f)==git(repo,'ls-tree','-r',c,'--',f),'exact unchanged source folder')
  q=repo/p;b=q.read_bytes();need(q.resolve()==q and q.is_file() and q.stat().st_nlink==1 and sha(b)==h and b==git(repo,'show',ref+':'+p)==git(repo,'show',c+':'+p),'exact unchanged source bytes')
 h=module((repo/HINGE).read_bytes(),repo/HINGE,'exact_dual_hinge');v=module((repo/V4).read_bytes(),repo/V4,'exact_dual_timeout_v4')
 old,t,_,_=h.previous(repo);text=h.derive(t);need(sha(text.encode())==HINGE_DERIVED,'exact original native hinge source')
 q=HERE/'routing.py';raw=q.read_bytes();need(q.resolve()==q and q.is_file() and q.stat().st_nlink==1 and sha(raw)==ROUTING_SHA,'exact dual routing source')
 return h,v,text,module(raw,q,'dual_route_guard'),ref
def derive(text):
 need(sha(text.encode())==HINGE_DERIVED,'exact canonical hinge runner')
 a=text.index('def run():');z=text.index("if __name__=='__main__':",a);s=text[a:z]
 s=once(s,"    fresh=None; creation=False; test=None","""    fresh=None; creation=False; test=None
    from math import isfinite
    budget=routing.Budget(float(os.environ['DUO_BRANCH_ALLOCATION_START_MONOTONIC']))
    owner=routing.Owner(v2.cleanup)
    decision=None;route='no-route';prefix=[];caps=[];timeout_report=None;consumed=0
    strict_bootstatus=strict_inventory_run
    globals()['strict_inventory_run']=budget.wrap(strict_inventory_run,'hinge-strict')
    core.SUPPORT.strict_run=budget.wrap(core.SUPPORT.strict_run,'hinge-bracket')""")
 a="        def emit(obj):print(json.dumps(obj,sort_keys=True),file=log,flush=True)"
 s=once(s,a,"""        def emit(obj):
            raw=json.dumps(obj,sort_keys=True)
            need(log.tell()+len(raw.encode())+1<=(32<<20)-(64<<10),'bounded dual private ledger')
            print(raw,file=log,flush=True)
        budget.bind(emit)""")
 a="""            p=v2.bounded_run(args,timeout=timeout,check=False,capture_output=True,text=True)
            a,b=v2.decode(p.stdout),v2.decode(p.stderr);emit({'label':label,'argv':args,'code':p.returncode,'stdout':a,'stderr':b});need(p.returncode==0,label+' failed');return a"""
 b="""            budget.admit('hinge-command',args,timeout)
            p=v2.bounded_run(args,timeout=timeout,check=False,capture_output=True,text=True)
            a,b=v2.decode(p.stdout),v2.decode(p.stderr)
            raw={'label':label,'argv':args,'code':p.returncode,'stdout':a,'stderr':b};emit(raw)
            if decision is None:prefix.append(raw);caps.append(dict(label=label,argv=args,timeoutSeconds=timeout))
            need(p.returncode==0,label+' failed');return a"""
 s=once(s,a,b)
 a="            cmd('boot',SIM+['boot',fresh],90);cmd('bootstatus',SIM+['bootstatus',fresh,'-b'],180)"
 b="""            cmd('boot',SIM+['boot',fresh],90)
            actual_boot_args=SIM+['bootstatus',fresh,'-b']
            budget.admit('single-bootstatus',actual_boot_args,180)
            try:
                p=strict_bootstatus(actual_boot_args,timeout=180,check=False,capture_output=True,text=True)
            except sp.TimeoutExpired as timeout:
                decision=routing.boot_decision(fresh,actual_boot_args,180,timeout_exc=timeout)
                route='timeout-only';emit({'dualBootstatus':decision})
                timeout_report,consumed=timeout_continuation(ROOT,out,emit,budget,owner,fresh,prefix,caps,decision)
                return 2
            else:
                decision=routing.boot_decision(fresh,actual_boot_args,180,result=p)
                a,b=v2.decode(p.stdout),v2.decode(p.stderr)
                emit({'label':'bootstatus','argv':actual_boot_args,'code':p.returncode,'stdout':a,'stderr':b})
                need(p.returncode==0,'bootstatus failed')
                route='hinge'"""
 s=once(s,a,b)
 a="            emit({'exactInvocation':command});since=time.time();test=sp.Popen(command,stdout=log,stderr=log);deadline=time.monotonic()+300"
 s=once(s,a,"            budget.admit('full-original-xctest-plus-result-and-child-exit-reserve',command,410)\n"+a+"\n            need(deadline<=budget.cutoff,'original 300s native case exceeds cleanup reserve')")
 a="""            if fresh:
                try:
                    clean=v2.cleanup(fresh);report['cleanupReport']=clean;report['cleanupConfirmed']=clean['cleanupConfirmed'] is True
                except Exception:report['cleanupConfirmed']=False"""
 b="""            if fresh:
                try:
                    clean=owner.result if owner.called else owner.clean(fresh)
                    need(owner.uid==fresh,'same single cleanup owner')
                    report['cleanupReport']=clean;report['cleanupConfirmed']=clean['cleanupConfirmed'] is True
                except Exception:report['cleanupConfirmed']=False"""
 s=once(s,a,b)
 a="""            emit({'diagnostic':report})
            (out/'checks.json').write_text(json.dumps(report,sort_keys=True)+'\\n')"""
 b="""            auditBudget=budget.audit(owner)
            if route!='timeout-only':
                if not auditBudget['cleanupAndSealReservePreserved']:
                    report.update(nativeHingeVerified=False,nativeHingeAndBracketedDisplayObservations=False)
                    if 'blocker' not in report:report['blocker']='ValueError: dual 48m reserve not preserved'
                emit({'diagnostic':report})
            audit=dict(kind=DUAL_KIND,route=route,decision=decision,budget=auditBudget,sharedPrefixCaps=caps,
                timeoutPrefixConsumed=consumed,hingeReport=report if route!='timeout-only' else None,
                timeoutReport=timeout_report,cleanupUID=owner.uid,cleanupAttempted=owner.called,
                cleanupReport=owner.result,cleanupConfirmed=owner.result is not None and owner.result==core.STRICT)
            emit({'dualDiagnostic':audit})
            (out/'checks.json').write_text(json.dumps(audit,sort_keys=True)+'\\n')"""
 return once(s,a,b)
def load(repo):
 h,v,text,routing,ref=previous(repo);native=h.load(repo);v4=v.load(repo,ref);v4.NAME=native.NAME
 def timeout_continuation(root,out,emit,budget,owner,fresh,prefix,caps,decision):
  normalized=routing.normalize(prefix,caps,decision,v4)
  mods=v4.modules(root,ref);mods.strict_run=budget.wrap(mods.strict_run,'timeout-strict')
  class Live(v4.Actual):
   def marker(self,data,wait,deadline=None):
    budget.admit('timeout-marker-local-reserve',[],12 if wait else 1)
    return super().marker(data,wait,deadline)
   def stage_snapshot(self,data,phase):
    budget.admit('timeout-stage-local-reserve',[],2);return super().stage_snapshot(data,phase)
  live=Live(mods,out,lambda row:emit({'timeoutProbe':row}));bridge=routing.Bridge(v4,normalized,live,owner,fresh)
  result=v4.plan(mods,bridge,True)
  return result,bridge.i
 native.__dict__.update(routing=routing,timeout_continuation=timeout_continuation,DUAL_KIND=KIND)
 exec(compile(derive(text),str(Path(repo).resolve()/HINGE),'exec'),native.__dict__)
 return native,v4,routing
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run'));a=p.parse_args();os.umask(0o077);m,v4,routing=load(Path.cwd())
 if a.mode=='check':m.check();v4.modules(Path.cwd(),git(Path.cwd(),'rev-parse','HEAD').decode().strip());print('DUO_ONE_OWNED_BOOT_DISJOINT_SOURCE_ONLY_OK')
 else:raise SystemExit(m.run())
