"""Native-free actual source and synthetic private metadata replay, never evidence."""
import io,json,os,plistlib,shutil,struct,subprocess as sp,sys,tempfile,unittest,uuid
from pathlib import Path
import prepare as p,state as s,host as h,lifecycle as l,receipt as q
REPO=Path(sys.argv.pop(1)).resolve()
def state_raw(i,container,fixture,key):
 orig='样本\n仅供楼层定位'.encode();cat=s.canonical(dict(volumes=[dict(id=format(99,'064x'),title='第五架校验册',author='目录测试',file='sample99.txt',hints=orig.decode(),group='tech',manual=True)]))
 record=s.canonical(dict(page=0,visited=[0],bookmarks=[]));prefs={k:record for k in s.BOOKS[:0 if i<2 else 1 if i<4 else 2]}
 if i>=2:prefs[key]=s.canonical(dict(favorites=[],recent=[s.BOOKS[j] for j in s.ORDERS[i]]))
 return s.canonical(dict(container=container,fixture=fixture,prefs=s.blob(plistlib.dumps(prefs)),catalog=s.blob(cat),original=s.blob(orig)))
def ids():return str(uuid.uuid4()).upper(),'FiveRacks-'+str(uuid.uuid4()),'test.recents.'+str(uuid.uuid4())
def marker_log(repo,times):
 r=l.module(repo,p.DIR+'/replay.py',p.PINS['replay.py']);out=[];previous=112.1
 for kind,item in r.SEQUENCE:
  if kind=='D01_CARDS':
   t=times[item][0]-.2;order=r.STAGES[item];fallback=item.startswith('fallback-');width=61 if fallback else 70
   row=dict(stage=item,epoch=t,window=[0,0,402,874],management=[10,700,44,44],floorButton=[62,700,64 if fallback else 80,44],fallback=fallback,cards=[])
   x=row['floorButton'][0]+row['floorButton'][2]+6
   for n in order:row['cards'].append(dict(sample=n,id=f'volume-{n}',rect=[x,700,width,44]));x+=width+3
   previous=times[item][-1]
  elif kind=='D01_FLOOR':
   previous+=.1;row=dict(epoch=previous,floor=item[0],ascend=item[1])
  else:
   previous+=.1;row=dict(epoch=previous,sample=item)
   if kind=='D01_READ':row['page']=1
  out.append(kind+' '+s.canonical(row).decode())
 return ('\n'.join(out)+'\n').encode()
class T(unittest.TestCase):
 def test_exact_source_and_generated(self):
  life=l.load(REPO)
  with tempfile.TemporaryDirectory() as d:
   build=Path(d).resolve()/'build';m=p.prepare(REPO,build);life.source_scope(REPO,build,m)
   self.assertEqual(len(m['sourceSHA256']),132);self.assertEqual(p.sha(p.canonical(m['changed'])),'67e64f37671e06efd5aad2729326e86c5326d230503df5e4e8fed3c280243e7b')
   data=(build/p.TEST).read_bytes();self.assertEqual(p.sha(data),'09e198626422af2fda967dd42bef1aea6deb54098e4ece9dea032a4eed7762a2');self.assertNotIn(b'UserDefaults',data);self.assertIn(b'try checkpoint(stage)',data)
   g=life.support(REPO,'ci/archive-live-generated-v5-draft/generated.py');audit=g.load_audit(REPO)
   for n,v in audit.EXPECTED.items():(build/n).write_bytes(audit.canonical(v))
   pbx=build/'DuoReader.xcodeproj/project.pbxproj';pbx.parent.mkdir();pbx.write_bytes(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;')
   self.assertEqual(set(life.source_scope(REPO,build,m,True)['plists']),set(g.EXPECTED))
   (build/'Config/unknown').write_bytes(b'x')
   with self.assertRaises(ValueError):life.source_scope(REPO,build,m,True)
 def test_state_prefix_and_changed_history(self):
  a=ids();rows={}
  for i,n in enumerate(s.STAGES):
   raw=state_raw(i,*a);rows[n]=dict(mode=n,snapshot=s.snapshot(raw));self.assertEqual(s.validate_prefix(rows)['checkpoints'],i+1)
  rows[s.STAGES[-1]]['snapshot']['order']=[0]
  with self.assertRaises(ValueError):s.validate_prefix(rows)
  raw=s.obj(state_raw(4,*a));prefs=plistlib.loads(s.unblob(raw['prefs']));prefs['library.personalShelf.v1']=b'bad';raw['prefs']=s.blob(plistlib.dumps(prefs))
  with self.assertRaises(ValueError):s.snapshot(s.canonical(raw))
  raw=s.obj(state_raw(4,*a));raw['original']=s.blob(b'changed')
  with self.assertRaises(ValueError):s.snapshot(s.canonical(raw))
 def test_actual_marker_span_and_strict_compiler_metadata(self):
  life=l.load(REPO);times={n:(113+i*3,113+i*3+.1,113+i*3+.2) for i,n in enumerate(s.STAGES)}
  log=marker_log(REPO,times);self.assertEqual(l.ui_report(REPO,log,times)['realSampleOpens'],[0,1,0]);events=[dict(event=n,epoch=t) for n,t in zip(('decoder-built','created','record-request','record-ready','test-start','test-exit','record-stop'),(90,100,110,111,112,136,137))]
  self.assertEqual(life.coverage([0,15,25],events,times)['span'],25)
  for pts in ([0,10,10,25],[0,2],[2,15,27]):
   with self.assertRaises(ValueError):life.coverage(pts,events,times)
  with self.assertRaises(ValueError):l.ui_report(REPO,log.replace(b'D01_READ',b'D01_SKIPPED',1),times)
  _,m=p.render(REPO);v=compiler(m);self.assertTrue(l.replay_filelists(REPO,m['changed'],v))
  for target,blobs in v['targets'].items():
   raw=s.unblob(next(iter(blobs.values())));new=raw.replace(b'.swift',b'.swift.disabled');d=s.sha(new);v['targets'][target]={d:s.blob(new)};v['summary'][target]['matchingFileSHA256']=[d];break
  with self.assertRaises(ValueError):l.replay_filelists(REPO,m['changed'],v)
 def test_isolated_private_metadata_receipt(self):
  with tempfile.TemporaryDirectory() as td:
   top=Path(td).resolve();repo=top/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(repo)],check=True)
   def git(*a):return p.git(repo,*a).decode().strip()
   git('checkout','-q','--detach',p.FREEZE);folder=repo/q.DIR;folder.mkdir()
   for n in ('prepare.py','host.py','state.py','lifecycle.py','receipt.py','run.py','test_native.py'):shutil.copyfile(Path(__file__).with_name(n),folder/n)
   git('add','--',q.DIR);git('-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','isolated D01 source-only test');commit=git('rev-parse','HEAD')
   # Fresh subprocess imports only the actual pinned package from the detached synthetic commit.
   sp.run([sys.executable,'-B',str(folder/'test_native.py'),str(repo),'--private-synthetic',str(top/'private'),commit],cwd=repo,check=True,timeout=180)
def compiler(m):
 root='/private/build';result=dict(buildRoot=root,summary={},targets={})
 for t,prefix in (('DuoReader','DuoReader/'),('DuoReaderUITests','DuoReaderUITests/')):
  rows=[root+'/'+n for n in m['changed'] if n.startswith(prefix)];raw=('\n'.join(rows)+'\n').encode();d=s.sha(raw);result['summary'][t]=dict(required=len(rows),matchingFileSHA256=[d]);result['targets'][t]={d:s.blob(raw)}
 return result
def synthetic(repo,out,commit):
 out.mkdir(mode=0o700);receipt=q.load(repo);life=receipt.load_life(repo);mods=life.ui(repo);f=mods['host'];h=f.module(repo,f.PRIMITIVES,f.PRIMITIVES_SHA);o=life.original_adapter(repo,h);g=life.support(repo,'ci/archive-live-generated-v5-draft/generated.py');audit=g.load_audit(repo)
 def put(n,v):
  t=out/n;t.write_bytes(v if type(v) is bytes else life.canonical(v));t.chmod(0o600)
 rows,m=p.render(repo);put('source-manifest.json',m)
 u=str(uuid.uuid4()).upper();name='DuoD01-'+str(uuid.uuid4());pins=dict(apps={f.BUNDLE:'a'*64,f.RUNNER:'b'*64},pluginSHA256='c'*64,planSHA256='d'*64,shareSHA256='f'*64,filelists=compiler(m));put('binary-pins.json',pins)
 phone=dict(udid=u,name=name,case=life.CASE,model='iPhone18,3',ios='27.3',display='0',pixels=[1206,2622]);put('phone.json',phone);put('displays.txt',b'(0) LCD:\n Screen Type: Integrated\n Screen ID: 0\n Pixel Size: {1206,2622}\n')
 put('record.log',b'Recording started\n');put('cleanup.json',dict(cleanupConfirmed=True,created=True,udid=u,name=name))
 events=[dict(event='decoder-built',epoch=90,binarySHA256='e'*64),dict(event='created',epoch=100,udid=u,name=name),dict(event='record-request',epoch=110,pid=10,codec='hevc',display='0'),dict(event='record-ready',epoch=111),dict(event='test-start',epoch=112,pid=11,case=life.CASE),dict(event='test-exit',epoch=136,status=0)]
 plists={k:g.blob(audit.canonical(v)) for k,v in audit.EXPECTED.items()};pbx=g.blob(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;')
 for n,stage,epoch in (('generated-before.json','post-xcodegen',101),('generated-after.json','post-xcodebuild',102)):put(n,dict(version='D01-GENERATED-1',stage=stage,sourceSHA256=life.sha(life.canonical(m)),created=events[1],epoch=epoch,plists=plists,pbx=pbx))
 # Metadata-only original fixture. No actual video or compressed frames.
 def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
 def full(k,v):return box(k,b'\0'*4+v)
 visual=bytearray(78);struct.pack_into('>HH',visual,24,1206,2622)
 table=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',visual))+full(b'stsz',struct.pack('>II',1,3))+full(b'stts',struct.pack('>III',1,3,7800))
 mdhd=full(b'mdhd',struct.pack('>IIII',0,0,600,23400)+b'\0'*4);handler=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12)
 put('01-d01.mp4',box(b'mdat',b'xxx')+box(b'moov',box(b'trak',box(b'mdia',mdhd+handler+box(b'minf',box(b'stbl',table))))))
 original=o.identity(out);events.extend([dict(event='record-stop',epoch=137,original=original,pid=10,exitCode=0,controlledStop=True),dict(event='state-original-replay',epoch=142,checkpoints=8,scope=receipt.SCOPE)])
 put('lifecycle.json',dict(case=life.CASE,events=events,diagnosticCompleted=True,acceptance='not-evaluated',name=name,udid=u))
 source=life.sha(o.decoder_source(repo));ledger=b'01-d01 0 0\n01-d01 1 13\n01-d01 2 26\nDECODED 01-d01 3 maxGap 13 codec hevc\n'
 put('pts.txt',ledger);put('decoder-build.json',dict(sourceSHA256=source,binarySHA256='e'*64,started=85,finished=89,toolchain=life.TOOLCHAIN,architecture='arm64'))
 put('decoder.json',dict(sourceSHA256=source,original=original,ledgerSHA256=life.sha(ledger),toolchain=life.TOOLCHAIN,architecture='arm64'));put('decoder-execution.json',dict(sourceSHA256=source,binarySHA256='e'*64,started=138,finished=141,original=original,ledgerSHA256=life.sha(ledger)))
 put('sample-check.json',o.verify_samples(repo,out,recorded_identity=original))
 counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
 put('native-summary.json',dict(result='Passed',totalTestCount=1,startTime=112,finishTime=135,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=u,deviceName=name,modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator'))]))
 put('native-tests.json',dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=life.CASE.split('/',1)[1],result='Passed')])]))
 times={n:(113+i*3,113+i*3+.1,113+i*3+.2) for i,n in enumerate(s.STAGES)}
 log=f"/Applications/Xcode.app/Contents/Developer/usr/bin/xcodebuild test-without-building -xctestrun /build/DuoReader_iphonesimulator27.3-arm64.xctestrun -destination 'platform=iOS Simulator,id={u}' -parallel-testing-enabled NO -resultBundlePath /private/Phone.xcresult -only-testing:{life.CASE}\nTest Case '-[DuoReaderUITests.D01RecentFallbackUITests testPhoneFallbackFourAndActualTwoRecentNoFill]' started.\n".encode()+marker_log(repo,times)+b"Test Case '-[DuoReaderUITests.D01RecentFallbackUITests testPhoneFallbackFourAndActualTwoRecentNoFill]' passed (23 seconds).\n"
 put('xctest.log',log)
 root=out/'d01-state';root.mkdir(mode=0o700);put('d01-state/session.json',dict(case=life.CASE,udid=u,name=name,since=109,binaries=pins['apps'],pluginSHA256=pins['pluginSHA256']))
 a=ids();session='d01-history-'+str(uuid.uuid4())
 for i,n in enumerate(s.STAGES):
  t,cap,ack=times[n];nonce=str(uuid.uuid4());req=s.canonical(dict(name=n,nonce=nonce,time=str(t),mode=n));raw=state_raw(i,*a)
  v=dict(stage=n,session=session,request=s.blob(req),requestEpoch=t,requestMtime=t,observedAt=cap,prefs=s.blob(raw),state=dict(mode=n,snapshot=s.snapshot(raw)))
  put('d01-state/'+n+'.json',v);put('d01-state/'+n+'.ack.json',dict(stage=n,stateSHA256=s.sha(s.canonical(v)),ack=s.blob(nonce.encode()),observedAt=ack))
 put('coverage.json',life.coverage(o.rows(ledger),events,times))
 report=receipt.evaluate(repo,out,commit);assert report['routeClaim']=='two-sample-live-recents-only' and report['visualReview']=='pending'
 transport=receipt.transport(repo);stream=io.BytesIO();manifest=transport.pack(out,stream,'123',commit,report=report);stream.seek(0)
 assert transport.replay(repo,stream,'123',commit)==dict(result='native-pass',visualReview='pending',semanticReplay='verified',scope=receipt.SCOPE) and manifest['version']==receipt.VERSION
 # A coherently modified raw history checkpoint with its ACK hash is still rejected via independent evaluation.
 record=out/'d01-state/fallback-after-clear.json';v=s.obj(record.read_bytes());raw=s.obj(s.unblob(v['prefs'],4<<20));prefs=plistlib.loads(s.unblob(raw['prefs']));key=next(k for k in prefs if k.startswith('test.recents.'));prefs[key]=s.canonical(dict(favorites=[],recent=[s.BOOKS[0]]));raw['prefs']=s.blob(plistlib.dumps(prefs));raw=s.canonical(raw);v['prefs']=s.blob(raw);v['state']['snapshot']=s.snapshot(raw);record.write_bytes(s.canonical(v))
 a=out/'d01-state/fallback-after-clear.ack.json';b=s.obj(a.read_bytes());b['stateSHA256']=s.sha(record.read_bytes());a.write_bytes(s.canonical(b))
 try:receipt.evaluate(repo,out,commit)
 except ValueError:pass
 else:raise AssertionError('changed raw history accepted')
 # Failed result has no native pass or visual claim.
 fail=out.parent/'failed';fail.mkdir(mode=0o700);(fail/'record.log').write_bytes(b'synthetic failure');(fail/'record.log').chmod(0o600);stream=io.BytesIO();transport.pack(fail,stream,'123',commit,reason='lifecycle-incomplete');stream.seek(0)
 assert transport.replay(repo,stream,'123',commit)['semanticReplay']=='not-claimed'
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--private-synthetic':synthetic(REPO,Path(sys.argv[2]),sys.argv[3])
 else:unittest.main()
