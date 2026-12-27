"""Full independent replay on synthetic metadata/state only, never native/video."""
import io,json,os,plistlib,struct,subprocess as sp,tempfile,unittest,uuid,types
from pathlib import Path
import receipt as r
REPO=Path.cwd().resolve();COMMIT=sp.check_output(['git','rev-parse','HEAD'],text=True).strip();RUN='505'
def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
def full(k,v):return box(k,b'\0'*4+v)
def metadata(n):
    visual=bytearray(78);struct.pack_into('>HH',visual,24,1206,2622)
    stsd=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',visual));stsz=full(b'stsz',struct.pack('>II',1,n));stts=full(b'stts',struct.pack('>III',1,n,150))
    mdhd=full(b'mdhd',struct.pack('>IIII',0,0,600,n*150)+b'\0'*4);hdlr=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12)
    return box(b'mdat',b'x'*n)+box(b'moov',box(b'trak',box(b'mdia',mdhd+hdlr+box(b'minf',box(b'stbl',stsd+stsz+stts)))))
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name).resolve();self.mods=r.modules(REPO,COMMIT);self.s=self.mods['state'];self.l=self.mods['lifecycle'];self.f=self.mods['host'];self.p=self.mods['prepare_runner'];self.runner=self.mods['runner'];self.h=self.f.module(REPO,'ci/archive-live-host-draft/host.py')
    def put(self,n,b):
        p=self.out/n;p.parent.mkdir(mode=0o700,exist_ok=True);p.write_bytes(b);p.chmod(0o600)
    def js(self,n,v):self.put(n,r.canonical(v))
    def state(self,stage):
        st=self.s;ui=self.p.ui(REPO);e=ui.module(REPO,COMMIT,ui.F04,'f05_receipt_synthetic_exact_epub')
        north=e.epub(['灯塔与航线记录北岸。','夏日旧笺。']);south=e.epub(['灯塔与航线记录南岸。','夏日旧笺。']);changed=e.epub(['灯塔与航线记录南岸。','冬日旧笺。'])
        a,b=self.runner.NORTH,self.runner.SOUTH;raw={a:north,b:south};cat=st.canonical(dict(volumes=[dict(id=d,title='航迹',author='自编',file=d+'.epub') for d in (a,b)]));fixture={'catalog':cat};prefs={}
        for d,data in raw.items():
            k='owned.'+d;prefs[k]=st.canonical(dict(page=1,paragraphCount=2,bookmarks=[1],visited=[0],extracts=[dict(index=0,text=self.runner.QUOTES[d],capturedRevision='import-1:'+d,terms=['灯塔','航线'])]));prefs[k+'.paragraph']=1;fixture[k]=prefs[k];fixture[k+'.source']=data;fixture[k+'.paragraph']=b'Optional(1)'
        return dict(catalog=cat,fixture=plistlib.dumps(fixture),prefs=plistlib.dumps(prefs),**{a:north,b:changed if stage=='stale-south' else south})
    def movie(self,span=45,start=0):
        o=self.l.original_adapter(REPO,self.h);n=span*4+1;pts=[start+i*.25 for i in range(n)]
        self.put(o.STEM+'.mp4',metadata(n));ident=o.identity(self.out);raw=(''.join(f'{o.STEM} {i} {t}\n' for i,t in enumerate(pts))+f'DECODED {o.STEM} {n} maxGap 0.25 codec hevc\n').encode();self.put('pts.txt',raw)
        self.js('decoder.json',dict(sourceSHA256=self.h.sha(o.decoder_source(REPO)),original=ident,ledgerSHA256=self.h.sha(raw),toolchain=['Xcode 27.3','Build version 27C47','27.3'],architecture='arm64'))
        self.js('sample-check.json',o.verify_samples(REPO,self.out,recorded_identity=ident));return ident
    def fixture(self,span=45):
        with tempfile.TemporaryDirectory() as d:manifest=self.p.prepare(REPO,Path(d).resolve()/'source')
        self.js('source-manifest.json',manifest)
        g=self.l.load(REPO,'ci/archive-live-generated-v5-draft/generated.py');audit=g.load_audit(REPO);report=dict(plists={k:g.blob(audit.canonical(v)) for k,v in audit.EXPECTED.items()},pbx=g.blob(b'INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = "Config/Share.plist";\n'))
        self.js('generated-before.json',report);self.js('generated-after.json',report)
        u=str(uuid.uuid4()).upper();name='DuoF05Direct-'+str(uuid.uuid4());case=r.CASE
        pins=dict(apps={self.f.BUNDLE:'a'*64,self.f.RUNNER:'b'*64},pluginSHA256='c'*64,planSHA256='d'*64);self.js('binary-pins.json',pins)
        self.js('phone.json',dict(udid=u,name=name,case=case,model='iPhone18,3',ios='27.3',display='1',pixels=[1206,2622]))
        self.put('displays.txt',b'(1) LCD:\n Screen Type: Integrated\n Screen ID: 1\n Pixel Size: {1206, 2622}\n');self.put('record.log',b'Recording started')
        self.js('cleanup.json',dict(cleanupConfirmed=True,created=True,udid=u,name=name))
        original=self.movie(span);events=[dict(event=n,epoch=t,**kw) for n,t,kw in zip(r.NAMES,(2,6,7,9,52,54,56),(dict(udid=u,name=name),dict(pid=1,display='1',codec='hevc'),{},dict(pid=2,case=case),dict(status=0),dict(original=original),dict(scope='structural-f05-direct-only',checkpoints=9)))]
        self.js('lifecycle.json',dict(case=case,events=events,diagnosticCompleted=True,acceptance='not-evaluated',name=name,udid=u))
        d=r.obj((self.out/'decoder.json').read_bytes());binding=dict(version='F05-DECODER-PREFLIGHT-1',sourceSHA256=d['sourceSHA256'],binarySHA256='e'*64,toolchain=d['toolchain'],architecture='arm64',compiledAt=1.)
        self.js('precompile.json',binding);self.js('precompile-used.json',dict(binding=binding,decodedAt=55.,original=d['original'],ledgerSHA256=d['ledgerSHA256']))
        ident=dict(case=case,udid=u,name=name,since=5.,binaries=pins['apps'],pluginSHA256=pins['pluginSHA256']);self.js('f05-direct-state/session.json',ident);session='f05-direct-'+str(uuid.uuid4())
        for i,n in enumerate(r.STAGES):
            t=10.+i*5;nonce=str(uuid.uuid4()).upper();req=self.s.canonical(dict(name=n,nonce=nonce,time=str(t)));raw=self.s.canonical(dict(stage=n,session=session,request=self.s.blob(req),requestEpoch=t,requestMtime=t,observedAt=t+.5,snapshot={k:self.s.blob(v) for k,v in self.state(n).items()}));self.put('f05-direct-state/'+n+'.json',raw);self.js('f05-direct-state/'+n+'.ack.json',dict(stage=n,ack=self.s.blob(nonce.encode()),stateSHA256=self.s.sha(raw),observedAt=t+1))
        counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0);summary=dict(result='Passed',totalTestCount=1,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=u,deviceName=name,modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator'))])
        self.js('native-summary.json',summary);self.js('native-tests.json',dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=case.split('/',1)[1]+'()',result='Passed')])]))
        lines=[f'xcodebuild test-without-building -only-testing:{case} -destination "platform=iOS Simulator,id={u}" -parallel-testing-enabled NO -xctestrun DuoReader_iphonesimulator27.3-arm64.xctestrun -resultBundlePath Phone.xcresult',"Test Case '-[DuoReaderUITests.F05DirectTopicTests testDirectSourceChooser]' started.",*[f'F05_DIRECT_STAGE {n} {10.+i*5}' for i,n in enumerate(r.STAGES)],"Test Case '-[DuoReaderUITests.F05DirectTopicTests testDirectSourceChooser]' passed."]
        self.put('xctest.log','\n'.join(lines).encode())
    def test_full_actual_evaluator_transport_and_owned_age_synthetic(self):
        self.fixture();report=r.evaluate(REPO,self.out,COMMIT);self.assertEqual(report['checkpoints'],9);self.assertEqual(report['visualReview'],'pending');self.assertEqual(report['fixtureOrigin'],'seeded')
        stream=io.BytesIO();m=r.pack(self.out,stream,RUN,COMMIT,report=report);self.assertEqual(m['result'],'native-pass');stream.seek(0);self.assertEqual(r.replay(REPO,stream,RUN,COMMIT)['semanticReplay'],'verified')
        stream.seek(0)
        with self.assertRaises(ValueError):r.check(stream,'506',COMMIT)
        with self.assertRaisesRegex(ValueError,'trailer'):r.check(io.BytesIO(stream.getvalue()+b'noncanonical extra'),RUN,COMMIT)
        age=os.environ.get('F05_TEST_AGE');keygen=os.environ.get('F05_TEST_AGE_KEYGEN')
        if not age or not keygen:return
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d).resolve();key=folder/'synthetic.key';cipher=folder/'object.age'
            sp.run([keygen,'-o',str(key)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);recipient=sp.check_output([keygen,'-y',str(key)],text=True).strip()
            old=r.RECIPIENT;r.RECIPIENT=recipient
            try:
                self.assertEqual(r.seal(REPO,self.out,cipher,RUN,COMMIT,age=Path(age)),'native-pass')
                with tempfile.TemporaryFile() as decrypted:
                    sp.run([age,'-d','-i',str(key),str(cipher)],check=True,stdout=decrypted,stderr=sp.DEVNULL);decrypted.seek(0);self.assertEqual(r.replay(REPO,decrypted,RUN,COMMIT)['semanticReplay'],'verified')
                failed=folder/'failed.age';r.failure(self.out,'lifecycle-incomplete',ValueError('synthetic'))
                self.assertEqual(r.seal(REPO,self.out,failed,RUN,COMMIT,age=Path(age),native_failed=True),'fail')
                with tempfile.TemporaryFile() as decrypted:
                    sp.run([age,'-d','-i',str(key),str(failed)],check=True,stdout=decrypted,stderr=sp.DEVNULL);decrypted.seek(0);self.assertEqual(r.replay(REPO,decrypted,RUN,COMMIT)['semanticReplay'],'not-claimed')
            finally:r.RECIPIENT=old
    def test_stale_marker_precompile_and_cleanup_fail_closed(self):
        self.fixture();p=self.out/'xctest.log';log=p.read_bytes();self.put('xctest.log',log.replace(b'F05_DIRECT_STAGE stale-south 25.0',b'F05_DIRECT_STAGE stale-south 26.0'))
        with self.assertRaisesRegex(ValueError,'request/marker'):r.evaluate(REPO,self.out,COMMIT)
        self.put('xctest.log',log);q=self.out/'precompile-used.json';v=r.obj(q.read_bytes());bad=dict(v);bad['binding']=dict(v['binding'],binarySHA256='f'*64);self.js('precompile-used.json',bad)
        with self.assertRaisesRegex(ValueError,'usage binding'):r.evaluate(REPO,self.out,COMMIT)
        self.js('precompile-used.json',v);p=self.out/'cleanup.json';row=r.obj(p.read_bytes());row['cleanupConfirmed']=False;self.js('cleanup.json',row)
        with self.assertRaisesRegex(ValueError,'cleanup'):r.evaluate(REPO,self.out,COMMIT)
    def test_short_original_failure_only_and_wrong_receipt(self):
        self.fixture(span=2)
        with self.assertRaisesRegex(ValueError,'duration'):r.evaluate(REPO,self.out,COMMIT)
        stream=io.BytesIO();m=r.pack(self.out,stream,RUN,COMMIT,reason='structural-gate-failed');self.assertEqual(m['result'],'fail');stream.seek(0);self.assertEqual(r.replay(REPO,stream,RUN,COMMIT)['semanticReplay'],'not-claimed')
        with self.assertRaises(ValueError):r.report_ok(dict(version='F04-INTERRUPTED-1'),COMMIT)
if __name__=='__main__':unittest.main()
