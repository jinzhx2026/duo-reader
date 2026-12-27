"""Offline exact derivation, synthetic witness and original short-span negatives."""
import io,json,os,struct,sys,tempfile,time,types,unittest,uuid,zlib
from pathlib import Path
from unittest.mock import patch
import closure as c
REPO=Path(sys.argv.pop(1)).resolve();B=c.module(REPO,c.BOUNDARY,c.BOUNDARY_SHA);BOOT=c.module(REPO,c.BOOT,c.BOOT_SHA);T=BOOT.module(REPO,BOOT.TARGET)
def png_bytes(w=1206,h=2622):
    def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0'*((w+1)*h)))+chunk(b'IEND',b'')
def runner(root,uid):
    p=root/'Devices'/uid/'data'/'Containers'/'Data'/'Application'/str(uuid.uuid4()).upper()/'Documents'/('phone-layout-'+str(uuid.uuid4()).upper());p.mkdir(parents=True);end=p/(c.STEM+'.end');end.write_text(str(time.time()));return end
class Tests(unittest.TestCase):
    def test_exact_derivation_and_no_test_route_changes(self):
        new=c.transformed_test(REPO);self.assertEqual(c.sha(new),c.NEW_TEST);old=T.transform_test(REPO)
        inverse=new.decode().replace(c.WITNESS_SWIFT,'').replace(c.WITNESS_LOOP,'').replace('''            if clip == "01-epub16-return", phase == "end", !witnessed {
                throw NSError(domain: "D09PrequitWitness", code: 3)
            }
''','');self.assertEqual(inverse.encode(),old);self.assertEqual(new.count(b'XCUIScreen.main.screenshot().pngRepresentation'),1);self.assertEqual(new.count(b'try signal('),2)
        s=c.shell_source(REPO);self.assertEqual(c.sha(s),c.NEW_RUNNER);self.assertEqual(s.replace((c.FOLDER+'/closure.py').encode(),b'ci/epub-targeted-resume-draft/target.py'),BOOT.run_source(REPO))
        self.assertEqual(c.sha(c.clip_source(REPO)),c.NEW_CLIP);self.assertNotIn(b'screenshot(',c.clip_source(REPO));self.assertEqual(c.clip_source(REPO).count(b'time.sleep(.8)'),2);self.assertIn(b'rec.ack(end)',c.clip_source(REPO));c.derived(REPO)
    def simulate(self,root,*,wrong=None):
        uid=str(uuid.uuid4()).upper();end=runner(root,uid);out=root/'out';out.mkdir(mode=0o700);proc=types.SimpleNamespace(poll=lambda:None);test=types.SimpleNamespace(poll=lambda:None);real=c.exclusive
        def create(p,b):
            real(p,b)
            if p.name.endswith('witness-request'):
                if wrong=='missing':return
                nonce=b.decode();actual=time.time();up=time.monotonic();png=png_bytes(1,2) if wrong=='dimensions' else png_bytes()
                reply=dict(nonce=str(uuid.uuid4()).upper() if wrong=='nonce' else nonce,began=actual-1 if wrong=='stale' else actual,captured=actual,uptimeBegan=up,uptimeCaptured=up,bytes=len(png),screenCount=2 if wrong=='screens' else 1);real(end.parent/(end.name+'.witness-png'),png);real(end.parent/(end.name+'.witness-done'),json.dumps(reply).encode())
        with patch.object(c,'exclusive',side_effect=create):
            if wrong=='missing':
                clock=iter((1.,9.))
                with patch.object(c.time,'monotonic',side_effect=lambda:next(clock)):
                    with self.assertRaisesRegex(ValueError,'unavailable'):c.witness(B,out,uid,'1',end,[1206,2622],proc,test)
            elif wrong:
                with self.assertRaises(ValueError):c.witness(B,out,uid,'1',end,[1206,2622],proc,test)
            else:
                d=c.witness(B,out,uid,'1',end,[1206,2622],proc,test);self.assertEqual(d['sha256'],c.sha(png_bytes()));self.assertEqual((out/c.POST).read_bytes(),png_bytes());self.assertFalse((end.parent/(end.name+'.ack')).exists());self.assertEqual(c.reply((out/c.REPLY).read_bytes(),d['nonce'],d['bytes'])['bytes'],d['bytes'])
    def test_real_protocol_synthetic_success(self):
        with tempfile.TemporaryDirectory() as d:self.simulate(Path(d).resolve())
    def test_nonce_wrong_dimensions_missing_and_stale(self):
        for wrong in ('dimensions','nonce','missing','stale','screens'):
            with self.subTest(wrong=wrong),tempfile.TemporaryDirectory() as d:self.simulate(Path(d).resolve(),wrong=wrong)
    def test_wrong_device_repeated_or_linked_path(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();uid=str(uuid.uuid4()).upper();end=runner(root,uid);out=root/'out';out.mkdir(mode=0o700);proc=types.SimpleNamespace(poll=lambda:None)
            with self.assertRaises(ValueError):c.witness(B,out,str(uuid.uuid4()).upper(),'1',end,[1206,2622],proc,proc)
            (end.parent/(end.name+'.witness-request')).write_text('already')
            with self.assertRaisesRegex(ValueError,'fresh'):c.witness(B,out,uid,'1',end,[1206,2622],proc,proc)
            linked=root/'link';linked.symlink_to(end)
            with self.assertRaises(ValueError):c.stable_read(linked,4096)
    def test_private_audit_replay_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();uid=str(uuid.uuid4()).upper();nonce=str(uuid.uuid4()).upper();pixels=[1206,2622];data=png_bytes();c.exclusive(root/c.POST,data);raw=B.canonical(dict(nonce=nonce,began=72.2,captured=72.3,uptimeBegan=100.,uptimeCaptured=100.1,bytes=len(data),screenCount=1));c.exclusive(root/c.REPLY,raw);c.exclusive(root/'phone.json',B.canonical(dict(udid=uid,display='1',case=c.CASE,pixels=pixels)))
            rows=[]
            for phase,epoch in zip(c.PHASES,(43.1,44.01,44.9,45.05,71.01,72.,72.5,72.6,73.,73.05)):
                row=dict(phase=phase,uid=uid,display='1',epoch=epoch,monotonic_ns=round(epoch*1e9))
                if phase=='after-end':row.update(file=c.POST,bytes=len(data),sha256=c.sha(data),nonce=nonce,replySHA256=c.sha(raw),requestEpoch=72.1)
                if phase=='exit':row['code']=0
                rows.append(row)
            audit=b''.join(B.canonical(x)+b'\n' for x in rows);c.exclusive(root/c.AUDIT,audit)
            clips=b''.join(B.canonical(dict(clip=c.STEM,phase=p,epoch=t))+b'\n' for p,t in zip(('request','ready','released','result','stop','original'),(43.,44.,45.,71.,73.1,73.2)));c.exclusive(root/'clips.jsonl',clips);c.verify(REPO,root)
            changed=[dict(x) for x in rows];changed[6]['nonce']=str(uuid.uuid4()).upper();(root/c.AUDIT).write_bytes(b''.join(B.canonical(x)+b'\n' for x in changed))
            with self.assertRaises(ValueError):c.verify(REPO,root)
            (root/c.AUDIT).write_bytes(audit);(root/c.POST).write_bytes(png_bytes(1,2))
            with self.assertRaises(ValueError):c.verify(REPO,root)
    def test_old_original_span_unchanged_with_extra_witness(self):
        rows=list(zip(T.STAGES,[10.,20.,25.,30.,40.,41.,50.,51.,52.,60.,61.,62.,94.,95.]));events=[dict(clip=T.STEM,phase=p,epoch=x,**k) for p,x,k in zip(('request','ready','released','result','stop','original'),(43.,44.,45.,98.,105.,106.),(dict(runner=42.),{},{},dict(runner=97.186),{},{}))]
        with self.assertRaisesRegex(ValueError,'original capture span'):T.interval(rows,events,[0.,48.683333])
        with self.assertRaisesRegex(ValueError,'original capture span'):T.interval(rows,events,[0.,50.])
        self.assertEqual(T.interval(rows,events,[0.,51.])['captureSpan'],51.)
if __name__=='__main__':unittest.main()
