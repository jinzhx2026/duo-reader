"""Distinct D01 original receipt via pinned reviewed F04 private stream."""
import sys,types
from pathlib import Path
import lifecycle as life,prepare as p,state as s
OLD='ci/e07-consent-native-draft/receipt.py';SHA='38b57f6e57e605f0238b383f64dbafd137e2f95bc375bc7d98c9fa1f903c47b0'
DIR='ci/d01-recent-native-draft'
# Exact package source hashes set when all local source adapters froze.
PINS={'prepare.py': '103022469fc0b62eecff0c9e9069e4e37d9be70700396ffa2cd2069ef307b1ab', 'state.py': '3f217b2a786f3a499fdb37597a3f4b26cf607f665a32f38e3ed6dbec3beba328', 'host.py': '82fd6fa8c8de5d34604801bcbf4214b0413a46ae3c8a61d2657deb146d3adfe2', 'lifecycle.py': '7720845114c963d8f2f82caf97d36e48b126bf01dad6475b93b931f15b594a63'}
VERSION='D01-RECENT-1';KIND='ordinary-phone-recents-structural';CASE=p.CASE
def once(a,b,c):
 p.need(a.count(b)==1,'exact receipt transform anchor');return a.replace(b,c,1)
def derive(raw):
 p.need(s.sha(raw)==SHA,'exact existing private receipt adapter')
 x=raw.decode().replace('E07','D01').replace('e07','d01')
 x=once(x,"VERSION='D01-CONSENT-1';KIND='local-consent-structural'","VERSION='D01-RECENT-1';KIND='ordinary-phone-recents-structural'")
 x=once(x,'DuoReaderUITests/LocalInsightConsentUITests/testNormalConsentRevocationWithoutInference',CASE)
 x=once(x,"DIR='ci/d01-consent-native-draft'","DIR='ci/d01-recent-native-draft'")
 x=once(x,"STAGES=('initial-off','pair-off','pair-on','cold-on','pair-revoked','pair-reenabled','final-cold-off')","STAGES=d01_stages")
 x=x.replace("'local-consent-structural-only'","'ordinary-phone-live-history-structural-only'").replace("'modelInference'","'routeClaim'").replace("'not-requested-by-route'","'two-sample-live-recents-only'").replace("modelInference='two-sample-live-recents-only'","routeClaim='two-sample-live-recents-only'")
 x=x.replace("==7","==8").replace("checkpoints=7","checkpoints=8").replace("'two-sample-live-recents-only',7","'two-sample-live-recents-only',8")
 start=x.index('def load_life(repo):');end=x.index('def report_ok(',start)
 x=x[:start]+"def load_life(repo):return d01_load_lifecycle(repo)\n"+x[end:]
 x=once(x,"'binary-pins.json':64<<10","'binary-pins.json':16<<20")
 x=once(x,"set(pins)=={'apps','pluginSHA256','planSHA256'}","set(pins)=={'apps','pluginSHA256','planSHA256','shareSHA256','filelists'}")
 x=once(x,"(*pins['apps'].values(),pins['pluginSHA256'],pins['planSHA256'])","(*pins['apps'].values(),pins['pluginSHA256'],pins['planSHA256'],pins['shareSHA256'])")
 x=once(x,"'actual binary pins')","'actual binary pins');need(l.replay_filelists(repo,m['changed'],pins['filelists']),'actual strict compiler list replay')")
 x=once(x,"replay['scope']=='local-consent-and-original-only' and replay['routeClaim']=='not-requested'","replay['scope']=='ordinary-phone-live-history-and-original-only' and replay['historyStages']==list(d01_stages)")
 x=once(x,"'actual D01 state replay')","'actual D01 state replay');l.ui_report(repo,raw('xctest.log'),replay['checkpointEpochs'])")
 return x
def load(repo):
 repo=Path(repo).resolve();ref=p.git(repo,'rev-parse','HEAD').decode().strip()
 for n,h in PINS.items():p.exact(repo,ref,DIR+'/'+n,h)
 # Imported package modules must be from this exact checkout in live sender/receiver.
 for mod,name in ((p,'prepare.py'),(life,'lifecycle.py'),(s,'state.py'),(life.f,'host.py')):
  p.need(Path(mod.__file__).resolve()==repo/DIR/name,'actual adapter module path')
 raw=p.exact(repo,ref,OLD,SHA);x=derive(raw)
 m=types.ModuleType('d01_receipt_adapter');m.__file__=str(repo/OLD);m.__dict__.update(d01_stages=s.STAGES,d01_load_lifecycle=life.load);exec(compile(x,m.__file__,'exec'),m.__dict__)
 return m
def transport(repo):return load(repo).transport(repo)
def replay(repo,stream,run,commit):return load(repo).replay(repo,stream,run,commit)
