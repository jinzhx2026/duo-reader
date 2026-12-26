"""Distinct D04 selected last-A collapse structural receipt; exact reviewed generic stream transport."""
import hashlib,json,math,os,re,subprocess as sp,tempfile,types
from pathlib import Path
VERSION='D04-COLLAPSE-1';KIND='selected-last-A-collapse-structural'
CASE='DuoReaderUITests/D04LastACollapseTests/testPhoneSelectedLastAArchiveClampsToUnfilteredGround'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
DIR='ci/d04-collapse-live-draft'
LIFE_SHA='11d2dc80767437358c29d88861ce5207796888b15dce515d04586e55d0a9acec'
TRANSPORT='ci/f04-native-receipt-draft/receipt.py';TRANSPORT_SHA='cc3362604b3e6f71c1f0254e8573a4d1c927640a08a1e1f0aa6215d53b7d83a1'
STAGES=('a-selected','a-archived','ground-unfiltered','ground-retained')
STATE={**{'d04-collapse-state-session.json':64<<10},**{'d04-collapse-state-'+n+'.json':9<<20 for n in STAGES},**{'d04-collapse-state-'+n+'.ack.json':4096 for n in STAGES}}
PASS={'source-manifest.json':2<<20,'generated-before.json':2<<20,'generated-after.json':2<<20,'generated-after-test.json':2<<20,'build-postcheck.json':64<<10,'filelists.json':16<<20,'decoder-build.json':4096,'decoder-execution.json':4096,'binary-pins.json':64<<10,'phone.json':4096,'displays.txt':64<<10,'record.log':4<<20,'xctest.log':32<<20,'01-d04-collapse.mp4':1<<30,'native-summary.json':2<<20,'native-tests.json':2<<20,'pts.txt':64<<20,'decoder.json':4096,'sample-check.json':64<<10,'coverage.json':64<<10,'cleanup.json':4096,'lifecycle.json':64<<10,**STATE}
FAIL={**PASS,'build.log':32<<20,'failure.json':4096}
REPORT_FIELDS={'version','kind','case','commit','scope','visualReview','syntheticFixture','filesImport','archivedOriginal','fixture','sourceSHA256','udid','name','checkpoints','original','sampleCheck','coverage','decoderBinarySHA256'}
SCOPE='d04-collapse-structural-only'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,d):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and sha(raw)==d and git(repo,'show','HEAD:'+n)==raw,'exact tracked D04 collapse support drift '+n);return raw
def load_life(repo):
 # Exact source from frozen D04 collapse lifecycle candidate, not F04 test or receipt.
 path=repo/DIR/'lifecycle.py';raw=exact(repo,DIR+'/lifecycle.py',LIFE_SHA)
 m=types.ModuleType('d04-collapse_receipt_lifecycle');m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def report_ok(r,commit):
 need(type(r) is dict and set(r)==REPORT_FIELDS and (r['version'],r['kind'],r['case'],r['commit'],r['scope'],r['visualReview'],r['syntheticFixture'],r['filesImport'],r['checkpoints'])==(VERSION,KIND,CASE,commit,SCOPE,'pending',True,'not-tested',4) and r['syntheticFixture'] is True and type(r['checkpoints']) is int and r['archivedOriginal']=='44104a459bf108e0e5584cca97e57bd4504d3cb144233d418986309e3ec3c47c' and type(r['fixture']) is str and r['fixture'].startswith('FiveRacks-'),'wrong D04 collapse structural report')
def path_for(n):return 'd04-collapse-state/'+n.removeprefix('d04-collapse-state-') if n in STATE else n
def transport(repo):
 # Same exact private generic transport with a distinct case and path mapping.
 # Only in-memory replacements of fixed replay-folder/scope literals. All
 # generic USTAR/member/stream/age/exception/rehash code remains exact.
 raw=exact(repo,TRANSPORT,TRANSPORT_SHA).decode()
 a="(output/'f04-state').mkdir(mode=0o700)";b="(output/'d04-collapse-state').mkdir(mode=0o700)"
 need(raw.count(a)==1,'exact transport output anchor');raw=raw.replace(a,b)
 a="return dict(result='native-pass',visualReview='pending',semanticReplay='verified',scope='structural-native-negative-only')";b="return dict(result='native-pass',visualReview='pending',semanticReplay='verified',scope='d04-collapse-structural-only')"
 # Old report predicate references that scope as tuple, actual replay result has keyword.
 need(raw.count(a)==1,'exact transport replay scope anchor');raw=raw.replace(a,b)
 m=types.ModuleType('d04-collapse_private_transport');m.__file__=str(repo/TRANSPORT);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 need(m.RECIPIENT==RECIPIENT,'exact receiver')
 for n,v in dict(VERSION=VERSION,KIND=KIND,CASE=CASE,STATE=STATE,PASS=PASS,FAIL=FAIL,path_for=path_for,report_ok=report_ok,evaluate=evaluate).items():setattr(m,n,v)
 return m
def num(x):need(type(x) in (int,float) and math.isfinite(x),'invalid event time');return x
def evaluate(repo,out,commit):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));need(Path.cwd().resolve()==repo and git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact checked out D04 collapse commit/root')
 r=transport(repo);r.private(out);need(not os.path.lexists(out/'failure.json'),'failure excludes positive');l=load_life(repo);mods=l.ui(repo);f=mods['host'];h=f.module(repo,f.PRIMITIVES,f.PRIMITIVES_SHA);p=mods['prepare']
 def raw(n):return r.disk(out,path_for(n),PASS[n])
 def read(n):return r.obj(raw(n))
 m=read('source-manifest.json')
 with tempfile.TemporaryDirectory(prefix='d04-collapse-source-verify-') as d:need(p.prepare(repo,Path(d).resolve()/'source')==m,'actual exact prepared source drift')
 life=read('lifecycle.json');need(set(life)=={'case','events','diagnosticCompleted','acceptance','name','udid'} and life['case']==CASE and life['diagnosticCompleted'] is True and life['acceptance']=='not-evaluated','actual D04 collapse incomplete')
 u=life['udid'];name=life['name'];need(h.uid(u)==u and name.startswith('DuoD04Collapse-'),'exact dedicated D04 collapse device');h.uid(name.removeprefix('DuoD04Collapse-'))
 ev=life['events'];names=('decoder-built','created','record-request','record-ready','test-start','test-exit','record-stop','state-original-replay')
 need(type(ev) is list and [e['event'] for e in ev]==list(names) and all(num(a['epoch'])<num(b['epoch']) for a,b in zip(ev,ev[1:])),'actual D04 collapse lifecycle')
 fields=[{'binarySHA256'},{'udid','name'},{'pid','codec','display'},set(),{'pid','case'},{'status'},{'original','pid','exitCode','controlledStop'},{'checkpoints','scope'}]
 need(all(set(e)=={'event','epoch'}|k for e,k in zip(ev,fields)),'actual D04 collapse event schema')
 need((ev[1]['udid'],ev[1]['name'])==(u,name) and ev[4]['case']==CASE and type(ev[5]['status']) is int and ev[5]['status']==0 and type(ev[7]['checkpoints']) is int and ev[7]['checkpoints']==4 and ev[7]['scope']==SCOPE,'actual event result')
 need(all(type(ev[i]['pid']) is int and ev[i]['pid']>0 for i in (2,4)) and ev[2]['pid']!=ev[4]['pid'] and ev[6]['pid']==ev[2]['pid'] and type(ev[6]['exitCode']) is int and ev[6]['exitCode']==0 and ev[6]['controlledStop'] is True,'actual child process identities/controlled stop')
 need(read('cleanup.json')==dict(cleanupConfirmed=True,created=True,udid=u,name=name),'actual D04 collapse cleanup unconfirmed')
 g=l.support(repo,'ci/archive-live-generated-v5-draft/generated.py');audit=g.load_audit(repo);previous=None
 for n,stage in (('generated-before.json','post-xcodegen'),('generated-after.json','post-xcodebuild'),('generated-after-test.json','post-xctest')):
  v=read(n);need(set(v)=={'version','stage','sourceSHA256','created','epoch','plists','pbx'} and v['version']=='D04-COLLAPSE-GENERATED-1' and v['stage']==stage and v['sourceSHA256']==sha(raw('source-manifest.json')) and v['created']==ev[1],'actual generated source/stage binding')
  t=num(v['epoch']);need((ev[6]['epoch']<=t<=ev[7]['epoch']) if stage=='post-xctest' else (ev[1]['epoch']<=t<=ev[2]['epoch']),'actual generated phase time')
  need(set(v['plists'])==set(g.EXPECTED),'exact generated plist paths')
  for k,b in v['plists'].items():g.plist_bytes(k,g.decode_blob(b,32768),audit)
  g.refs(g.decode_blob(v['pbx'],g.MAX_PBX))
  if previous is not None:need(previous['plists']==v['plists'] and previous['epoch']<=v['epoch'],'generated audit changed')
  if stage=='post-xctest':need(v['pbx']==previous['pbx'],'actual generated PBX post-native changed')
  previous=v
 phone=read('phone.json');need(phone==dict(udid=u,name=name,case=CASE,model='iPhone18,3',ios='27.3',display=l.panel(raw('displays.txt').decode()),pixels=[1206,2622]) and ev[2]['display']==phone['display'] and ev[2]['codec']=='hevc','actual D04 collapse phone/recording')
 need(raw('record.log').count(b'Recording started')==1,'actual recorder readiness missing/ambiguous')
 pins=read('binary-pins.json');need(set(pins)=={'apps','pluginSHA256','extensionSHA256','planSHA256','swiftFileLists'} and set(pins['apps'])=={f.BUNDLE,f.RUNNER} and all(h.digest(x) for x in (*pins['apps'].values(),pins['pluginSHA256'],pins['extensionSHA256'],pins['planSHA256'])),'actual binary pins')
 need(read('build-postcheck.json')==pins,'actual post-native build identity')
 need(l.replay_filelists(repo,m,pins['swiftFileLists'],read('filelists.json')),'actual raw compiler list replay')
 identity=read('d04-collapse-state-session.json');need(set(identity)=={'case','udid','name','since','binaries','pluginSHA256'} and identity==dict(case=CASE,udid=u,name=name,since=identity['since'],binaries=pins['apps'],pluginSHA256=pins['pluginSHA256']) and ev[1]['epoch']<=num(identity['since'])<=ev[2]['epoch'],'actual D04 collapse state session')
 r.private(out/'d04-collapse-state');need(sum(len(raw(n)) for n in STATE)<=48<<20,'private transported state total cap')
 replay=f.replay(h,out,identity);need(replay['checkpoints']==4 and replay['scope']=='actual-synthetic-local-last-A-archive-collapse' and replay['filesImport']=='not-tested' and replay['archivedOriginal']==mods['state'].A,'actual D04 collapse state replay')
 tree=l.support(repo,'ci/archive-live-generated-v5-draft/structural.py');tree.CASE=CASE;summary=read('native-summary.json')
 tree.actual_tests(raw('native-tests.json'),summary,phone);l.invocation(raw('xctest.log'),u)
 start=num(summary['startTime']);finish=num(summary['finishTime']);need(ev[4]['epoch']-2<=start<finish<=ev[5]['epoch']+2 and all(start-2<=t<=cap<=ack<=finish+2 for t,cap,ack in replay['checkpointEpochs'].values()),'actual test/ACK time binding')
 o=l.original_adapter(repo,h);db=read('decoder-build.json');exe=read('decoder-execution.json');ledger=raw('pts.txt')
 need(set(db)=={'sourceSHA256','binarySHA256','started','finished','toolchain','architecture'} and db['sourceSHA256']==sha(o.decoder_source(repo)) and h.digest(db['binarySHA256']) and db['binarySHA256']==ev[0]['binarySHA256'] and db['toolchain']==l.TOOLCHAIN and db['architecture']=='arm64' and num(db['started'])<=num(db['finished'])<=ev[0]['epoch']<ev[1]['epoch'],'actual precompiled decoder identity')
 need(set(exe)=={'sourceSHA256','binarySHA256','started','finished','original','ledgerSHA256'} and exe['sourceSHA256']==db['sourceSHA256'] and exe['binarySHA256']==db['binarySHA256'] and exe['original']==ev[6]['original'] and exe['ledgerSHA256']==sha(ledger) and ev[6]['epoch']<=num(exe['started'])<=num(exe['finished'])<=ev[7]['epoch'],'actual decoder execution binding')
 sample=o.verify_samples(repo,out,recorded_identity=ev[6]['original']);need(sample==read('sample-check.json'),'strict original sample report mismatch')
 window=l.coverage(o.rows(ledger),ev,replay['checkpointEpochs']);need(window==read('coverage.json'),'actual original full-span report mismatch')
 return dict(version=VERSION,kind=KIND,case=CASE,commit=commit,scope=SCOPE,visualReview='pending',syntheticFixture=True,filesImport='not-tested',archivedOriginal=replay['archivedOriginal'],fixture=replay['fixture'],sourceSHA256=sha(raw('source-manifest.json')),udid=u,name=name,checkpoints=4,original=ev[6]['original'],sampleCheck=sample,coverage=window,decoderBinarySHA256=db['binarySHA256'])
def replay(repo,stream,run,commit):return transport(Path(repo).resolve()).replay(repo,stream,run,commit)
