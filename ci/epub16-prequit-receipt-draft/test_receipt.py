"""Synthetic private source/receipt/replay and exact age transport."""
import io,json,os,struct,tempfile,uuid,zlib,plistlib,unittest,subprocess as sp,copy
from pathlib import Path
import receipt as adapter
REPO=Path.cwd().resolve();COMMIT=sp.check_output(['git','rev-parse','HEAD'],text=True).strip();RUN='711';R=adapter.configure(REPO,COMMIT);c=R.closure
B=c.module(REPO,c.BOUNDARY,c.BOUNDARY_SHA)
def png_bytes(w=1206,h=2622):
    def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0'*((w+1)*h)))+chunk(b'IEND',b'')
def put(root,n,b):
    p=root/n;p.write_bytes(b);p.chmod(0o600)
class Tests(unittest.TestCase):
    def test_exact_freeze_source_and_distinct_inventory(self):
        self.assertEqual(adapter.VERSION,'EPUB16-PREQUIT-TARGET-1');self.assertEqual({c.AUDIT,c.POST,c.REPLY},set(R.PASS)-set(adapter.module(REPO,adapter.OLD,adapter.exact(REPO,COMMIT,adapter.OLD,adapter.OLD_SHA),'old_test').PASS));self.assertEqual(c.sha(c.transformed_test(REPO)),c.NEW_TEST)
        with self.assertRaises(ValueError):adapter.configure(REPO,'0'*40)
    def test_full_exact_old_first_and_synthetic_positive(self):
        t=R.target(REPO,COMMIT)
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
            prefs=data+'Library/Preferences/com.jin.duoreader.plist';put(prefs,plistlib.dumps({'owned.'+e.DIGEST+'.paragraph':13}))
            for n,b in (('selected',b'single-match'),('handoff',b'\x01'),('created',b'\x01'),('dismissed',b'\x01'),('epub-close-anchor',b'\x0d'),('epub-restored-anchor',b'\x0d')):put(data+'tmp/d09-'+n,b)
            checks=t.state_replay(REPO,out);js('checks.json',checks)
            u=str(uuid.uuid4()).upper();phone=dict(udid=u,case=t.CASE,model='iPhone18,3',kind='com.apple.CoreSimulator.SimDeviceType.iPhone-17',runtime='com.apple.CoreSimulator.SimRuntime.iOS-27-3',ios='27.3',state='Booted',pixels=[1206,2622],display='1');js('phone.json',phone)
            toolchain=b'Xcode 27.3\nBuild version 27C47\n27.3\n';put('toolchain.txt',toolchain);put('displays.txt',b'(1) LCD:\n Screen Type: Integrated\n Screen ID: 1\n Pixel Size: {1206, 2622}\n')
            counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
            js('summary.json',dict(result='Passed',totalTestCount=1,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=u,deviceName='PhoneLayout',modelName='iPhone 17',architecture='arm64',osVersion='27.3',osBuildNumber='24C64',platform='iOS Simulator'))]))
            js('native-tests.json',dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=t.CASE.split('/',1)[1]+'()',result='Passed')])]))
            times=[10.,20.,25.,30.,40.,41.,50.,51.,52.,60.,61.,62.,66.,67.];rows=list(zip(t.STAGES,times));events=[dict(clip=t.STEM,phase=p,epoch=x,**k) for p,x,k in zip(('request','ready','released','result','stop','original'),(43.,44.,45.,71.,72.,73.),(dict(runner=42.),{},{},dict(runner=70.),{},{}))];n=109;pts=[i*.25 for i in range(n)];movie=metadata(n);put(t.STEM+'.mp4',movie)
            def event_file(m):
                events[0].update(codec='hevc',display='1');events[-2].update(alive=True,exit=0,size=len(m));events[-1]['sha256']=t.sha(m);put('clips.jsonl',''.join(json.dumps(x)+'\n' for x in events).encode())
            event_file(movie)
            put('pts.txt',(''.join(f'{t.STEM} {i} {p}\n' for i,p in enumerate(pts))+f'DECODED {t.STEM} {n} maxGap 0.25\n').encode())
            binding=json.dumps(dict(source_sha256=t.DECODER_POST,toolchain_sha256=t.sha(toolchain),binary_sha256='a'*64),sort_keys=True)
            rawboot=dict(uid=u,policy=R.BOOT_POLICY,stage='boot-freshness',bootSteps=[dict(step=n,status='ok',code=0,seconds=1,**({'ownedGroupReaped':True} if n=='status' else {})) for n in ('command','status','list','model','runtime','freshness')],ready=True,readyEpoch=9.)
            log='\n'.join(['D09 DECODER_PREFLIGHT_BEGIN','D09 DECODER_PREFLIGHT_OK '+binding,'D09_BOOT '+json.dumps(rawboot),f'xcodebuild test-without-building -only-testing:{t.CASE} -destination "platform=iOS Simulator,id={u}" -parallel-testing-enabled NO -xctestrun DuoReader_iphonesimulator27.3-arm64.xctestrun -resultBundlePath Phone.xcresult',*[f'D09 {x} {v}' for x,v in rows],'D09 PREFLIGHT_DECODER_EXECUTED '+binding,'D09_CLEANUP '+json.dumps(dict(udid=u,cleanupConfirmed=True,cleanupBegins=74.))])
            put('run.log',log.encode());put(t.STEM+'.log',b'Recording started');live=t.evaluate(REPO,out);js('target-check.json',live)
            # No supplemental bytes: old failing span must still be first.
            short=[i*.25 for i in range(80)];short_raw=(''.join(f'{t.STEM} {i} {x}\n' for i,x in enumerate(short))+f'DECODED {t.STEM} {len(short)} maxGap 0.25\n').encode();original_pts=(out/'pts.txt').read_bytes();put('pts.txt',short_raw)
            with self.assertRaisesRegex(ValueError,'capture span'):R.evaluate(REPO,out,COMMIT)
            put('pts.txt',original_pts)
            with self.assertRaises(FileNotFoundError):R.evaluate(REPO,out,COMMIT)
            put(c.POST,png_bytes());nonce=str(uuid.uuid4()).upper();reply=B.canonical(dict(nonce=nonce,began=71.15,captured=71.2,uptimeBegan=100.,uptimeCaptured=100.05,bytes=len(png_bytes()),screenCount=1));put(c.REPLY,reply)
            a=[]
            for phase,epoch in zip(c.PHASES,(43.1,44.01,44.9,45.05,71.01,71.1,71.3,71.4,71.5,71.6)):
                row=dict(phase=phase,epoch=epoch,monotonic_ns=round(epoch*1e9),uid=u,display='1')
                if phase=='after-end':row.update(file=c.POST,**B.png(out,c.POST,[1206,2622]),nonce=nonce,replySHA256=c.sha(reply),requestEpoch=71.12)
                if phase=='exit':row['code']=0
                a.append(B.canonical(row)+b'\n')
            put(c.AUDIT,b''.join(a));report=R.evaluate(REPO,out,COMMIT);self.assertEqual(report['version'],adapter.VERSION);self.assertEqual(report['visualReview'],'pending')
            archive=io.BytesIO();R.pack(out,archive,RUN,COMMIT,report=report);archive.seek(0);self.assertEqual(R.replay(REPO,archive,RUN,COMMIT)['semanticReplay'],'verified')
            previous=adapter.module(REPO,adapter.OLD,adapter.exact(REPO,COMMIT,adapter.OLD,adapter.OLD_SHA),'old_identity');old_stream=io.BytesIO();previous.pack(out,old_stream,RUN,COMMIT,report=previous.evaluate(REPO,out,COMMIT));old_stream.seek(0)
            with self.assertRaisesRegex(ValueError,'manifest identity'):R.replay(REPO,old_stream,RUN,COMMIT)
            put('pts.txt',short_raw)
            with self.assertRaisesRegex(ValueError,'capture span'):R.evaluate(REPO,out,COMMIT)
            put('pts.txt',original_pts);put(c.REPLY,reply.replace(b'"screenCount":1',b'"screenCount":2'))
            with self.assertRaises(ValueError):R.evaluate(REPO,out,COMMIT)
            put(c.REPLY,reply)
            # Fully valid receipt identity but forged summary cannot bypass independent replay.
            forged=io.BytesIO();bad=dict(report,maxGap=.5);R.pack(out,forged,RUN,COMMIT,report=bad);forged.seek(0)
            with self.assertRaisesRegex(ValueError,'semantic replay mismatch'):R.replay(REPO,forged,RUN,COMMIT)
            age=os.environ.get('EPUB16_TEST_AGE');keygen=os.environ.get('EPUB16_TEST_AGE_KEYGEN')
            if age and keygen:
                with tempfile.TemporaryDirectory() as d:
                    folder=Path(d).resolve();key=folder/'synthetic.key';cipher=folder/'positive.age';sp.run([keygen,'-o',str(key)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);recipient=sp.check_output([keygen,'-y',str(key)],text=True).strip();old=R.RECIPIENT;R.RECIPIENT=recipient;mask=os.umask(0o077)
                    try:
                        self.assertEqual(R.seal(REPO,out,cipher,RUN,COMMIT,age=Path(age)),'native-pass')
                        with tempfile.TemporaryFile() as clear:
                            sp.run([age,'-d','-i',str(key),str(cipher)],stdout=clear,stderr=sp.DEVNULL,check=True);clear.seek(0);self.assertEqual(R.replay(REPO,clear,RUN,COMMIT)['semanticReplay'],'verified')
                    finally:R.RECIPIENT=old;os.umask(mask)
    def test_red_reasons_and_exact_retention(self):
        for mode,reason in (('missing','absent'),('unsafe','unsafe'),('non-private','non-private'),('partial','event-missing'),('invalid','event-invalid'),('incomplete','event-incomplete'),('mismatch','event-stop-hash-mismatch'),('complete',None)):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as dest:
                out=Path(d).resolve();put(out,'run.log',b'synthetic');n=c.STEM+'.mp4';raw=b'untouched synthetic original'
                if mode!='missing':put(out,n,raw)
                if mode=='unsafe':os.link(out/n,out/'linked')
                if mode=='non-private':(out/n).chmod(0o644)
                if mode=='invalid':put(out,'clips.jsonl',b'{bad')
                if mode=='incomplete':put(out,'clips.jsonl',B.canonical(dict(clip=c.STEM,phase='request'))+b'\n')
                if mode in ('mismatch','complete'):
                    rows=[dict(clip=c.STEM,phase=p) for p in ('request','ready','released','result','stop','original')];rows[-2].update(alive=True,exit=0,size=len(raw));rows[-1]['sha256']=c.sha(raw) if mode=='complete' else '0'*64;put(out,'clips.jsonl',b''.join(B.canonical(x)+b'\n' for x in rows))
                R.failure(out,'lifecycle-incomplete',ValueError('synthetic'));s=io.BytesIO();m=R.pack(out,s,RUN,COMMIT,reason='lifecycle-incomplete');detail=json.loads((out/adapter.RET).read_bytes());self.assertEqual(detail['reason'],reason);s.seek(0);R.check(s,RUN,COMMIT)
                if mode in ('missing','unsafe','non-private'):self.assertNotIn(n,m['files'])
                else:
                    s.seek(0);outcome=adapter.extract_failure_original(R,s,RUN,COMMIT,Path(dest));self.assertEqual(outcome['result'],'fail');self.assertEqual((Path(dest)/n).read_bytes(),raw)
                s.seek(0);self.assertEqual(R.replay(REPO,s,RUN,COMMIT)['semanticReplay'],'not-claimed')
    def test_real_age_red_worker_if_available(self):
        age=os.environ.get('EPUB16_TEST_AGE');keygen=os.environ.get('EPUB16_TEST_AGE_KEYGEN')
        if not age or not keygen:self.skipTest('local synthetic age unavailable')
        with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as dest,tempfile.TemporaryDirectory() as keys:
            root=Path(d).resolve();folder=Path(keys).resolve();key=folder/'synthetic.key';cipher=folder/'red.age';put(root,c.STEM+'.mp4',b'original');put(root,'run.log',b'synthetic')
            sp.run([keygen,'-o',str(key)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);recipient=sp.check_output([keygen,'-y',str(key)],text=True).strip();previous=R.RECIPIENT;R.RECIPIENT=recipient;old_umask=os.umask(0o077)
            try:
                R.failure(root,'lifecycle-incomplete',ValueError('synthetic'));self.assertEqual(R.seal(REPO,root,cipher,RUN,COMMIT,age=Path(age),native_failed=True),'fail')
                with tempfile.TemporaryFile() as clear:
                    sp.run([age,'-d','-i',str(key),str(cipher)],stdout=clear,stderr=sp.DEVNULL,check=True);clear.seek(0);self.assertEqual(adapter.extract_failure_original(R,clear,RUN,COMMIT,Path(dest))['result'],'fail');self.assertEqual((Path(dest)/(c.STEM+'.mp4')).read_bytes(),b'original')
            finally:R.RECIPIENT=previous;os.umask(old_umask)
if __name__=='__main__':unittest.main()
