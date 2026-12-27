"""Distinct exact receiver for already-authenticated runtime-install pose diagnostic."""
import argparse,hashlib,json,subprocess as sp,types
from pathlib import Path
import importlib.util
# Explicit module load works under python -I.
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('runtime_variant',HERE/'run.py');runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)
OLD='ci/duo-pose-mapping-diagnostic-draft/diagnostic.py';SHA='ca7ad66d0ad36ba87c154f58035aa0cf22cb746b33cf026474e25d8e1382b24a'
FREEZE='12420626aeac95ab474eab73bca33363e1ddb399';TREE='ad5867a41a787b8b0041070ce609647ba12ea6f0'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(text,a,b):need(text.count(a)==1,'exact receiver transform anchor');return text.replace(a,b,1)
def derive(raw):
 need(sha(raw)==SHA,'exact prior authenticated diagnostic')
 x=raw.decode()
 x=once(x,"report.get('kind')=='duo-native-pose-mapping-preflight-v1'","report.get('kind')=='duo-native-pose-mapping-runtime-install-v2'")
 anchor="    need('blocker' not in report and report.get('deviceCreated') is True,'false positive with blocker')"
 x=once(x,anchor,anchor+"""
    need(type(report.get('runtimeInstallAttempted')) is bool and report.get('runtimeReady') is True,'exact runtime admission proof')
    installed=report['runtimeInstallAttempted'];offset=2 if installed else 0
    need((report.get('runtimeInitialStatus') in ('missing','unavailable') and report.get('runtimePostStatus')=='ready') if installed else (report.get('runtimeInitialStatus')=='ready' and report.get('runtimePostStatus')=='not-needed'),'contradictory runtime flags')""")
 anchor="    names=[row.get('label') if 'label' in row else '@'+next(iter(row)).replace('exactInvocation','invocation') for row in records]"
 x=once(x,anchor,"    if installed:expect[3:3]=['runtime-install','runtimes-post-install']\n"+anchor)
 anchor="    for phase in r.PHASES:fixed['pose-'+phase]=sim+['io',uid,'enumerate']"
 x=once(x,anchor,anchor+"""
    if installed:
        fixed['runtime-install']=runtime_install_command
        fixed['runtimes-post-install']=sim+['list','runtimes','-j']""")
 anchor="""    runtimes=parse(commands['runtimes']['stdout'])['runtimes'];hits=[x for x in runtimes if x.get('identifier')==r.RT]
    need(len(hits)==1 and hits[0].get('isAvailable') is True and hits[0].get('version')=='27.3' and hits[0].get('buildversion')=='24C64','wrong runtime')"""
 x=once(x,anchor,"""    before_status=runtime_state(parse(commands['runtimes']['stdout']))
    need(before_status==report['runtimeInitialStatus'],'actual initial runtime mismatch')
    if installed:
        need(before_status in ('missing','unavailable') and runtime_state(parse(commands['runtimes-post-install']['stdout']))=='ready','wrong actual post-install runtime')
    else:need(before_status=='ready','wrong installed runtime')""")
 x=once(x,"records[14]['exactInvocation']","records[14+offset]['exactInvocation']")
 x=once(x,"records[16+2*i]['pose']","records[16+offset+2*i]['pose']")
 x=once(x,"'portsByPhase':dict(zip(r.PHASES,maps))","'runtimeInstallAttempted':installed,'runtimeReady':True,'portsByPhase':dict(zip(r.PHASES,maps))")
 return x
def load(repo):
 repo=Path(repo).resolve();ref=runtime.git(repo,'rev-parse','HEAD').decode().strip()
 need(runtime.git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact old receiver freeze');runtime.git(repo,'merge-base','--is-ancestor',FREEZE,ref)
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and raw==runtime.git(repo,'show',ref+':'+OLD)==runtime.git(repo,'show',FREEZE+':'+OLD),'exact tracked old receiver')
 runtime.load(repo) # exact native source/history checked, no native execution
 m=types.ModuleType('duo_pose_runtime_receiver');m.__file__=str(p);m.__dict__.update(runtime_state=runtime.runtime_state,runtime_install_command=runtime.INSTALL)
 exec(compile(derive(raw),str(p),'exec'),m.__dict__);return m
def classify(root,run,commit,repo):
 return load(repo).classify(root,run,commit,repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
