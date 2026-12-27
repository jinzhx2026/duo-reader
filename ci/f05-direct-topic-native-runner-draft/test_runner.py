"""Actual exact source and synthetic nine-state replay; no native."""
import json,plistlib,struct,subprocess as sp,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import prepare as p
import runner as r
REPO=Path.cwd().resolve()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mods=r.modules(REPO);cls.state=cls.mods['state'];u=p.ui(REPO);e=u.module(REPO,sp.check_output(['git','rev-parse','HEAD'],text=True).strip(),u.F04,'f05_synthetic_exact_epub')
        cls.original={r.NORTH:e.epub(['灯塔与航线记录北岸。','夏日旧笺。']),r.SOUTH:e.epub(['灯塔与航线记录南岸。','夏日旧笺。'])}
        cls.changed=e.epub(['灯塔与航线记录南岸。','冬日旧笺。'])
    def setUp(self):
        self.s=self.state
    def fixture(self,stage):
        s=self.s;cat=s.canonical(dict(volumes=[dict(id=d,title='航迹',author='自编',file=d+'.epub') for d in (r.NORTH,r.SOUTH)]));fixture={'catalog':cat};prefs={}
        for digest,raw in self.original.items():
            key='owned.'+digest;prefs[key]=s.canonical(dict(page=1,paragraphCount=2,bookmarks=[1],visited=[0],extracts=[dict(index=0,text=r.QUOTES[digest],capturedRevision='import-1:'+digest,terms=['灯塔','航线'])]));prefs[key+'.paragraph']=1
            fixture[key]=prefs[key];fixture[key+'.source']=raw;fixture[key+'.paragraph']=b'Optional(1)'
        return dict(catalog=cat,fixture=plistlib.dumps(fixture),prefs=plistlib.dumps(prefs),**{r.NORTH:self.original[r.NORTH],r.SOUTH:self.changed if stage=='stale-south' else self.original[r.SOUTH]})
    def test_exact_actual_prepared_ui_and_host_unchanged_actions(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d).resolve()/'build';m=p.prepare(REPO,out);self.assertEqual(len(m['sourceSHA256']),134);self.assertEqual(m['checkpointStages'],list(p.STAGES));self.assertEqual(m['checkpointTestPostSHA256'],p.POST)
            raw=(out/p.TEST).read_bytes();self.assertEqual(p.sha(raw),p.POST)
            self.assertEqual(raw.count(b'try checkpoint('),9);self.assertIn(b'F05_DIRECT_STAGE',raw);self.assertIn(b'F05DirectHostRequired',raw)
            uninstrumented,base=p.ui(REPO).render(REPO,sp.check_output(['git','rev-parse','HEAD'],text=True).strip())
            old=uninstrumented[p.TEST].decode();new=raw.decode();start=new.index('        let folder =');end=new.index('        let app = XCUIApplication()',start)
            original=new[:start]+new[end:];original='\n'.join(x for x in original.split('\n') if 'try checkpoint(' not in x)
            self.assertEqual(original,old)
            host=self.mods['host'];l=self.mods['lifecycle'];self.assertEqual(host.CASE,l.CASE);self.assertEqual(set(host.LIMITS),{'catalog','fixture','prefs',r.NORTH,r.SOUTH})
            self.assertEqual(self.mods['state'].STAGES,p.STAGES);l.check_sources(REPO,out,m)
            cmds=p.module(REPO).command_plan(out,str(uuid.uuid4()).upper(),p.CASE,Path(d)/'result.xcresult')
            self.assertEqual([a for a in cmds[2] if a.startswith('-only-testing:')],['-only-testing:'+p.CASE])
            decoder=l.original_adapter(REPO,host.module(REPO,'ci/archive-live-host-draft/host.py'));self.assertEqual(decoder.STEM,r.STEM);self.assertLess(r.lifecycle_source(REPO).index(b'bound=precompile_original'),r.lifecycle_source(REPO).index(b'u=lease.create()'));self.assertIn(b'"01-f05-direct"',decoder.decoder_source(REPO))
    def test_exact_state_prefix_and_stale_only(self):
        s=self.s;rows={n:self.fixture(n) for n in r.STAGES};self.assertEqual(s.validate_prefix(rows)['stages'],9)
        for stage,digest,content in (('stale-south',r.SOUTH,self.original[r.SOUTH]),('south-direct',r.SOUTH,self.changed),('restored-south',r.SOUTH,self.changed),('stale-south',r.NORTH,b'wrong')):
            bad={n:self.fixture(n) for n in r.STAGES};bad[stage][digest]=content
            with self.assertRaisesRegex(ValueError,'original'):s.validate_prefix(bad)
        for change in ('anchor','record','fixture'):
            bad={n:self.fixture(n) for n in r.STAGES};key='owned.'+r.NORTH
            if change=='anchor':
                q=plistlib.loads(bad['child-north']['prefs']);q[key+'.paragraph']=0;bad['child-north']['prefs']=plistlib.dumps(q)
            elif change=='record':
                q=plistlib.loads(bad['parent-south']['prefs']);v=s.jsonobj(q[key]);v['page']=0;q[key]=s.canonical(v);bad['parent-south']['prefs']=plistlib.dumps(q)
            else:
                q=plistlib.loads(bad['restart']['fixture']);q[key+'.paragraph']=b'Optional(99)';bad['restart']['fixture']=plistlib.dumps(q)
            with self.assertRaises(ValueError):s.validate_prefix(bad)
    def test_read_only_actual_replay_chronology_and_markers(self):
        host=self.mods['host'];s=self.s;h=host.module(REPO,'ci/archive-live-host-draft/host.py');identity=dict(case=p.CASE,udid=str(uuid.uuid4()).upper(),name='DuoF05Direct-'+str(uuid.uuid4()),since=1.,binaries={},pluginSHA256='a'*64)
        with tempfile.TemporaryDirectory() as d:
            out=Path(d).resolve();folder=out/'f05-direct-state';folder.mkdir(mode=0o700);(folder/'session.json').write_bytes(s.canonical(identity));session='f05-direct-'+str(uuid.uuid4());times={}
            for i,n in enumerate(r.STAGES):
                t=10.+i*5;nonce=str(uuid.uuid4()).upper();req=s.canonical(dict(name=n,nonce=nonce,time=str(t)));raw=s.canonical(dict(stage=n,session=session,request=s.blob(req),requestEpoch=t,requestMtime=t,observedAt=t+.5,snapshot={k:s.blob(v) for k,v in self.fixture(n).items()}));(folder/(n+'.json')).write_bytes(raw);(folder/(n+'.ack.json')).write_bytes(s.canonical(dict(stage=n,ack=s.blob(nonce.encode()),stateSHA256=s.sha(raw),observedAt=t+1)));times[n]=(t,t+.5,t+1)
            for f in folder.iterdir():f.chmod(0o600)
            result=host.replay(h,out,identity);self.assertEqual(result['stages'],9);self.assertEqual(result['checkpointEpochs'],times)
            log='\n'.join(f'F05_DIRECT_STAGE {n} {t[0]}' for n,t in times.items()).encode();self.assertEqual(r.marker_binding(log,times)['stages'],list(r.STAGES))
            with self.assertRaises(ValueError):r.marker_binding(log.replace(b'stale-south 25.0',b'stale-south 26.0'),times)
            with self.assertRaises(ValueError):r.marker_binding(log+b'\nF05_DIRECT_STAGE restart 60.0',times)
            pth=folder/'baseline.json';v=s.jsonobj(pth.read_bytes());v['observedAt']=16.;raw=s.canonical(v);pth.write_bytes(raw);ack=folder/'baseline.ack.json';a=s.jsonobj(ack.read_bytes());a['observedAt']=17.;a['stateSHA256']=s.sha(raw);ack.write_bytes(s.canonical(a))
            with self.assertRaisesRegex(ValueError,'overlap before prior'):host.replay(h,out,identity)
    def test_exact_precompiled_decoder_binding_and_encoded_metadata_synthetic(self):
        # Actual source and original table verifier; only compiler/decoder
        # processes and MP4 metadata are synthetic, never actual movie.
        f=self.mods['host'];l=self.mods['lifecycle'];h=f.module(REPO,'ci/archive-live-host-draft/host.py');o=l.original_adapter(REPO,h)
        def box(k,v):return struct.pack('>I4s',len(v)+8,k)+v
        def full(k,v):return box(k,b'\0'*4+v)
        visual=bytearray(78);struct.pack_into('>HH',visual,24,1206,2622)
        stsd=full(b'stsd',struct.pack('>I',1)+box(b'hvc1',visual));stsz=full(b'stsz',struct.pack('>II',1,3));stts=full(b'stts',struct.pack('>III',1,3,150));mdhd=full(b'mdhd',struct.pack('>IIII',0,0,600,450)+b'\0'*4);hdlr=full(b'hdlr',b'\0'*4+b'vide'+b'\0'*12)
        raw=box(b'mdat',b'xxx')+box(b'moov',box(b'trak',box(b'mdia',mdhd+hdlr+box(b'minf',box(b'stbl',stsd+stsz+stts)))))
        with tempfile.TemporaryDirectory() as d:
            out=Path(d).resolve();calls=[]
            def compiler(repo,cmd):
                calls.append('compile');self.assertEqual(cmd[:3],['xcrun','swiftc','-O']);self.assertEqual(Path(cmd[3]).read_bytes(),o.decoder_source(REPO));binary=Path(cmd[-1]);binary.write_bytes(b'synthetic executable');binary.chmod(0o700)
            def decoder(binary,root,stream):
                calls.append('decode');self.assertEqual(binary.read_bytes(),b'synthetic executable')
                stream.write(f'{o.STEM} 0 0.0\n{o.STEM} 1 0.25\n{o.STEM} 2 0.5\nDECODED {o.STEM} 3 maxGap 0.25 codec hevc\n'.encode())
            with patch.object(r.time,'time',return_value=10.):
                bound=r.precompile_original(REPO,out,h,o,compiler=compiler,toolchain=r.TOOLCHAIN)
            movie=out/(o.STEM+'.mp4');movie.write_bytes(raw);movie.chmod(0o600);original=o.identity(out)
            binary=out/'decoder-bound/decode';binary.write_bytes(b'changed executable')
            with self.assertRaisesRegex(ValueError,'binding changed'):r.decode_precompiled(REPO,out,h,o,bound,decoder=decoder,toolchain=r.TOOLCHAIN)
            binary.write_bytes(b'synthetic executable')
            with patch.object(r.time,'time',return_value=20.):
                r.decode_precompiled(REPO,out,h,o,bound,decoder=decoder,toolchain=r.TOOLCHAIN)
            self.assertEqual(calls,['compile','decode']);self.assertEqual(o.verify_samples(REPO,out,recorded_identity=original)['samples']['count'],3)
            events=[dict(event='created',epoch=11.),dict(event='record-stop',epoch=19.),dict(event='state-and-original-replay',epoch=21.)]
            self.assertEqual(r.verify_precompile(REPO,out,h,o,events),bound)
            events[0]['epoch']=9.
            with self.assertRaisesRegex(ValueError,'chronology'):r.verify_precompile(REPO,out,h,o,events)
            events[0]['epoch']=11.;used=out/'precompile-used.json';v=r.jsonobj(used.read_bytes());v['binding']['binarySHA256']='f'*64;used.write_bytes(h.canonical(v))
            with self.assertRaisesRegex(ValueError,'usage binding'):r.verify_precompile(REPO,out,h,o,events)
if __name__=='__main__':unittest.main()
