"""Synthetic metadata and exact source/lifecycle wiring, no native execution."""
import io,json,os,plistlib,shutil,struct,subprocess as sp,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import lifecycle as l,receipt as r
REPO=Path(sys.argv.pop(1)).resolve()
class T(unittest.TestCase):
 def test_exact_source_and_generated_scope(self):
  mods=l.ui(REPO);self.assertEqual(mods['prepare'].CASE,l.CASE)
  with tempfile.TemporaryDirectory() as d:
   build=Path(d).resolve()/'build';m=mods['prepare'].prepare(REPO,build);l.source_scope(REPO,build,m)
   g=l.support(REPO,'ci/archive-live-generated-v5-draft/generated.py');audit=g.load_audit(REPO)
   for n,v in audit.EXPECTED.items():(build/n).write_bytes(audit.canonical(v))
   pbx=build/'DuoReader.xcodeproj/project.pbxproj';pbx.parent.mkdir();pbx.write_bytes(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;')
   self.assertEqual(set(l.source_scope(REPO,build,m,True)['plists']),set(g.EXPECTED))
   (build/'Config/unknown').write_bytes(b'x')
   with self.assertRaises(ValueError):l.source_scope(REPO,build,m,True)
 def test_span_static_vfr_allowed_short_or_duplicate_rejects(self):
  events=[dict(event=n,epoch=t) for n,t in zip(('decoder-built','created','record-request','record-ready','test-start','test-exit','record-stop'),(90,100,110,111,112,130,131))]
  times={n:(113+i*2,113+i*2+.1,113+i*2+.2) for i,n in enumerate(r.STAGES)}
  out=l.coverage([0,10,20],events,times);self.assertEqual(out['span'],20);self.assertIn(0,out['optionalStableSampleCounts'].values());self.assertEqual(out['visual'],'not-evaluated')
  for pts in ([0,10,10,20],[0,2],[0,100]):
   with self.assertRaises(ValueError):l.coverage(pts,events,times)
  times[r.STAGES[-1]]=(150,151,152)
  with self.assertRaises(ValueError):l.coverage([0,10,20],events,times)
 def test_precompile_exact_decoder_and_owned_stop_synthetic_only(self):
  from unittest.mock import patch
  mods=l.ui(REPO);f=mods['host'];h=f.module(REPO,f.PRIMITIVES,f.PRIMITIVES_SHA);o=l.original_adapter(REPO,h)
  src=o.decoder_source(REPO);self.assertIn(b'"01-d04-consumer"',src);self.assertIn(b'kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange',src)
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d).resolve()/'decoder'
   def compiler(args,**kwargs):
    self.assertEqual(args[:3],['xcrun','swiftc','-O']);exe=Path(args[-1]);exe.write_bytes(b'synthetic executable');exe.chmod(0o700)
   with patch.object(l.sp,'run',side_effect=compiler),patch.object(l,'command',return_value='arm64'):
    record=l.precompile(REPO,folder,h,o)
   self.assertEqual(record['binarySHA256'],l.sha(b'synthetic executable'));self.assertEqual(record['sourceSHA256'],l.sha(src))
   (folder/'decode').write_bytes(b'changed')
   with self.assertRaisesRegex(ValueError,'precompiled decoder/original drift'):l.decode(REPO,folder,folder,h,o,record,{})
  class Proc:
   pid=123
   def poll(self):return None
   def wait(self,timeout):return 0
  with patch.object(l.os,'killpg') as kill:self.assertEqual(l.controlled_stop(Proc()),123);kill.assert_called_once()
  with patch.object(l.os,'killpg',side_effect=ProcessLookupError):
   with self.assertRaisesRegex(ValueError,'signal not delivered'):l.controlled_stop(Proc())
 def test_failure_only_transport_flattened_raw_state(self):
  t=r.transport(REPO);self.assertEqual(t.VERSION,r.VERSION)
  with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as x:
   out=Path(d).resolve();(out/'d04-consumer-state').mkdir(mode=0o700);v=out/'d04-consumer-state/b-selected.json';v.write_bytes(b'raw synthetic');v.chmod(0o600)
   stream=io.BytesIO();manifest=t.pack(out,stream,'123','a'*40,reason='lifecycle-incomplete');stream.seek(0)
   dest=Path(x).resolve();self.assertEqual(t.check(stream,'123','a'*40,output=dest),(manifest,None));self.assertEqual((dest/'d04-consumer-state/b-selected.json').read_bytes(),b'raw synthetic')
   stream.seek(0);self.assertEqual(t.replay(REPO,stream,'123','a'*40)['semanticReplay'],'not-claimed')
 def synthetic(self,repo,out,life):
  mods=life.ui(repo);s=mods['state'];f=mods['host'];h=f.module(repo,f.PRIMITIVES,f.PRIMITIVES_SHA);o=life.original_adapter(repo,h);g=life.support(repo,'ci/archive-live-generated-v5-draft/generated.py');audit=g.load_audit(repo)
  def put(n,v):
   p=out/n;p.write_bytes(v if type(v) is bytes else life.canonical(v));p.chmod(0o600)
  rows,manifest=mods['prepare'].render(repo);put('source-manifest.json',manifest)
  u=str(uuid.uuid4()).upper();name='DuoD04Consumer-'+str(uuid.uuid4());pins=dict(apps={f.BUNDLE:'a'*64,f.RUNNER:'b'*64},pluginSHA256='c'*64,extensionSHA256='f'*64,planSHA256='d'*64)
  root=out.parent/'build';changed=set(manifest['latest36'])|set(manifest['diagnosticDelta']);lists={};raw_lists={}
  for target,prefix in (('DuoReader','DuoReader/'),('DuoReaderUITests','DuoReaderUITests/')):
   raw=b'\n'.join(sorted(os.fsencode(str(root/n)) for n in changed if n.startswith(prefix)))+b'\n';digest=life.sha(raw)
   lists[target]=dict(required=35 if target=='DuoReader' else 2,matchingFileSHA256=[digest]);raw_lists[target]={digest:g.blob(raw)}
  pins['swiftFileLists']=lists;put('binary-pins.json',pins);put('build-postcheck.json',pins);put('filelists.json',dict(buildRoot=str(root),targets=raw_lists))
  phone=dict(udid=u,name=name,case=life.CASE,model='iPhone18,3',ios='27.3',display='0',pixels=[1206,2622]);put('phone.json',phone);put('displays.txt',b'(0) LCD:\n Screen Type: Integrated\n Screen ID: 0\n Pixel Size: {1206,2622}\n')
  put('record.log',b'Recording started\n');put('cleanup.json',dict(cleanupConfirmed=True,created=True,udid=u,name=name))
  events=[dict(event='decoder-built',epoch=90,binarySHA256='e'*64),dict(event='created',epoch=100,udid=u,name=name),dict(event='record-request',epoch=110,pid=10,codec='hevc',display='0'),dict(event='record-ready',epoch=111),dict(event='test-start',epoch=112,pid=11,case=life.CASE),dict(event='test-exit',epoch=130,status=0)]
  plists={k:g.blob(audit.canonical(v)) for k,v in audit.EXPECTED.items()};pbx=g.blob(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;')
  for n,stage,epoch in (('generated-before.json','post-xcodegen',101),('generated-after.json','post-xcodebuild',102),('generated-after-test.json','post-xctest',132)):put(n,dict(version='D04-CONSUMER-GENERATED-1',stage=stage,sourceSHA256=life.sha(life.canonical(manifest)),created=events[1],epoch=epoch,plists=plists,pbx=pbx))
  # Deliberate metadata-only original test fixture; no real compressed frames or native decode.
  def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
  def full(k,v):return box(k,b'\0'*4+v)
  visual=bytearray(78);struct.pack_into('>HH',visual,24,1206,2622)
  table=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',visual))+full(b'stsz',struct.pack('>II',1,3))+full(b'stts',struct.pack('>III',1,3,6000))
  mdhd=full(b'mdhd',struct.pack('>IIII',0,0,600,18000)+b'\0'*4);handler=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12)
  put('01-d04-consumer.mp4',box(b'mdat',b'xxx')+box(b'moov',box(b'trak',box(b'mdia',mdhd+handler+box(b'minf',box(b'stbl',table))))))
  identity=o.identity(out);events.extend([dict(event='record-stop',epoch=131,original=identity,pid=10,exitCode=0,controlledStop=True),dict(event='state-original-replay',epoch=135,checkpoints=5,scope=r.SCOPE)])
  put('lifecycle.json',dict(case=life.CASE,events=events,diagnosticCompleted=True,acceptance='not-evaluated',name=name,udid=u))
  source=life.sha(o.decoder_source(repo));ledger=b'01-d04-consumer 0 0\n01-d04-consumer 1 10\n01-d04-consumer 2 20\nDECODED 01-d04-consumer 3 maxGap 10 codec hevc\n'
  put('pts.txt',ledger);put('decoder-build.json',dict(sourceSHA256=source,binarySHA256='e'*64,started=85,finished=89,toolchain=life.TOOLCHAIN,architecture='arm64'))
  put('decoder.json',dict(sourceSHA256=source,original=identity,ledgerSHA256=life.sha(ledger),toolchain=life.TOOLCHAIN,architecture='arm64'))
  put('decoder-execution.json',dict(sourceSHA256=source,binarySHA256='e'*64,started=132,finished=134,original=identity,ledgerSHA256=life.sha(ledger)))
  put('sample-check.json',o.verify_samples(repo,out,recorded_identity=identity))
  counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
  put('native-summary.json',dict(result='Passed',totalTestCount=1,startTime=112,finishTime=129,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=u,deviceName=name,modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator'))]))
  put('native-tests.json',dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=life.CASE.split('/',1)[1],result='Passed')])]))
  log=f"/Applications/Xcode.app/Contents/Developer/usr/bin/xcodebuild test-without-building -xctestrun /build/DuoReader_iphonesimulator27.3-arm64.xctestrun -destination 'platform=iOS Simulator,id={u}' -parallel-testing-enabled NO -resultBundlePath /private/Phone.xcresult -only-testing:{life.CASE}\nTest Case '-[DuoReaderUITests.D04ConsumerPurgeTests testPhoneSelectedBArchivePurgeClearsAndRetainsA]' started.\nTest Case '-[DuoReaderUITests.D04ConsumerPurgeTests testPhoneSelectedBArchivePurgeClearsAndRetainsA]' passed (17 seconds).\n"
  put('xctest.log',log.encode())
  root=out/'d04-consumer-state';root.mkdir(mode=0o700);put('d04-consumer-state/session.json',dict(case=life.CASE,udid=u,name=name,since=109,binaries=pins['apps'],pluginSHA256=pins['pluginSHA256']))
  groups=[dict(id=s.GROUPS[x][0],name=s.GROUPS[x][1],words=[]) for x in (s.A,s.B)]
  fixture='FiveRacks-'+str(uuid.uuid4());session='d04-consumer-'+str(uuid.uuid4());times={}
  for i,stage in enumerate(s.STAGES):
   live=[s.expected(s.A),s.expected(s.B)] if stage=='b-selected' else [s.expected(s.A)]
   removed=[dict(book=s.expected(s.B),position=1,batch=str(uuid.uuid4()))] if stage=='b-archived' else []
   originals={id+'.txt':s.ORIGINALS[id] for id in ((s.A,s.B) if stage in ('b-selected','b-archived') else (s.A,))}
   snap=s.snapshot(s.canonical(dict(volumes=live,removed=removed,groups=groups,automatic=True)),originals)
   t=113+i*2;nonce=str(uuid.uuid4());req=s.canonical(dict(name=stage,nonce=nonce,time=str(t)))
   v=dict(stage=stage,session=session,fixture=fixture,request=s.blob(req),requestEpoch=t,requestMtime=t,observedAt=t+.1,snapshot=snap)
   put('d04-consumer-state/'+stage+'.json',v);put('d04-consumer-state/'+stage+'.ack.json',dict(stage=stage,stateSHA256=s.sha(s.canonical(v)),ack=s.blob(nonce.encode()),observedAt=t+.2));times[stage]=(t,t+.1,t+.2)
  put('coverage.json',life.coverage(o.rows(ledger),events,times))
 def test_exact_distinct_structural_transport_and_replay(self):
  with tempfile.TemporaryDirectory() as d:
   top=Path(d).resolve();repo=top/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(repo)],check=True)
   def git(*a):return l.git(repo,*a).decode().strip()
   git('checkout','-q','--detach',l.UI_FREEZE)
   folder=repo/r.DIR;folder.mkdir(parents=True)
   for n in ('lifecycle.py','receipt.py','run.py'):shutil.copyfile(Path(__file__).with_name(n),folder/n)
   git('add','--',r.DIR);git('-c','user.name=Offline D04 consumer','-c','user.email=offline@example.invalid','commit','-qm','offline D04 consumer lifecycle candidate only');commit=git('rev-parse','HEAD')
   old=Path.cwd();os.chdir(repo)
   try:
    out=top/'private';out.mkdir(mode=0o700);life=r.load_life(repo);self.synthetic(repo,out,life)
    t=r.transport(repo);report=r.evaluate(repo,out,commit);self.assertTrue(report['syntheticFixture']);self.assertEqual(report['filesImport'],'not-tested');self.assertEqual(report['survivor'],'44104a459bf108e0e5584cca97e57bd4504d3cb144233d418986309e3ec3c47c');self.assertEqual(report['visualReview'],'pending')
    stream=io.BytesIO();m=t.pack(out,stream,'123',commit,report=report);stream.seek(0)
    self.assertEqual(t.replay(repo,stream,'123',commit),dict(result='native-pass',visualReview='pending',semanticReplay='verified',scope=r.SCOPE))
    self.assertEqual(m['version'],r.VERSION)
    filelists=out/'filelists.json';proof=json.loads(filelists.read_bytes());pins=json.loads((out/'binary-pins.json').read_bytes());manifest=json.loads((out/'source-manifest.json').read_bytes());g=life.support(repo,'ci/archive-live-generated-v5-draft/generated.py')
    self.assertTrue(life.replay_filelists(repo,manifest,pins['swiftFileLists'],proof))
    entries=proof['targets']['DuoReader'];digest=next(iter(entries));raw=g.decode_blob(entries.pop(digest),2<<20)
    first=raw.splitlines()[0];wrong=raw.replace(first,first+b'.disabled',1);wid=life.sha(wrong);entries[wid]=g.blob(wrong);pins['swiftFileLists']['DuoReader']['matchingFileSHA256']=[wid]
    with self.assertRaisesRegex(ValueError,'exact compiler list membership'):life.replay_filelists(repo,manifest,pins['swiftFileLists'],proof)
    path=out/'decoder-build.json';db=json.loads(path.read_bytes());db['binarySHA256']='f'*64;path.write_bytes(l.canonical(db))
    with self.assertRaisesRegex(ValueError,'precompiled decoder identity'):r.evaluate(repo,out,commit)
   finally:os.chdir(old)
if __name__=='__main__':unittest.main()
