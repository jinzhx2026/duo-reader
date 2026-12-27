"""V5 private diagnostic derived from exact V4 receiver; no new ledger policy."""
import argparse,hashlib,importlib.util,json,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('metal_prefix_runtime',HERE/'run.py');runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)
OLD='ci/duo-pose-metal-toolchain-draft/diagnostic.py';OLD_SHA='83fceb74fd34aceaaf9528e8ead3118b52cf4e057146fb027a7fefac1544dbf1'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def once(t,a,b):
 need(t.count(a)==1,'exact V4 receiver transform anchor');return t.replace(a,b,1)
def derive(raw):
 need(hashlib.sha256(raw).hexdigest()==OLD_SHA,'exact V4 receiver bytes')
 x=raw.decode()
 x=once(x,"spec=importlib.util.spec_from_file_location('metal_runtime',HERE/'run.py');runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)","runtime=metal_prefix_adapter")
 x=once(x,"report.get('kind')=='duo-native-pose-mapping-metal-toolchain-v4'","report.get('kind')=='duo-native-pose-mapping-metal-prefix-v5'")
 return x
def adapter(repo):
 repo=Path(repo).resolve();ref=runtime.git(repo,'rev-parse','HEAD').decode().strip();native=runtime.adapter(repo)
 raw=runtime.exact(repo,ref,OLD,OLD_SHA);need(raw==runtime.git(repo,'show',runtime.FREEZE+':'+OLD),'exact immutable V4 receiver')
 m=types.ModuleType('metal_prefix_v5_receiver_adapter');m.__file__=str(repo/OLD);m.__dict__['metal_prefix_adapter']=native
 exec(compile(derive(raw),m.__file__,'exec'),m.__dict__);return m
def load(repo):return adapter(repo).load(repo)
def classify(root,run,commit,repo):return load(repo).classify(root,run,commit,repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
