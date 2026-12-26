"""Actual source reconstruction and complete synthetic metadata-only A08 binding/transport negatives."""
import contextlib,copy,importlib.util,io,json,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name).resolve()/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.root)],check=True);sp.run(['git','-C',str(cls.root),'checkout','-q','--detach',PARENT],check=True);folder=cls.root/'ci/a08-direct-native-draft';folder.mkdir(exist_ok=True)
    for n in ('README.md','capture.py','receipt.py','run.sh','seal.sh','test_runner.py'):shutil.copyfile(HERE/n,folder/n)
    if sp.check_output(['git','-C',str(cls.root),'status','--porcelain','--untracked-files=all','--',str(folder)]):sp.run(['git','-C',str(cls.root),'add','--',str(folder)],check=True);sp.run(['git','-C',str(cls.root),'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','offline A08 native source only'],check=True)
    cls.ref=sp.check_output(['git','-C',str(cls.root),'rev-parse','HEAD']).decode().strip();cls.previous=Path.cwd();os.chdir(cls.root);sys.path.insert(0,str(cls.root/'ci'));import test_d09_original_gate as f;cls.f=f
    def load(n):s=importlib.util.spec_from_file_location('a08_test_'+n,folder/(n+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
    cls.c=load('capture');cls.r=load('receipt');cls.source=cls.c.expected_source(cls.root,cls.ref)
 @classmethod
 def tearDownClass(cls):os.chdir(cls.previous);cls.tmp.cleanup()
 def metadata(self,out,spans=(79,79)):
    c=self.c;g=c.generated_module(self.root);audit=g.load_audit(self.root);src=c.canonical(self.source);(out/'source-manifest.json').write_bytes(src);before=dict(plists={n:g.blob(audit.canonical(x)) for n,x in audit.EXPECTED.items()},pbx=g.blob(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = "Config/Share.plist"; A08DirectEntryUITests.swift'));br=c.canonical(before);(out/'generated-before.json').write_bytes(br);required=c.required_paths(self.root,self.ref,set(self.source['paths']));filelists={n:g.blob(('\n'.join(str(self.root)+'/'+x for x in rows)+'\n').encode()) for n,rows in required.items()};build=dict(version='A08-BUILD-1',case=c.CASE,commit=self.ref,sourceSHA256=c.sha(src),sourceRoot=str(self.root),beforeSHA256=c.sha(br),after=before,binaries={n:'b'*64 for n in ('com.jin.duoreader','com.jin.duoreader.uitests.xctrunner','com.jin.duoreader.uitests','com.jin.duoreader.share')},planSHA256='c'*64,required=required,filelists=filelists);buildraw=c.canonical(build);(out/'build-pins.json').write_bytes(buildraw)
    uid='AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA';identity=dict(uuid=uid.lower(),runtime=c.RUNTIME,experiment=c.EXPERIMENT);phone=dict(udid=uid,name='PhoneLayout',case=c.CASE,model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',runtime=c.RUNTIME,ios='27.3',state='Booted',display='1',pixels=[1206,2622]);(out/'phone.json').write_bytes(c.canonical(phone));tool=b'Xcode 27.3\nBuild version 27C47\n27.3\n';(out/'toolchain.txt').write_bytes(tool);(out/'displays.txt').write_text(self.f.MAP);counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0);device=dict(deviceId=uid,deviceName='PhoneLayout',modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator');(out/'summary.json').write_bytes(c.canonical(dict(result='Passed',totalTestCount=1,startTime=90,finishTime=400,devicesAndConfigurations=[dict(device=device,**counts)],**counts)));(out/'native-tests.json').write_bytes(c.canonical(dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=c.CASE.split('/',1)[1],result='Passed')])])))
    decoder=dict(source_sha256=c.DECODER,toolchain_sha256=c.sha(tool),binary_sha256='d'*64);boot=dict(uuid=uid.lower(),runtime=c.RUNTIME,stage='boot-freshness',bootSteps=[dict(step=n,status='ok',code=0,seconds=1) for n in ('command','status','list','model','runtime','freshness')]);j=lambda label,obj:label+' '+c.canonical(obj).decode();log=['A08_CAPTURE_EXPERIMENT '+c.EXPERIMENT+' '+c.GENERATED,'D09 DECODER_PREFLIGHT_BEGIN',j('D09 DECODER_PREFLIGHT_OK',decoder),j('A08_CREATED',identity),'A08_GENERATED_BEFORE '+c.sha(br),'A08_BUILD_PINNED '+c.sha(buildraw),j('A08_BOOT',boot),'A08_CAPTURE_CASE '+c.CASE];ev=[];pts=[]
    for i,clip in enumerate(c.CLIPS):
     start=100+i*200;finish=start+80;values=[k*.25 for k in range(round(spans[i]*4)+1)];movie=out/(clip+'.mp4');self.f.make_fixture(movie,values,[1206,2622]);log.append(f'A08_CAPTURE_ARM {clip} start {start}');log.extend(f'A08 {name} anchor=2 {start+10+k*20}' for k,name in enumerate(c.UI_MARKS[i]));log.append(f'A08_CAPTURE_ARM {clip} end {finish}')
     for phase,epoch,args in [('request',start+.1,dict(runner=start,display='1',codec='hevc')),('ready',start+1,{}),('released',start+2,{}),('result',finish+.1,dict(runner=finish)),('stop',finish+1,dict(alive=True,exit=0,size=movie.stat().st_size)),('original',finish+2,dict(sha256=c.sha(movie.read_bytes())))]:ev.append(dict(clip=clip,phase=phase,epoch=epoch,**args))
     pts.extend(f'{clip} {k} {v}' for k,v in enumerate(values));pts.append(f'DECODED {clip} {len(values)} maxGap 0.25')
    log.extend(['A08_BUILD_UNCHANGED '+c.sha(buildraw),j('D09 PREFLIGHT_DECODER_EXECUTED',decoder),j('A08_CLEANUP',dict(identity,report=c.REPORT))]);(out/'run.log').write_text('\n'.join(log)+'\n');(out/'clips.jsonl').write_text('\n'.join(map(json.dumps,ev))+'\n');(out/'pts.txt').write_text('\n'.join(pts)+'\n');return build
 def complete(self,out):
    c=self.c
    with contextlib.redirect_stdout(io.StringIO()) as s:result=c.binding(self.root,out,self.ref,complete=False,live=False)
    with (out/'run.log').open('a') as f:f.write(s.getvalue())
    self.assertEqual(c.binding(self.root,out,self.ref,complete=True,live=False),result);return result
 def test_full_unmocked_positive_and_original_short_bypass_rejected(self):
    c=self.c
    with tempfile.TemporaryDirectory() as d:
     out=Path(d);self.metadata(out);result=self.complete(out);self.assertEqual(result['source']['appSwiftInputs'],82);self.assertEqual(result['source']['testSwiftInputs'],17);self.assertEqual([v['spanSeconds'] for v in result['grossSpan'].values()],[79,79]);self.assertEqual(result['actualOpticalAcceptance'],'pending');self.assertFalse(result['physicalHingeClaim']);self.assertFalse(result['coldPersistenceClaim'])
     engine,_=self.r.transport(self.root,self.ref,False);self.assertEqual(engine.VERSION,'A08-DIRECT-1');stream=io.BytesIO();engine.pack(out,stream,'pass',self.r.MODE,'1',self.ref);stream.seek(0);self.assertEqual(engine.check_bundle(stream,self.r.MODE,'1',self.ref),'pass');stream.seek(0)
     with self.assertRaises(ValueError):engine.check_bundle(stream,self.r.MODE,'2',self.ref)
     old=engine.VERSION;engine.VERSION='A03-GEO-1';stream.seek(0)
     with self.assertRaises(ValueError):engine.check_bundle(stream,self.r.MODE,'1',self.ref)
     engine.VERSION=old;(out/'build-pins.json').unlink();failed=io.BytesIO()
     with self.assertRaises(ValueError):engine.pack(out,failed,'pass',self.r.MODE,'1',self.ref)
     stream=io.BytesIO();engine.pack(out,stream,'fail',self.r.MODE,'1',self.ref);stream.seek(0);self.assertEqual(engine.check_bundle(stream,self.r.MODE,'1',self.ref),'fail')
    for spans in ((.5,79),(79,.5)):
     with self.subTest(spans=spans),tempfile.TemporaryDirectory() as d:
      out=Path(d);self.metadata(out,spans);_,_,_,g=c.modules(self.root,False);g.CASES={c.CASE};g.CLIPS=c.CLIPS;(out/'checks.json').write_bytes(b'{}');self.assertEqual(g.verify(out,case=c.CASE)['mode'],'pre-seal');(out/'checks.json').unlink()
      with self.assertRaisesRegex(ValueError,'gross original span'):c.binding(self.root,out,self.ref,complete=False,live=False)
 def test_generated_filelist_and_actual_marker_negatives(self):
    c=self.c
    with tempfile.TemporaryDirectory() as d:
     out=Path(d);build=self.metadata(out);source=(out/'source-manifest.json').read_bytes();before=(out/'generated-before.json').read_bytes();c.validate_build(self.root,out,self.ref,source,before,build);g=c.generated_module(self.root)
     for target in build['required']:
      for bad in ('suffix','missing','extra'):
       x=copy.deepcopy(build);raw=g.decode_blob(x['filelists'][target],2<<20);first=raw.splitlines()[0];repl=first+b'.bad' if bad=='suffix' else b'' if bad=='missing' else first+b'\n'+os.fsencode(str(self.root/'DuoReader/unknown.swift'));x['filelists'][target]=g.blob(raw.replace(first,repl,1));
       with self.assertRaises(ValueError):c.validate_build(self.root,out,self.ref,source,before,x)
     x=copy.deepcopy(build);x['after']['pbx']=g.blob(g.decode_blob(x['after']['pbx'],g.MAX_PBX)+b'\n');self.assertRaises(ValueError,c.validate_build,self.root,out,self.ref,source,before,x)
     log=(out/'run.log').read_text()
     for bad in (log.replace('A08 DIRECT_NOTE_EDITOR anchor=2','A08 DIRECT_NOTE_EDITOR anchor=1'),log.replace('A08 DIRECT_ATLAS_SKY anchor=2 310','A08 DIRECT_ATLAS_SKY anchor=2 299'),log.replace('A08 CANCEL_RETURNED_NOTES anchor=2 130\n',''),log+'A08 RETURNED_BOOK anchor=2 390\n'):
      with self.assertRaises(ValueError):c.marks(bad)
     self.complete(out);baseline=(out/'run.log').read_text();(out/'run.log').write_text(baseline.replace('"cleanupConfirmed":true','"cleanupConfirmed":1'))
     with self.assertRaisesRegex(ValueError,'cleanup'):c.binding(self.root,out,self.ref,complete=True,live=False)
 def test_z_actual_prepared_source_transforms_and_exact_generated_scope(self):
    c=self.c;original=c.pinned(self.root,c.DRAFT+'/A08DirectEntryUITests.swift');generated=c.generate(self.root,original);s=generated.decode();sig=c.signal_source(self.root);s=s.replace(sig,'').replace('\n        print("A08_CAPTURE_CASE", "'+c.CASE+'")\n        let folder = try captureFolder()\n        try signal(folder, "01-note", "start")','').replace('\n        try signal(folder, "01-note", "end")\n        try signal(folder, "02-atlas", "start")','').replace('\n        try signal(folder, "02-atlas", "end")','')
    for name in (*c.UI_MARKS[0],*c.UI_MARKS[1]):s=s.replace('print("A08 '+name+' anchor=2", Date().timeIntervalSince1970)','print("A08 '+name+' anchor=2")')
    self.assertEqual(s.encode(),original)
    c.prepare(self.root,self.ref);self.assertEqual((self.root/c.FIXTURE).read_bytes(),generated);self.assertEqual(c.sha((self.root/'DuoReader/ReaderScreen.swift').read_bytes()),c.POST);c.verify_scope(self.root,self.ref,False)
    g=c.generated_module(self.root);audit=g.load_audit(self.root)
    for n,x in audit.EXPECTED.items():(self.root/n).write_bytes(audit.canonical(x))
    pbx=self.root/'DuoReader.xcodeproj/project.pbxproj';pbx.parent.mkdir();pbx.write_bytes(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist; A08DirectEntryUITests.swift');c.generated_before(self.root,self.ref);c.snapshot(self.root,self.ref)
    extra=self.root/'Config/Unexpected.plist';extra.write_text('unexpected')
    try:
     with self.assertRaises(ValueError):c.snapshot(self.root,self.ref)
    finally:extra.unlink()
    file=self.root/'Config/Reader.plist';raw=file.read_bytes();file.write_bytes(raw+b'\n')
    try:
     with self.assertRaises(ValueError):c.snapshot(self.root,self.ref)
    finally:file.write_bytes(raw)
    for n in ('run.sh','seal.sh'):sp.run(['bash','-n',str(HERE/n)],check=True)
if __name__=='__main__':unittest.main()
