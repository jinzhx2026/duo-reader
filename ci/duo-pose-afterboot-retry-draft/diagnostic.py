"""Distinct strict v3 replay of already-authenticated failed D09 pose diagnostic."""
import argparse,hashlib,importlib.util,json,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('afterboot_runtime',HERE/'run.py');runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)
OLD='ci/duo-pose-runtime-install-draft/diagnostic.py';OLD_SHA='5044c931f6072cfd64505d8ae0c71ab0a6516598c5466f5f05a4cffdba2bea26'
V2_SHA='9ed4e4bdd56f508ab6d371e333355eb08968eba86ebc7aa28550da7922c2dc20'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(text,a,b):need(text.count(a)==1,'exact receiver transform anchor');return text.replace(a,b,1)
def derive(v2text):
 need(sha(v2text.encode())==V2_SHA,'exact old v2 replay')
 x=once(v2text,"report.get('kind')=='duo-native-pose-mapping-runtime-install-v2'","report.get('kind')=='duo-native-pose-mapping-afterboot-retry-v3'")
 x=once(x,"(?:argv|label|exactInvocation|pose|diagnostic)","(?:argv|label|exactInvocation|pose|diagnostic|inventoryTimeout)")
 x=once(x,"{'argv','label','exactInvocation','pose','diagnostic'}","{'argv','label','exactInvocation','pose','diagnostic','inventoryTimeout'}")
 x=once(x,"{'exactInvocation'},{'pose'},{'diagnostic'}","{'exactInvocation'},{'pose'},{'diagnostic'},{'inventoryTimeout'}")
 anchor="    installed=report['runtimeInstallAttempted'];offset=2 if installed else 0"
 x=once(x,anchor,anchor+"""
    need(type(report.get('afterBootInventoryRetryAttempted')) is bool and report.get('afterBootInventoryReady') is True and type(report.get('afterBootInventoryAttempts')) is int,'exact after-boot inventory proof')
    retried=report['afterBootInventoryRetryAttempted'];retry_offset=1 if retried else 0
    need(report['afterBootInventoryAttempts']==1+retry_offset and same(report.get('afterBootInventoryTimeouts'),[timeout_row(1,45)] if retried else []),'wrong exact timeout ledger')""")
 anchor="    if installed:expect[3:3]=['runtime-install','runtimes-post-install']"
 x=once(x,anchor,anchor+"\n    if retried:expect[8+offset:8+offset]=['@inventoryTimeout']")
 anchor="    need(names==expect,'missing/duplicate/out-of-order exact host commands')"
 x=once(x,anchor,anchor+"\n    if retried:need(same(records[8+offset]['inventoryTimeout'],timeout_row(1,45)),'actual timeout ledger mismatch')")
 x=once(x,"records[14+offset]['exactInvocation']","records[14+offset+retry_offset]['exactInvocation']")
 x=once(x,"records[16+offset+2*i]['pose']","records[16+offset+retry_offset+2*i]['pose']")
 x=once(x,"'runtimeInstallAttempted':installed,'runtimeReady':True,","'runtimeInstallAttempted':installed,'runtimeReady':True,'afterBootInventoryRetryAttempted':retried,'afterBootInventoryReady':True,")
 return x
def load(repo):
 repo=Path(repo).resolve();ref=runtime.git(repo,'rev-parse','HEAD').decode().strip();runtime.load(repo)
 raw=runtime.exact(repo,ref,OLD,OLD_SHA);need(raw==runtime.git(repo,'show',runtime.FREEZE+':'+OLD),'exact frozen v2 receiver')
 # v2 adapter locates sibling run.py by __file__ as usual.
 m=types.ModuleType('v2_receiver_adapter');m.__file__=str(repo/OLD);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 m.load(repo);old=runtime.exact(repo,ref,m.OLD,m.SHA);v2=m.derive(old)
 new=types.ModuleType('duo_pose_afterboot_receiver');new.__file__=str(repo/m.OLD)
 new.__dict__.update(runtime_state=m.runtime.runtime_state,runtime_install_command=m.runtime.INSTALL,timeout_row=runtime.timeout_row)
 exec(compile(derive(v2),new.__file__,'exec'),new.__dict__);return new
def classify(root,run,commit,repo):return load(repo).classify(root,run,commit,repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
