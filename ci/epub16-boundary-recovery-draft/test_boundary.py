"""Synthetic-only recorder sequence, strict original and red retention tests."""
import io,json,os,struct,tempfile,time,types,unittest,uuid,zlib,plistlib,subprocess as sp
from pathlib import Path
from unittest.mock import patch
import capture as c,receipt as adapter
REPO=Path.cwd().resolve();COMMIT=sp.check_output(['git','rev-parse','HEAD'],text=True).strip();RUN='501';R=adapter.configure(REPO,COMMIT)
def put(root,name,raw):
    p=root/name;p.write_bytes(raw);p.chmod(0o600);return p
def png_bytes(w=1206,h=2622):
    def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0'*((w+1)*h)))+chunk(b'IEND',b'')
class Tests(unittest.TestCase):
    def test_exact_single_runner_transform_and_old_span(self):
        b=c.module(REPO,c.BOOT,c.BOOT_SHA);old=b.run_source(REPO);new=c.run_source(REPO);self.assertEqual(c.sha(new),c.NEW_RUNNER)
        self.assertEqual(new.replace((c.FOLDER+'/capture.py record').encode(),b'ci/epub-targeted-resume-draft/target.py record'),old)
        t=b.module(REPO,b.TARGET);rows=list(zip(t.STAGES,[10.,20.,25.,30.,40.,41.,50.,51.,52.,60.,61.,62.,94.,95.]));events=[dict(clip=t.STEM,phase=p,epoch=x,**k) for p,x,k in zip(('request','ready','released','result','stop','original'),(43.,44.,45.,98.,101.,102.),(dict(runner=42.),{},{},dict(runner=97.186),{},{}))]
        with self.assertRaisesRegex(ValueError,'capture span'):t.interval(rows,events,[0.,48.683333])
        self.assertEqual(t.interval(rows,events,[0.,51.])['captureSpan'],51.)
    def fixture(self,root):
        uid=str(uuid.uuid4()).upper();put(root,'phone.json',c.canonical(dict(udid=uid,display='1',pixels=[1206,2622],case=c.CASE)));return uid
    def fake_capture(self,root,fail=None):
        uid=self.fixture(root);start=put(root,c.STEM+'.start',str(time.time()).encode());end=root/(c.STEM+'.end');acks=[];trace=[]
        def event(name,phase,**kw):
            with (root/'clips.jsonl').open('ab') as f:f.write(c.canonical(dict(clip=name,phase=phase,epoch=time.time(),**kw))+b'\n')
            (root/'clips.jsonl').chmod(0o600)
        def ack(p):acks.append(p.name)
        def wait(*a):return put(root,end.name,str(time.time()).encode())
        rec=types.SimpleNamespace(OUT=root,event=event,ack=ack,wait_for=wait);test=types.SimpleNamespace(poll=lambda:None)
        class Proc:
            pid=4321;returncode=None
            def poll(self):return self.returncode
            def wait(self,timeout):self.returncode=0;return 0
        def popen(args,stdout,**kw):
            self.assertTrue(kw['start_new_session']);self.assertIn('--codec=hevc',args);stdout.write('Recording started');stdout.flush();put(root,c.STEM+'.mp4',b'original');return Proc()
        def shot(io,screen,name,root,pixels,proc,test):
            trace.append((name,list(acks)))
            if fail==name:raise TimeoutError('fake screenshot')
            put(root,name,png_bytes());return c.png(root,name,pixels)
        with patch.dict(os.environ,{'PHONE_UDID':uid}),patch.object(c.sp,'Popen',side_effect=popen),patch.object(c,'screenshot',side_effect=shot),patch.object(c,'group_absent',return_value=True),patch.object(c.os,'killpg'),patch.object(c.time,'sleep'):
            if fail:
                with self.assertRaises(TimeoutError):c.clip(rec,c.STEM,['xcrun','simctl','io',uid],'1',test,start)
            else:c.clip(rec,c.STEM,['xcrun','simctl','io',uid],'1',test,start)
        event(c.STEM,'original',sha256=c.sha(b'original'));return acks,trace
    def test_boundary_success_and_negative_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();acks,trace=self.fake_capture(root);self.assertEqual(acks,[c.STEM+'.start',c.STEM+'.end']);self.assertEqual(trace,[(c.PRE,[]),(c.POST,[acks[0]])]);c.verify(REPO,root)
            put(root,c.POST,png_bytes(1,2))
            with self.assertRaisesRegex(ValueError,'dimensions'):c.verify(REPO,root)
    def test_pre_post_failure_withholds_ack(self):
        for fail,expected in ((c.PRE,[]),(c.POST,[c.STEM+'.start'])):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d).resolve();acks,_=self.fake_capture(root,fail);self.assertEqual(acks,expected)
                with self.assertRaises(ValueError):c.verify(REPO,root)
    def test_red_retention_exact_original(self):
        with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as dest:
            out=Path(d).resolve();self.fake_capture(out);R.failure(out,'lifecycle-incomplete',ValueError('synthetic'));s=io.BytesIO();m=R.pack(out,s,RUN,COMMIT,reason='lifecycle-incomplete');self.assertEqual(m['result'],'fail');self.assertIn(c.STEM+'.mp4',m['files']);s.seek(0);result=adapter.extract_failure_original(R,s,RUN,COMMIT,Path(dest));self.assertEqual(result['result'],'fail');self.assertEqual((Path(dest)/(c.STEM+'.mp4')).read_bytes(),b'original')
            s.seek(0);self.assertEqual(R.replay(REPO,s,RUN,COMMIT)['semanticReplay'],'not-claimed')
    def test_red_missing_or_insecure_explicit(self):
        for unsafe in (False,True):
            with tempfile.TemporaryDirectory() as d:
                out=Path(d).resolve();put(out,'run.log',b'x');R.failure(out,'lifecycle-incomplete',ValueError('synthetic'))
                if unsafe:put(out,c.STEM+'.mp4',b'x').chmod(0o644)
                s=io.BytesIO();m=R.pack(out,s,RUN,COMMIT,reason='lifecycle-incomplete');self.assertNotIn(c.STEM+'.mp4',m['files']);s.seek(0);R.check(s,RUN,COMMIT);detail=json.loads((out/adapter.RET).read_bytes());self.assertEqual(detail['reason'],'non-private' if unsafe else 'absent')
    def test_normalize_owned_file_without_content_change(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=put(root,'x',b'original');p.chmod(0o644);desc=c.stable_file(root,'x',100,normalize=True);self.assertEqual(desc['sha256'],c.sha(b'original'));self.assertEqual(p.stat().st_mode&0o777,0o600);os.link(p,root/'y')
            with self.assertRaises(ValueError):c.stable_file(root,'x',100,normalize=True)
    def test_full_exact_old_gate_and_synthetic_positive(self):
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
            for name in (c.PRE,c.POST):put(name,png_bytes())
            a=[]
            for phase,epoch in zip(c.PHASES,(43.1,44.01,44.02,44.3,44.9,45.05,71.01,71.1,71.2,71.3,71.4,71.5)):
                row=dict(phase=phase,epoch=epoch,monotonic_ns=round(epoch*1e9),uid=u,display='1')
                if phase in ('before-end','after-end'):
                    name=c.PRE if phase=='before-end' else c.POST;row.update(file=name,**c.png(out,name,[1206,2622]))
                if phase=='exit':row['code']=0
                a.append(c.canonical(row)+b'\n')
            put(c.AUDIT,b''.join(a));report=R.evaluate(REPO,out,COMMIT);self.assertEqual(report['version'],adapter.VERSION);self.assertEqual(report['visualReview'],'pending')
            archive=io.BytesIO();R.pack(out,archive,RUN,COMMIT,report=report);archive.seek(0);self.assertEqual(R.replay(REPO,archive,RUN,COMMIT)['semanticReplay'],'verified')
            # Supplemental evidence cannot overrule failing original span.
            short=[i*.25 for i in range(80)];put('pts.txt',(''.join(f'{t.STEM} {i} {x}\n' for i,x in enumerate(short))+f'DECODED {t.STEM} {len(short)} maxGap 0.25\n').encode())
            with self.assertRaisesRegex(ValueError,'capture span'):R.evaluate(REPO,out,COMMIT)
    def test_actual_age_red_worker_if_available(self):
        age=os.environ.get('EPUB16_TEST_AGE');keygen=os.environ.get('EPUB16_TEST_AGE_KEYGEN')
        if not age or not keygen:self.skipTest('local synthetic age unavailable')
        with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as dest,tempfile.TemporaryDirectory() as keys:
            root=Path(d).resolve();folder=Path(keys).resolve();key=folder/'synthetic.key';cipher=folder/'object.age';self.fake_capture(root)
            sp.run([keygen,'-o',str(key)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);recipient=sp.check_output([keygen,'-y',str(key)],text=True).strip();previous=R.RECIPIENT;R.RECIPIENT=recipient;old_umask=os.umask(0o077)
            try:
                R.failure(root,'lifecycle-incomplete',ValueError('synthetic'));self.assertEqual(R.seal(REPO,root,cipher,RUN,COMMIT,age=Path(age),native_failed=True),'fail')
                with tempfile.TemporaryFile() as clear:
                    sp.run([age,'-d','-i',str(key),str(cipher)],stdout=clear,stderr=sp.DEVNULL,check=True);clear.seek(0);self.assertEqual(adapter.extract_failure_original(R,clear,RUN,COMMIT,Path(dest))['result'],'fail')
                    self.assertEqual((Path(dest)/(c.STEM+'.mp4')).read_bytes(),b'original')
            finally:R.RECIPIENT=previous;os.umask(old_umask)
if __name__=='__main__':unittest.main()
