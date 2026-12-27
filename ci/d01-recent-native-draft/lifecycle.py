"""Exact pinned E07 native lifecycle adapted to the distinct D01 route."""
import base64,hashlib,importlib.util,itertools,json,os,sys,types
from pathlib import Path
import prepare as p,state as s,host as f
OLD='ci/e07-consent-native-draft/lifecycle.py';SHA='cb2a32a999181442161f916244ba8e665edc273d72235ea7809c79152cc5e876'
CASE=p.CASE;STEM='01-d01';SCOPE='ordinary-phone-live-history-structural-only'
ROOT='ci/d01-recent-native-draft'
FL='ci/strict-swift-filelist-draft/filelist.py';FL_SHA='920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d'
def need(x,msg):p.need(x,msg)
def once(a,b,c):
 need(a.count(b)==1,'exact lifecycle transform anchor');return a.replace(b,c,1)
def module(repo,n,d):
 raw=p.exact(repo,p.git(repo,'rev-parse','HEAD').decode().strip(),n,d)
 m=types.ModuleType('d01_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def ui_report(repo,log,times):
 replay=module(repo,p.DIR+'/replay.py',p.PINS['replay.py'])
 text=log.decode('utf8','strict');report=replay.evaluate(text);rows=[]
 for l in text.splitlines():
  if l.startswith('D01_CARDS '):
   r=s.obj(l.removeprefix('D01_CARDS '));rows.append((r['stage'],r['epoch']))
 need([n for n,t in rows]==list(s.STAGES),'exact actual card UI logs')
 previous=None
 for n,t in rows:
  req,capture,ack=times[n];need(type(t) in (int,float) and req-75<=t<=req<=capture<=ack and (previous is None or previous<=t),'actual UI/card checkpoint chronology')
  previous=ack
 return report
def filelists(repo,build,changed):
 fl=module(repo,FL,FL_SHA);inter=build/'build/Build/Intermediates.noindex'
 sums=fl.verify(build,set(changed),inter=inter);need({t:v['required'] for t,v in sums.items()}=={'DuoReader':35,'DuoReaderUITests':2},'exact changed compiler paths')
 raw={};total=0
 for t,_ in fl.TARGETS:
  paths=list(itertools.islice(inter.rglob(t+'.build/Objects-normal/arm64/*.SwiftFileList'),fl.MAX_LISTS+1));need(0<len(paths)<=fl.MAX_LISTS,'actual compiler lists')
  matches=set(sums[t]['matchingFileSHA256']);found={}
  for path in paths:
   b=fl.regular(path);d=s.sha(b)
   if d in matches and d not in found:found[d]=s.blob(b);total+=len(b)
  need(set(found)==matches,'actual compiler matching list changed');raw[t]=found
 need(total<=8<<20,'raw compiler lists cap');return dict(buildRoot=str(build),summary=sums,targets=raw)
def replay_filelists(repo,changed,v):
 fl=module(repo,FL,FL_SHA)
 need(type(v) is dict and set(v)=={'buildRoot','summary','targets'},'actual raw compiler schema');root=Path(v['buildRoot'])
 need(root.is_absolute() and str(root)==v['buildRoot'] and '..' not in root.parts and root!=Path('/'),'actual compiler root syntax')
 need(set(v['summary'])==set(v['targets'])=={'DuoReader','DuoReaderUITests'},'exact actual compiler targets')
 total=0
 for target,prefix in fl.TARGETS:
  want={os.fsencode(str(root/n)) for n in changed if n.startswith(prefix)};r=v['summary'][target];blobs=v['targets'][target]
  need(type(r) is dict and set(r)=={'required','matchingFileSHA256'} and type(r['required']) is int and r['required']==len(want)==(35 if target=='DuoReader' else 2),'exact changed compiler record count')
  need(type(blobs) is dict and 0<len(blobs)<=fl.MAX_LISTS and r['matchingFileSHA256']==sorted(blobs),'actual matching compiler records')
  for d,b in blobs.items():
   raw=s.unblob(b,fl.LIMIT);total+=len(raw);need(total<=8<<20 and s.sha(raw)==d and want<=fl.records(raw),'actual same-target compiler record missing')
 return True
def derive(raw):
 need(s.sha(raw)==SHA,'exact E07 lifecycle source')
 x=raw.decode().replace('E07','D01').replace('e07','d01')
 x=once(x,'DuoReaderUITests/LocalInsightConsentUITests/testNormalConsentRevocationWithoutInference',CASE)
 x=once(x,'DuoReaderUITests.LocalInsightConsentUITests testNormalConsentRevocationWithoutInference','DuoReaderUITests.D01RecentFallbackUITests testPhoneFallbackFourAndActualTwoRecentNoFill')
 start=x.index('def ui(repo):');end=x.index('def support(repo,n):',start)
 x=x[:start]+'''def ui(repo):
 return dict(prepare=d01_prepare,host=d01_host.load(repo),state=d01_state)
'''+x[end:]
 x=once(x,'len(rows)==130','len(rows)==132')
 x=once(x,"stages=('initial-off','pair-off','pair-on','cold-on','pair-revoked','pair-reenabled','final-cold-off')","stages=d01_state.STAGES")
 x=once(x,"and all(a<b for a,b in zip(pts,pts[1:])),'strict original PTS required'","and all(a<b for a,b in zip(pts,pts[1:])) and -0.01<=pts[0]<=1.0,'strict original PTS required'")
 x=x.replace("==7","==8").replace("checkpoints=7","checkpoints=8").replace("scope='local-consent-structural-only'","scope=d01_scope")
 x=once(x,"replayed=fhost.replay(h,out,identity);need(replayed['checkpoints']==8,'actual D01 state replay failed')","replayed=fhost.replay(h,out,identity);need(replayed['checkpoints']==8,'actual D01 state replay failed');d01_ui_report(repo,h.read(out,out/'xctest.log',32<<20),replayed['checkpointEpochs'])")
 # Strict raw source path records actual before/after every native invocation.
 x=once(x,'paths,plan,pins=artifacts(repo,build);save(\'binary-pins.json\',pins)',"paths,plan,pins=artifacts(repo,build);pins['filelists']=d01_filelists(repo,build,manifest['changed']);save('binary-pins.json',pins,16<<20)")
 x=x.replace("artifacts(repo,build)[2]==pins","dict(artifacts(repo,build)[2],filelists=d01_filelists(repo,build,manifest['changed']))==pins")
 # Check after actual native test too, not only before.
 x=once(x,"event('test-exit',status=0)","event('test-exit',status=0);need(dict(artifacts(repo,build)[2],filelists=d01_filelists(repo,build,manifest['changed']))==pins and source_scope(repo,build,manifest,True)=={k:after[k] for k in ('plists','pbx')},'actual final compiler/binary drift')")
 # Bind the installed Share binary at compile, without claiming Share flow.
 x=once(x,"return paths,plan,dict(apps={b:sha(f.read_bytes()) for b,f in exes.items()},pluginSHA256=sha(plug.read_bytes()),planSHA256=sha(plan.read_bytes()))","share=p.bundle_executable(paths[BUNDLE]/'PlugIns/BookShare.appex',BUNDLE+'.share',build);need(command(['xcrun','lipo','-archs',str(share)])=='arm64','actual share build architecture');return paths,plan,dict(apps={b:sha(f.read_bytes()) for b,f in exes.items()},pluginSHA256=sha(plug.read_bytes()),planSHA256=sha(plan.read_bytes()),shareSHA256=sha(share.read_bytes()))")
 return x
def load(repo):
 repo=Path(repo).resolve();raw=p.exact(repo,p.git(repo,'rev-parse','HEAD').decode().strip(),OLD,SHA);x=derive(raw)
 m=types.ModuleType('d01_lifecycle');m.__file__=str(repo/OLD)
 m.__dict__.update(d01_prepare=p,d01_host=f,d01_state=s,d01_scope=SCOPE,d01_ui_report=ui_report,d01_filelists=filelists)
 exec(compile(x,m.__file__,'exec'),m.__dict__)
 m.replay_filelists=replay_filelists;m.ui_report=ui_report
 return m
