"""Exact V5 receiver with V6 kind and bounded actual query/ACK timestamps."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('query_window_runtime',HERE/'run.py');runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)
OLD='ci/duo-pose-metal-prefix-v5-draft/diagnostic.py';OLD_SHA='5ff36f6e51fce5d81dc4c721a7b03b3d54151cd903da706e25485d7dcc76cbbb'
V5_SHA='0b646a757c436f5f6f9d0f2ea0025864376116a86399994ea6ce1c59c79a568c'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def once(t,a,b):need(t.count(a)==1,'exact V5 receiver transform anchor');return t.replace(a,b,1)
def derive(text):
 need(hashlib.sha256(text.encode()).hexdigest()==V5_SHA,'exact V5 derived receiver')
 x=once(text,"report.get('kind')=='duo-native-pose-mapping-metal-prefix-v5'","report.get('kind')=='duo-native-pose-mapping-query-window-v6'")
 anchor="        need(times[-1]<=q0<=q1<=ack,'wrong actual host mapping/ACK chronology')"
 return once(x,anchor,anchor+"\n        pose_window(item['request']['requestEpoch'],times[-1],q0,q1,ack)")
def previous(repo):
 repo=Path(repo).resolve();ref=runtime.git(repo,'rev-parse','HEAD').decode().strip();runtime.previous(repo)
 raw=runtime.exact(repo,ref,OLD,OLD_SHA);need(raw==runtime.git(repo,'show',runtime.FREEZE+':'+OLD),'exact immutable V5 receiver adapter')
 v5=runtime.module(raw,repo/OLD,'query_window_v5_receiver');base=v5.adapter(repo)
 d3=base.runtime.module(base.runtime.exact(repo,ref,base.OLD,base.OLD_SHA),repo/base.OLD,'query_v3_receiver')
 d2=base.runtime.module(base.runtime.exact(repo,ref,d3.OLD,d3.OLD_SHA),repo/d3.OLD,'query_v2_receiver')
 v3=d3.derive(d2.derive(base.runtime.exact(repo,ref,d2.OLD,d2.SHA)));return base,base.derive(v3)
def load(repo):
 base,text=previous(repo);derive(text)
 original=base.derive;base.derive=lambda text:derive(original(text))
 m=base.load(repo);m.__dict__['pose_window']=runtime.pose_window;return m
def classify(root,run,commit,repo):return load(repo).classify(root,run,commit,repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
