"""Actual exact source preparation and synthetic-only interrupted state replay."""
import json,plistlib,tempfile,unittest,uuid,subprocess as sp
from pathlib import Path
import prepare as p
import runner as r
REPO=Path.cwd().resolve()
class Tests(unittest.TestCase):
    def fixture(self,s,stage):
        m=p.module(REPO);left=m.epub(['番茄又称西红柿。','光合作用的英文是 photosynthesis。','苹果是一种水果。']);right=m.epub(['西红柿又称番茄。','Photosynthesis means 光合作用。','苹果是一家科技公司。']);raw={s.sha(left):left,s.sha(right):right};self.assertEqual(tuple(raw),s.ORIGINALS)
        cat=s.canonical(dict(volumes=[dict(id=d,file=d+'.epub') for d in s.ORIGINALS]));fixture={'catalog':cat};prefs={}
        for d,b in raw.items():
            k='owned.'+d;prefs[k]=s.canonical(dict(page=1,paragraphCount=3,bookmarks=[1]));prefs[k+'.paragraph']=1;fixture[k]=prefs[k];fixture[k+'.source']=b;fixture[k+'.paragraph']=b'Optional(1)'
        return dict(catalog=cat,fixture=plistlib.dumps(fixture),prefs=plistlib.dumps(prefs),decision=s.canonical([s.expected(stage in p.STAGES[:4])]),**raw)
    def test_exact_preparation_and_case_only_native_plan(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t).resolve()/'source';manifest=p.prepare(REPO,out);self.assertEqual(len(manifest['sourceSHA256']),134);self.assertEqual(manifest['case'],p.CASE);self.assertEqual(manifest['checkpointTestPostSHA256'],p.POST)
            raw=(out/p.TEST).read_bytes();self.assertEqual(p.sha(raw),p.POST)
            old,_=p.module(REPO).render(REPO,sp.check_output(['git','rev-parse','HEAD'],text=True).strip())
            split=b'    @MainActor func testInterruptedSuggestionSheetReopen()';self.assertEqual(raw.split(split)[0],old[p.TEST].split(split)[0]);tail=raw.split(split)[1].decode();self.assertEqual(tail.count('try checkpoint('),6)
            self.assertIn('app.terminate();XCTAssertTrue(app.wait(for:.notRunning,timeout:15))',tail);self.assertIn('launch(app,seed:false,fault:false);selectAlias(app)',tail);self.assertNotIn('fixture-decision-malformed',tail);self.assertNotIn('fault:true',tail)
            self.assertLess(tail.index('try checkpoint("list-open")'),tail.index('mark("terminate")'));self.assertLess(tail.index('mark("not-running")'),tail.index('try checkpoint("interrupted")'));self.assertLess(tail.index('try checkpoint("interrupted")'),tail.index('mark("relaunch")'))
            commands=p.module(REPO).command_plan(out,str(uuid.uuid4()).upper(),p.CASE,Path(t)/'result.xcresult');self.assertEqual([x for x in commands[2] if x.startswith('-only-testing:')],['-only-testing:'+p.CASE])
            mods=r.modules(REPO);self.assertEqual(mods['lifecycle'].CASE,p.CASE);self.assertEqual(mods['host'].CASE,p.CASE);self.assertEqual(mods['state'].STAGES,p.STAGES);mods['lifecycle'].check_sources(REPO,out,manifest)
    def test_interrupted_state_exact_and_negatives(self):
        s=r.state_module(REPO);rows={n:self.fixture(s,n) for n in p.STAGES};self.assertEqual(s.validate_prefix(rows)['stages'],6)
        for name,raw in (('interrupted',b'broken'),('reopened',s.canonical([s.expected(False)])),('final',s.canonical([s.expected(True)]))):
            bad={n:self.fixture(s,n) for n in p.STAGES};bad[name]['decision']=raw
            with self.assertRaises(ValueError):s.validate_prefix(bad)
        bad={n:self.fixture(s,n) for n in p.STAGES};bad['interrupted']['decision']+=b' '
        with self.assertRaisesRegex(ValueError,'grouped decision changed'):s.validate_prefix(bad)
        bad={n:self.fixture(s,n) for n in p.STAGES};q=plistlib.loads(bad['final']['prefs']);q['owned.'+s.ORIGINALS[0]+'.paragraph']=0;bad['final']['prefs']=plistlib.dumps(q)
        with self.assertRaises(ValueError):s.validate_prefix(bad)
    def test_actual_checkpoint_replay_and_interruption_marker_binding_synthetic(self):
        mods=r.modules(REPO);s=mods['state'];host=mods['host'];h=host.module(REPO,'ci/archive-live-host-draft/host.py');identity=dict(case=p.CASE,udid=str(uuid.uuid4()).upper(),name='DuoF04Interrupt-'+str(uuid.uuid4()),since=1.,binaries={},pluginSHA256='a'*64)
        with tempfile.TemporaryDirectory() as t:
            out=Path(t).resolve();root=out/'f04-interrupted-state';root.mkdir(mode=0o700);(root/'session.json').write_bytes(s.canonical(identity));session='f04-interrupt-'+str(uuid.uuid4());times={}
            for i,n in enumerate(p.STAGES):
                t=10.+i*5;nonce=str(uuid.uuid4()).upper();req=s.canonical(dict(name=n,nonce=nonce,time=str(t)));raw=s.canonical(dict(stage=n,session=session,request=s.blob(req),requestEpoch=t,requestMtime=t,observedAt=t+.5,snapshot={k:s.blob(v) for k,v in self.fixture(s,n).items()}));(root/(n+'.json')).write_bytes(raw);(root/(n+'.ack.json')).write_bytes(s.canonical(dict(stage=n,ack=s.blob(nonce.encode()),stateSHA256=s.sha(raw),observedAt=t+1)));times[n]=(t,t+.5,t+1)
            for f in root.iterdir():f.chmod(0o600)
            result=host.replay(h,out,identity);self.assertEqual(result['stages'],6);self.assertEqual(result['checkpointEpochs'],times)
            log='\n'.join(('F04_INTERRUPT_STAGE grouped 10.0','F04_INTERRUPT_STAGE list-open 15.0','F04_INTERRUPT_ACTION terminate 16.0','F04_INTERRUPT_ACTION not-running 17.0','F04_INTERRUPT_STAGE interrupted 20.0','F04_INTERRUPT_ACTION relaunch 21.0','F04_INTERRUPT_STAGE reopened 25.0','F04_INTERRUPT_STAGE ungrouped 30.0','F04_INTERRUPT_STAGE final 35.0')).encode()
            self.assertEqual(r.interrupt_binding(log,times)['actions'],['terminate','not-running','relaunch'])
            with self.assertRaises(ValueError):r.interrupt_binding(log.replace(b'not-running 17.0',b'not-running 22.0'),times)
            with self.assertRaises(ValueError):r.interrupt_binding(log.replace(b'relaunch 21.0',b'relaunch 20.1'),times)
            with self.assertRaises(ValueError):r.interrupt_binding(log.replace(b'F04_INTERRUPT_STAGE reopened 25.0',b'F04_INTERRUPT_STAGE reopened 26.0'),times)
            # Move prior capture after next request while preserving ACK hash
            # and local per-stage chronology: new replay must reject.
            pth=root/'grouped.json';v=s.jsonobj(pth.read_bytes());v['observedAt']=16.;raw=s.canonical(v);pth.write_bytes(raw);ack=root/'grouped.ack.json';a=s.jsonobj(ack.read_bytes());a['observedAt']=17.;a['stateSHA256']=s.sha(raw);ack.write_bytes(s.canonical(a))
            with self.assertRaisesRegex(ValueError,'overlap before prior'):host.replay(h,out,identity)
if __name__=='__main__':unittest.main()
