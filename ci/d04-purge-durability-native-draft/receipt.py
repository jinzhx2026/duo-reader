"""Independent fail-only D09 replay, synthetic D04 normal-stop/relaunch state (no original)."""
import argparse,os,re
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bridge as b,lifecycle as life
OLD='ci/duo-pose-mapping-diagnostic-draft/diagnostic.py';SHA='ca7ad66d0ad36ba87c154f58035aa0cf22cb746b33cf026474e25d8e1382b24a'
ALLOWED={'checks.json','run.log','toolchain.txt'}
def replay_files(build,changed,source,fl):
 b.need(type(build) is dict and set(build)=={'buildRoot','summary','targets','fullCounts'},'actual filelist schema')
 root=Path(build['buildRoot']);b.need(root.is_absolute() and str(root)==build['buildRoot'] and '..' not in root.parts and root!=Path('/'),'actual compiler root')
 expected=life.targets(source)
 b.need(set(build['summary'])=={'DuoReader','DuoReaderUITests'} and set(build['targets'])==set(expected) and build['fullCounts']=={n:len(v) for n,v in expected.items()},'exact full compiler targets')
 for target,want in expected.items():
  blobs=build['targets'][target];b.need(type(blobs) is dict and 0<len(blobs)<=fl.MAX_LISTS,'exact compiler filelist count')
  if target!='BookShare':
   prefix=target+'/';necessary={os.fsencode(str(root/n)) for n in changed if n.startswith(prefix)};s=build['summary'][target]
   b.need(set(s)=={'required','matchingFileSHA256'} and type(s['required']) is int and s['required']==len(necessary)==(35 if target=='DuoReader' else 2) and sorted(blobs)==s['matchingFileSHA256'],'exact changed source list counts')
  else:necessary=set()
  for d,v in blobs.items():
   raw=b.unblob(v,fl.LIMIT);b.need(b.sha(raw)==d and necessary<=fl.records(raw) and life.records(raw,root,want,fl)==len(want),'actual full compiler record mismatch')
def replay(repo,contents):
 pre,f,seed,v,h,g=b.modules(repo);report=b.obj(contents['checks.json'])
 b.need(type(report) is dict and report.get('kind')=='d04-synthetic-purge-durability-diagnostic-v1' and report.get('scope')==life.SCOPE and report.get('syntheticSeed') is True and report.get('productEvidence') is False and report.get('recordingAttempted') is False and report.get('visual')=='not-evaluated' and report.get('crashConsistency')=='not-evaluated','fail-only synthetic scope')
 if report.get('diagnosticCompleted') is not True:return dict(classification='blocked-or-incomplete-no-synthetic-native-proof',productEvidence=False,recordingAttempted=False,visual='not-evaluated',crashConsistency='not-evaluated')
 b.need('blocker' not in report and 'partialCleanup' not in report and contents.get('toolchain.txt')==('\n'.join(life.SDK)+'\n').encode(),'actual complete toolchain/diagnostic')
 ref=report['sourceCommit'];b.need(ref==b.git(repo,'rev-parse','HEAD').decode().strip(),'actual frozen source checkout')
 rows,m=pre.render(repo,ref);expected=dict(cases=pre.CASES,changed=m,mapSHA256=pre.mapsha(m),allSourceSHA256=pre.mapsha({n:b.sha(v) for n,v in rows.items()}))
 b.need(b.canon(report['source'])==b.canon(expected),'actual source reconstitution mismatch')
 modules=life.support(repo);gen=modules['ci/archive-live-generated-v5-draft/generated.py'];fl=modules['ci/strict-swift-filelist-draft/filelist.py']
 audit=gen.load_audit(repo)
 for key in ('generatedBefore','generatedAfter'):
  data=report[key];b.need(set(data)=={'plists','pbx'} and set(data['plists'])==set(gen.EXPECTED),'exact generated scope')
  gen.refs(b.unblob(data['pbx'],gen.MAX_PBX))
  for n,raw in data['plists'].items():gen.plist_bytes(n,b.unblob(raw,32768),audit)
 b.need(report['generatedBefore']['plists']==report['generatedAfter']['plists'],'actual generated drift')
 replay_files(report['filelists'],m,rows,fl)
 pins=report['binaryPins'];b.need(set(pins)=={'apps','pluginSHA256','planSHA256','shareSHA256'} and set(pins['apps'])=={b.BUNDLE,b.RUNNER} and all(re.fullmatch(r'[a-f0-9]{64}',d) for d in (*pins['apps'].values(),pins['pluginSHA256'],pins['planSHA256'],pins['shareSHA256'])),'actual binary/plan provenance pins')
 cases=report['cases'];b.need(type(cases) is list and len(cases)==2 and [x['kind'] for x in cases]==list(f.KINDS),'actual two independent cases')
 ids=set();names=set();containers=set();runners=set();previous=None;results={}
 for x in cases:
  kind=x['kind'];case=pre.CASES[kind];uid=b.uid(x['udid']);name=x['name'];container=b.uid(x['appContainer'])
  b.need(uid==x['udid'] and uid not in ids and name.startswith(b.PREFIX) and name not in names and container not in containers,'distinct actual simulator/app containers')
  b.uid(name.removeprefix(b.PREFIX));ids.add(uid);names.add(name);containers.add(container)
  b.need(x['case']==case and x['syntheticSeed'] is True and x['complete'] is True and x['testGroupCleaned'] is True and 'blocker' not in x and b.canon(x['cleanup'])==b.canon(b.STRICT),'actual case and strict cleanup')
  device=Path(x['deviceRoot']);b.need(device.is_absolute() and device.parts[-2:]==(uid,'data'),'actual device root identity')
  pf=x['preflight'];b.need(set(pf)=={'before','created','booted','createReturn','appsBefore','model','runtime'} and pf['createReturn']==uid and pf['model']=='iPhone18,3' and pf['runtime']=='27.3','actual native preflight')
  before=b.inventory(b.unblob(pf['before']),v);b.need(uid.lower() not in before and all(row['name']!=name for _,row in before.values()),'preexisting device identity')
  for key,state in (('created','Shutdown'),('booted','Booted')):
   rt,row=b.inventory(b.unblob(pf[key]),v)[uid.lower()]
   b.need(rt==b.RT and row.get('name')==name and row.get('deviceTypeIdentifier')==b.TYPE and row.get('state')==state and row.get('isAvailable') is True,'actual dedicated device state')
   if key=='booted':b.need(row.get('dataPath')==str(device),'actual boot data root mismatch')
  b.need(all(n.encode() not in b.unblob(pf['appsBefore']) for n in pins['apps']),'preexisting app in actual inventory')
  b.need(b.restore(x['seed'])==f.expected(kind,'launched'),'exact synthetic prelaunch seed mismatch')
  start=b.num(x['start']);finish=b.num(x['finish']);b.need(start<finish and (previous is None or previous<start),'actual sequential test chronology');previous=finish
  life.exact_tests(b.obj(b.unblob(x['tree'],1<<20)),b.obj(b.unblob(x['summary'],1<<20)),case,uid,name,start,finish)
  life.invocation(b.unblob(x['xctest'],16<<20),case,uid);results[kind]=b.replay(f,kind,x['rows'],start,finish,device,x['appExecutable'],x['seedProcess'],x['appContainer'])
  runner=b.uid(x['rows'][kind+'-launched']['state']['runnerContainer']);b.need(runner not in runners and runner not in containers and container not in runners,'distinct actual test runner/app containers across leases');runners.add(runner)
 raw=f.verify_sequence(results)
 return dict(classification='synthetic-native-purge-normal-stop-relaunch-observed-cleanup-confirmed',scope=life.SCOPE,productEvidence=False,recordingAttempted=False,visual='not-evaluated',crashConsistency='not-evaluated',checkpoints=8,strictCleanup=True,rawHashes=raw['rawHashes'])
def classify(root,run,commit,repo):
 repo=Path(repo).resolve();b.need(b.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact activation checkout')
 old=b.module(repo,OLD,SHA);return replay(repo,old.authenticated(root,run,commit))
def stage_transfer(repo,source,out):
 """Prepare only private flat D09 files, no age or network call."""
 source,out=map(lambda x:Path(x).resolve(),(source,out));b.need(source.is_dir() and not out.exists() and not out.is_relative_to(source) and not source.is_relative_to(out),'fresh disjoint transfer')
 h=b.modules(repo)[4];out.mkdir(mode=0o700)
 for n in sorted(ALLOWED):
  if os.path.lexists(source/n):h.store(out,out/n,h.read(source,source/n,32<<20),32<<20)
 b.need({'checks.json','run.log'}<={p.name for p in out.iterdir()}<=ALLOWED,'exact flat diagnostic transfer')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 print(b.canon(classify(a.authenticated_proof,a.run,a.commit,a.repo)).decode())
