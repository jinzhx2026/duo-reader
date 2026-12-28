"""Full synthetic target raw state, original sample metadata, strict encrypted transport."""
import ast,hashlib,io,json,os,plistlib,struct,uuid,subprocess as sp,tempfile,unittest,tarfile,types,copy
from unittest.mock import patch
from pathlib import Path
import receipt as r
REPO=Path.cwd().resolve();COMMIT=r.git(REPO,'rev-parse','HEAD').decode().strip();RUN='410';t=r.target(REPO,COMMIT)
def bootrow(u,retry=False):
    def ok(n,owned=False):return dict(step=n,status='ok',code=0,seconds=1,**({'ownedGroupReaped':True} if owned else {}))
    rows=[ok('command'),dict(step='status',status='timeout',seconds=242.243,ownedGroupReaped=True),ok('status-retry',True)] if retry else [ok('command'),ok('status',True)]
    rows.extend(ok(n) for n in ('list','model','runtime','freshness'))
    return dict(uid=u,policy=r.BOOT_POLICY,stage='boot-freshness',bootSteps=rows,ready=True,readyEpoch=9.)
def prior_receipt():
    raw=r.exact(REPO,r.OLD_RECEIPT,r.OLD_RECEIPT_SHA);m=types.ModuleType('old_receipt_exact');m.__file__=str(REPO/r.OLD_RECEIPT);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
class Tests(unittest.TestCase):
    def test_source_binding_and_unchanged_original_transport(self):
        self.assertEqual(t.sha(t.transform_test(REPO)),t.TEST_POST)
        self.assertEqual(t.sha(t.decoder_source(REPO)),t.DECODER_POST)
        self.assertEqual(t.sha(t.run_source(REPO)),t.RUNNER_POST)
        self.assertEqual(t.source(REPO).TARGET,7)
        self.assertEqual(t.RECORDER_POST,"e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02")
        old=prior_receipt()
        for key in ("RECIPIENT","PIPE","PIPE_SHA","STATE_PATHS"):
            self.assertEqual(getattr(r,key),getattr(old,key))
        for key in ("VERSION","KIND","CASE","STEM"):
            self.assertNotEqual(getattr(r,key),getattr(old,key))
        with self.assertRaises(ValueError):r.target(REPO,'0'*40)
    def test_sender_calls_only_distinct_boot_disposable(self):
        import run as sender
        with tempfile.TemporaryDirectory() as repo_name,tempfile.TemporaryDirectory() as cipher_name:
            repo=Path(repo_name).resolve();root=Path(cipher_name).resolve();out=repo/'citation-proof';cipher=root/'object.age';age=root/'age';age.write_bytes(b'x')
            old=os.getcwd()
            try:
                os.chdir(repo)
                old_target=types.SimpleNamespace(disposable=lambda _:self.fail('old V1 runner invoked'))
                def new_disposable(root):self.assertEqual(root,repo);out.mkdir(mode=0o700)
                with patch.object(r,'target',return_value=types.SimpleNamespace(disposable=new_disposable)),patch.object(r,'boot_policy',return_value=old_target),patch.object(r,'seal',return_value='native-pass') as seal:
                    self.assertEqual(sender.run(repo,cipher,age,RUN,COMMIT),0);seal.assert_called_once()
            finally:os.chdir(old)

    def fixture(self):
        times=[10.,20.,41.,50.,51.,52.,60.,61.,62.,66.,67.]
        rows=list(zip(t.STAGES,times));events=[dict(clip=t.STEM,phase=p,epoch=x,**k) for p,x,k in zip(('request','ready','released','result','stop','original'),(43.,44.,45.,71.,72.,73.),(dict(runner=42.),{},{},dict(runner=70.),{},{}))]
        return rows,events,[0.,27.]
    def test_full_actual_receipt_and_owned_age_synthetic(self):
        def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
        def full(k,v):return box(k,b'\0'*4+v)
        def metadata(n,duplicate=False):
            visual=bytearray(78);struct.pack_into('>HH',visual,24,1206,2622)
            stsd=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',visual));stsz=full(b'stsz',struct.pack('>II',1,n));stts=full(b'stts',struct.pack('>III',1,n,150))
            mdhd=full(b'mdhd',struct.pack('>IIII',0,0,600,n*150)+b'\0'*4);hdlr=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12)
            # Explicit duplicate composition for the unmodified raw sample-table gate.
            ctts=full(b'ctts',struct.pack('>I',n)+b''.join(struct.pack('>Ii',1,150 if i==0 else 0) for i in range(n))) if duplicate else b''
            return box(b'mdat',b'x'*n)+box(b'moov',box(b'trak',box(b'mdia',mdhd+hdlr+box(b'minf',box(b'stbl',stsd+stsz+stts+ctts)))))
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder).resolve()
            def put(name,raw):
                p=out/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o600)
            def js(name,value):put(name,json.dumps(value,sort_keys=True,separators=(',',':')).encode())
            e=t.load(REPO,'ci/epub-d09/epub_d09.py');data='target-state/'
            put(data+'Library/Application Support/Collection/'+e.DIGEST+'.epub',e.fixture())
            js(data+'Library/Application Support/Collection/index.json',dict(volumes=[dict(id=e.DIGEST,title=e.TITLE,author=e.AUTHOR,file=e.DIGEST+'.epub')]))
            prefs=data+'Library/Preferences/com.jin.duoreader.plist';put(prefs,plistlib.dumps({'owned.'+e.DIGEST+'.paragraph':7}))
            for n,b in (('selected',b'single-match'),('handoff',b'\x01'),('created',b'\x01'),('dismissed',b'\x01'),('epub-close-anchor',b'\x07'),('epub-restored-anchor',b'\x07')):put(data+'tmp/d09-'+n,b)
            checks=t.state_replay(REPO,out);js('checks.json',checks)
            u=str(uuid.uuid4()).upper();phone=dict(udid=u,case=t.CASE,model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',runtime='com.apple.CoreSimulator.SimRuntime.iOS-27-3',ios='27.3',state='Booted',pixels=[1206,2622],display='1');js('phone.json',phone)
            toolchain=b'Xcode 27.3\nBuild version 27C47\n27.3\n';put('toolchain.txt',toolchain);put('displays.txt',b'(1) LCD:\n Screen Type: Integrated\n Screen ID: 1\n Pixel Size: {1206, 2622}\n')
            counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
            js('summary.json',dict(result='Passed',totalTestCount=1,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=u,deviceName='PhoneLayout',modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator'))]))
            js('native-tests.json',dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=t.CASE.split('/',1)[1]+'()',result='Passed')])]))
            rows,events,_=self.fixture();n=109;pts=[i*.25 for i in range(n)];movie=metadata(n);put(t.STEM+'.mp4',movie)
            def event_file(m):
                events[0].update(codec='hevc',display='1');events[-2].update(alive=True,exit=0,size=len(m));events[-1]['sha256']=t.sha(m);put('clips.jsonl',''.join(json.dumps(x)+'\n' for x in events).encode())
            event_file(movie)
            put('pts.txt',(''.join(f'{t.STEM} {i} {p}\n' for i,p in enumerate(pts))+f'DECODED {t.STEM} {n} maxGap 0.25\n').encode())
            binding=json.dumps(dict(source_sha256=t.DECODER_POST,toolchain_sha256=t.sha(toolchain),binary_sha256='a'*64),sort_keys=True)
            rawboot=bootrow(u); container=t.container_binding(u,'/synthetic/Devices/'+u+'/data/Containers/Data/Application/'+str(uuid.uuid4()).upper())
            log='\n'.join(['D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_OK '+binding,'D09_BOOT '+json.dumps(rawboot),'D09_EPUB8_NATIVE_SOURCE '+t.TEST_POST,f'xcodebuild test-without-building -only-testing:{t.CASE} -destination "platform=iOS Simulator,id={u}" -parallel-testing-enabled NO -xctestrun DuoReader_iphonesimulator27.3-arm64.xctestrun -resultBundlePath Phone.xcresult',*[f'D09 {x} {v}' for x,v in rows],'D09_EPUB8_CONTAINER '+json.dumps(container),'D09 PREFLIGHT_DECODER_EXECUTED '+binding,'D09_CLEANUP '+json.dumps(dict(udid=u,cleanupConfirmed=True,cleanupBegins=74.))])
            put('run.log',log.encode());put(t.STEM+'.log',b'Recording started');live=t.evaluate(REPO,out);js('target-check.json',live)
            report=r.evaluate(REPO,out,COMMIT);self.assertEqual(report['version'],r.VERSION);self.assertEqual(report['visualReview'],'pending')
            self.assertEqual(report['boot'],dict(scope=r.BOOT_POLICY,uid=u,retryUsed=False,readyEpoch=9.))
            stream=io.BytesIO();manifest=r.pack(out,stream,RUN,COMMIT,report=report);self.assertEqual(manifest['result'],'native-pass');stream.seek(0);result=r.replay(REPO,stream,RUN,COMMIT);self.assertEqual(result['semanticReplay'],'verified');self.assertIs(result['bootRetryUsed'],False)
            # Old case and scope cannot replay even when state tar is well formed.
            old=prior_receipt()
            with self.assertRaises(ValueError):old.report_ok(report,COMMIT)
            for bad in (log.replace(t.TEST_POST,'0'*64),log.replace('epub8-first-readable-reopened','epub-ink-15'),log.replace(container['container'],str(uuid.uuid4()).upper(),1),log.replace('D09_EPUB8_CONTAINER ','OTHER ')):
                put('run.log',bad.encode())
                with self.assertRaises((ValueError,RuntimeError)):r.evaluate(REPO,out,COMMIT)
            put('run.log',log.encode())
            # A structurally valid altered summary must be rejected by actual
            # replay of raw boot markers, even with a canonical newly packed tar.
            badreport=copy.deepcopy(report);badreport['boot']['retryUsed']=True
            forged=io.BytesIO();r.pack(out,forged,RUN,COMMIT,report=badreport);forged.seek(0)
            with self.assertRaisesRegex(ValueError,'semantic replay mismatch'):r.replay(REPO,forged,RUN,COMMIT)
            retry=bootrow(u,True);retrylog=log.replace(json.dumps(rawboot),json.dumps(retry));put('run.log',retrylog.encode())
            retryreport=r.evaluate(REPO,out,COMMIT);self.assertIs(retryreport['boot']['retryUsed'],True)
            retry_stream=io.BytesIO();r.pack(out,retry_stream,RUN,COMMIT,report=retryreport);retry_stream.seek(0);self.assertIs(r.replay(REPO,retry_stream,RUN,COMMIT)['bootRetryUsed'],True)
            badrows=[]
            for key,value in (('uid',str(uuid.uuid4()).upper()),('ready',False),('readyEpoch',11.),('policy','old-version')):
                bad=copy.deepcopy(retry);bad[key]=value;badrows.append(bad)
            for idx,key,value in ((1,'seconds',1),(1,'ownedGroupReaped',False),(2,'code',2),(1,'status','unreaped')):
                bad=copy.deepcopy(retry);bad['bootSteps'][idx][key]=value;badrows.append(bad)
            for bad in badrows:
                put('run.log',log.replace(json.dumps(rawboot),json.dumps(bad)).encode())
                with self.assertRaises((ValueError,RuntimeError)):r.evaluate(REPO,out,COMMIT)
            for badlog in (log.replace('D09_BOOT '+json.dumps(rawboot)+'\n',''),log+'\nD09_BOOT '+json.dumps(rawboot)):
                put('run.log',badlog.encode())
                with self.assertRaises((ValueError,RuntimeError)):r.evaluate(REPO,out,COMMIT)
            put('run.log',log.encode())
            stream.seek(0)
            with self.assertRaises(ValueError):r.check(stream,'411',COMMIT)
            with self.assertRaisesRegex(ValueError,'trailer'):r.check(io.BytesIO(stream.getvalue()+b'noncanonical extra'),RUN,COMMIT)
            wrong=metadata(n,True);put(t.STEM+'.mp4',wrong);event_file(wrong)
            with self.assertRaisesRegex(RuntimeError,'duplicate original encoded'):r.evaluate(REPO,out,COMMIT)
            put(t.STEM+'.mp4',movie);event_file(movie)
            put(prefs,plistlib.dumps({'owned.'+e.DIGEST+'.paragraph':12}))
            with self.assertRaises((RuntimeError,ValueError)):r.evaluate(REPO,out,COMMIT)
            put(prefs,plistlib.dumps({'owned.'+e.DIGEST+'.paragraph':7}))
            # Drift against the actual stored live check cannot be relabeled.
            bad=dict(live,maxGap=.5);js('target-check.json',bad)
            with self.assertRaisesRegex(ValueError,'live target check'):r.evaluate(REPO,out,COMMIT)
            js('target-check.json',live)
            age=os.environ.get('EPUB16_TEST_AGE');keygen=os.environ.get('EPUB16_TEST_AGE_KEYGEN')
            if not age or not keygen:return
            with tempfile.TemporaryDirectory() as d:
                folder=Path(d).resolve();key=folder/'test.key';cipher=folder/'object.age'
                sp.run([keygen,'-o',str(key)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
                recipient=sp.check_output([keygen,'-y',str(key)],text=True).strip()
                old=r.RECIPIENT;r.RECIPIENT=recipient
                try:
                    self.assertEqual(r.seal(REPO,out,cipher,RUN,COMMIT,age=Path(age)), 'native-pass')
                    with tempfile.TemporaryFile() as decrypted:
                        sp.run([age,'-d','-i',str(key),str(cipher)],check=True,stdout=decrypted,stderr=sp.DEVNULL)
                        decrypted.seek(0);self.assertEqual(r.replay(REPO,decrypted,RUN,COMMIT)['semanticReplay'],'verified')
                    fail=folder/'failed.age';r.failure(out,'lifecycle-incomplete',ValueError('synthetic'));self.assertEqual(r.seal(REPO,out,fail,RUN,COMMIT,age=Path(age),native_failed=True),'fail')
                    with tempfile.TemporaryFile() as decrypted:
                        sp.run([age,'-d','-i',str(key),str(fail)],check=True,stdout=decrypted,stderr=sp.DEVNULL);decrypted.seek(0);self.assertEqual(r.replay(REPO,decrypted,RUN,COMMIT)['semanticReplay'],'not-claimed')
                finally:r.RECIPIENT=old
    def test_container_identity_and_same_raw_path(self):
        u=str(uuid.uuid4()).upper();cid=str(uuid.uuid4()).upper()
        good='/synthetic/Devices/'+u+'/data/Containers/Data/Application/'+cid
        self.assertEqual(t.container_binding(u,good)['container'],cid)
        for bad in (good.replace(u,str(uuid.uuid4()).upper()),good+'/child',good.replace('/Devices/','/Devices/../Devices/')):
            with self.assertRaises((ValueError,RuntimeError)):t.container_binding(u,bad)
        # Read the actual collector AST path: same immutable string is compared
        # after raw byte copies, not the last file's bytes.
        body=Path(t.__file__).read_text()
        self.assertIn("container_path=raw;binding=container_binding(u,raw)",body)
        self.assertIn("strip()==container_path,'app container changed'",body)
    def test_failure_partial_old_identity_and_unsafe_members(self):
        with tempfile.TemporaryDirectory() as folder,tempfile.TemporaryDirectory() as copy:
            out=Path(folder).resolve();dest=Path(copy).resolve();p=out/'run.log';p.write_bytes(b'actual synthetic failure');p.chmod(0o600);(out/'phone.json').symlink_to(p);r.failure(out,'lifecycle-incomplete',ValueError('synthetic'))
            stream=io.BytesIO();m=r.pack(out,stream,RUN,COMMIT,reason='lifecycle-incomplete');self.assertEqual(m['result'],'fail');self.assertNotIn('phone.json',m['files']);stream.seek(0);self.assertEqual(r.check(stream,RUN,COMMIT,output=dest),(m,None));stream.seek(0);self.assertEqual(r.replay(REPO,stream,RUN,COMMIT)['semanticReplay'],'not-claimed')
            old=prior_receipt();oldstream=io.BytesIO();old.pack(out,oldstream,RUN,COMMIT,reason='lifecycle-incomplete');oldstream.seek(0)
            with self.assertRaisesRegex(ValueError,'manifest identity'):r.replay(REPO,oldstream,RUN,COMMIT)
            # The historical report identity is not accepted by this protocol.
            with self.assertRaises(ValueError):r.report_ok(dict(version='D09-1'),COMMIT)
            for name in ('../escape','02-import.mp4'):
                data=io.BytesIO()
                with tarfile.open(fileobj=data,mode='w') as a:r.add(a,name,b'x')
                data.seek(0)
                with self.assertRaises(ValueError):r.check(data,RUN,COMMIT)
if __name__=='__main__':unittest.main()
