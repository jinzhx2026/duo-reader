"""Full independent replay on synthetic metadata/state only, never native/video."""
import io,json,os,plistlib,struct,subprocess as sp,tempfile,unittest,uuid,types
from pathlib import Path
import receipt_v3 as v
REPO=Path.cwd().resolve();COMMIT=sp.check_output(['git','rev-parse','HEAD'],text=True).strip();RUN='400'
r=v.load(REPO,COMMIT)
def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
def full(k,v):return box(k,b'\0'*4+v)
def metadata(n):
    visual=bytearray(78);struct.pack_into('>HH',visual,24,1206,2622)
    stsd=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',visual));stsz=full(b'stsz',struct.pack('>II',1,n));stts=full(b'stts',struct.pack('>III',1,n,150))
    mdhd=full(b'mdhd',struct.pack('>IIII',0,0,600,n*150)+b'\0'*4);hdlr=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12)
    return box(b'mdat',b'x'*n)+box(b'moov',box(b'trak',box(b'mdia',mdhd+hdlr+box(b'minf',box(b'stbl',stsd+stsz+stts)))))
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name).resolve();self.mods=r.modules(REPO);self.s=self.mods['state'];self.l=self.mods['lifecycle'];self.f=self.mods['host'];self.p=self.mods['prepare_runner'];self.h=self.f.module(REPO,'ci/archive-live-host-draft/host.py')
    def put(self,n,b):
        p=self.out/n;p.parent.mkdir(mode=0o700,exist_ok=True);p.write_bytes(b);p.chmod(0o600)
    def js(self,n,v):self.put(n,r.canonical(v))
    def state(self,stage):
        s=self.s;m=self.p.module(REPO);a=m.epub(['番茄又称西红柿。','光合作用的英文是 photosynthesis。','苹果是一种水果。']);b=m.epub(['西红柿又称番茄。','Photosynthesis means 光合作用。','苹果是一家科技公司。']);raw={s.sha(a):a,s.sha(b):b};cat=s.canonical(dict(volumes=[dict(id=d,file=d+'.epub') for d in s.ORIGINALS]));fixture={'catalog':cat};prefs={}
        for d,data in raw.items():
            k='owned.'+d;prefs[k]=s.canonical(dict(page=1,paragraphCount=3,bookmarks=[1]));prefs[k+'.paragraph']=1;fixture[k]=prefs[k];fixture[k+'.source']=data;fixture[k+'.paragraph']=b'Optional(1)'
        return dict(catalog=cat,fixture=plistlib.dumps(fixture),prefs=plistlib.dumps(prefs),decision=b'broken' if stage.startswith('malformed') else s.canonical([s.expected(True),s.expected(True)] if stage.startswith("duplicate") else [s.expected(stage=="baseline")]),**raw)
    def movie(self,span=35,start=0):
        o=self.l.original_adapter(REPO,self.h);n=span*4+1;pts=[start+i*.25 for i in range(n)]
        self.put(o.STEM+'.mp4',metadata(n));ident=o.identity(self.out);raw=(''.join(f'{o.STEM} {i} {t}\n' for i,t in enumerate(pts))+f'DECODED {o.STEM} {n} maxGap 0.25 codec hevc\n').encode();self.put('pts.txt',raw)
        self.js('decoder.json',dict(sourceSHA256=self.h.sha(o.decoder_source(REPO)),original=ident,ledgerSHA256=self.h.sha(raw),toolchain=['Xcode 27.3','Build version 27C47','27.3'],architecture='arm64'))
        self.js('sample-check.json',o.verify_samples(REPO,self.out,recorded_identity=ident));return ident
    def fixture(self,span=35):
        with tempfile.TemporaryDirectory() as d:manifest=self.p.prepare(REPO,Path(d).resolve()/'source')
        self.js('source-manifest.json',manifest)
        g=self.l.load(REPO,'ci/archive-live-generated-v5-draft/generated.py');audit=g.load_audit(REPO);report=dict(plists={k:g.blob(audit.canonical(v)) for k,v in audit.EXPECTED.items()},pbx=g.blob(b'INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = "Config/Share.plist";\n'))
        self.js('generated-before.json',report);self.js('generated-after.json',report)
        u=str(uuid.uuid4()).upper();name='DuoF04-'+str(uuid.uuid4());case=r.CASE
        pins=dict(apps={self.f.BUNDLE:'a'*64,self.f.RUNNER:'b'*64},pluginSHA256='c'*64,planSHA256='d'*64);self.js('binary-pins.json',pins)
        self.js('phone.json',dict(udid=u,name=name,case=case,model='iPhone18,3',ios='27.3',display='1',pixels=[1206,2622]))
        self.put('displays.txt',b'(1) LCD:\n Screen Type: Integrated\n Screen ID: 1\n Pixel Size: {1206, 2622}\n');self.put('record.log',b'Recording started')
        self.js('cleanup.json',dict(cleanupConfirmed=True,created=True,udid=u,name=name))
        original=self.movie(span);events=[dict(event=n,epoch=t,**kw) for n,t,kw in zip(r.NAMES,(2,6,7,9,41,43,45),(dict(udid=u,name=name),dict(pid=1,display='1',codec='hevc'),{},dict(pid=2,case=case),dict(status=0),dict(original=original),dict(scope='structural-only',checkpoints=7)))]
        self.js('lifecycle.json',dict(case=case,events=events,diagnosticCompleted=True,acceptance='not-evaluated',name=name,udid=u))
        ident=dict(case=case,udid=u,name=name,since=5.,binaries=pins['apps'],pluginSHA256=pins['pluginSHA256']);self.js('f04-state/session.json',ident);session='f04-native-'+str(uuid.uuid4())
        for i,n in enumerate(r.STAGES):
            t=10.+i*5;nonce=str(uuid.uuid4()).upper();req=self.s.canonical(dict(name=n,nonce=nonce,time=str(t)));raw=self.s.canonical(dict(stage=n,session=session,request=self.s.blob(req),requestEpoch=t,requestMtime=t,observedAt=t+.5,snapshot={k:self.s.blob(v) for k,v in self.state(n).items()}));self.put('f04-state/'+n+'.json',raw);self.js('f04-state/'+n+'.ack.json',dict(stage=n,ack=self.s.blob(nonce.encode()),stateSHA256=self.s.sha(raw),observedAt=t+1))
        counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0);summary=dict(result='Passed',totalTestCount=1,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=u,deviceName=name,modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator'))])
        self.js('native-summary.json',summary);self.js('native-tests.json',dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=case.split('/',1)[1]+'()',result='Passed')])]))
        lines=[f'xcodebuild test-without-building -only-testing:{case} -destination "platform=iOS Simulator,id={u}" -parallel-testing-enabled NO -xctestrun DuoReader_iphonesimulator27.3-arm64.xctestrun -resultBundlePath Phone.xcresult',"Test Case '-[DuoReaderUITests.DecisionFailClosedTests testUnreadableDecisionHidesManualGroup]' started.","Test Case '-[DuoReaderUITests.DecisionFailClosedTests testUnreadableDecisionHidesManualGroup]' passed."]
        self.put('xctest.log','\n'.join(lines).encode())
    def test_v2_actual_manifest_always_rejects_v3_full_valid_synthetic(self):
        self.fixture()
        old=v.load_source(REPO,COMMIT).load(REPO,COMMIT)
        with self.assertRaisesRegex(ValueError,'actual prepared source manifest drift'):old.evaluate(REPO,self.out,COMMIT)
        report=r.evaluate(REPO,self.out,COMMIT);self.assertEqual(report['checkpoints'],7);self.assertEqual(report['version'],'F04-NEGATIVE-3')
        stream=io.BytesIO();m=r.pack(self.out,stream,RUN,COMMIT,report=report);self.assertEqual(m['result'],'native-pass');stream.seek(0);self.assertEqual(r.replay(REPO,stream,RUN,COMMIT)['semanticReplay'],'verified')
        stream.seek(0)
        with self.assertRaises(ValueError):old.check(stream,RUN,COMMIT)
        changed=r.obj((self.out/'source-manifest.json').read_bytes());changed['cases'].reverse();self.js('source-manifest.json',changed)
        with self.assertRaisesRegex(ValueError,'actual prepared source manifest drift'):r.evaluate(REPO,self.out,COMMIT)
    def test_distinct_failure_identity(self):
        self.fixture(span=2)
        with self.assertRaisesRegex(ValueError,'duration'):r.evaluate(REPO,self.out,COMMIT)
        stream=io.BytesIO();m=r.pack(self.out,stream,RUN,COMMIT,reason='structural-gate-failed');self.assertEqual(m['result'],'fail');stream.seek(0);self.assertEqual(r.replay(REPO,stream,RUN,COMMIT)['semanticReplay'],'not-claimed')
if __name__=='__main__':unittest.main()
