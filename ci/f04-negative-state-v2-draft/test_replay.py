"""Exact synthetic state/ACK counterexamples, no native or actual receipt."""
import io,os,plistlib,subprocess as sp,tempfile,unittest,uuid
from pathlib import Path
import receipt_v2 as v
REPO=Path.cwd().resolve();COMMIT=v.git(REPO,'rev-parse','HEAD').decode().strip()
class Replay(unittest.TestCase):
    def fixture(self,state,prep,stage,wrong=False):
        m=prep.module(REPO);left=m.epub(['番茄又称西红柿。','光合作用的英文是 photosynthesis。','苹果是一种水果。']);right=m.epub(['西红柿又称番茄。','Photosynthesis means 光合作用。','苹果是一家科技公司。']);raw={state.sha(left):left,state.sha(right):right};self.assertEqual(tuple(raw),state.ORIGINALS)
        cat=state.canonical(dict(volumes=[dict(id=d,file=d+'.epub') for d in state.ORIGINALS]));fixture={'catalog':cat};prefs={}
        for i,(d,b) in enumerate(raw.items()):
            k='owned.'+d;prefs[k]=state.canonical(dict(page=1,paragraphCount=3,bookmarks=[1]));prefs[k+'.paragraph']=1;fixture[k]=prefs[k];fixture[k+'.source']=b;fixture[k+'.paragraph']=b'Optional(99)' if wrong and i==0 else b'Optional(1)'
        decision=b'broken' if stage.startswith('malformed') else state.canonical([state.expected(True),state.expected(True)] if stage.startswith('duplicate') else [state.expected(stage=='baseline')])
        return dict(catalog=cat,fixture=plistlib.dumps(fixture),prefs=plistlib.dumps(prefs),decision=decision,**raw)
    def evidence(self,mods,out,overlap=False,wrong=False):
        s=mods['state'];folder=out/'f04-state';folder.mkdir(mode=0o700);identity=dict(case=mods['host'].CASE,udid=str(uuid.uuid4()).upper(),name='DuoF04-'+str(uuid.uuid4()),since=1.,binaries={},pluginSHA256='a'*64)
        (folder/'session.json').write_bytes(s.canonical(identity));session='f04-native-'+str(uuid.uuid4())
        for j,n in enumerate(s.STAGES):
            epoch=10.+j if overlap else 10.+j*5;observed=30.+j if overlap else epoch+1;ack=31.+j if overlap else epoch+2;nonce=str(uuid.uuid4()).upper();req=s.canonical(dict(name=n,nonce=nonce,time=str(epoch)))
            value=s.canonical(dict(stage=n,session=session,request=s.blob(req),requestEpoch=epoch,requestMtime=epoch,observedAt=observed,snapshot={k:s.blob(x) for k,x in self.fixture(s,mods['prepare_runner'],n,wrong).items()}))
            (folder/(n+'.json')).write_bytes(value);(folder/(n+'.ack.json')).write_bytes(s.canonical(dict(stage=n,ack=s.blob(nonce.encode()),stateSHA256=s.sha(value),observedAt=ack)))
        for p in folder.iterdir():p.chmod(0o600)
        return identity
    def test_exact_replay_overlap_counterexample_old_accepts_new_rejects(self):
        old=v.old_receipt(REPO);new=v.load(REPO,COMMIT);a=old.modules(REPO);b=new.modules(REPO);h=a['host'].module(REPO,'ci/archive-live-host-draft/host.py')
        with tempfile.TemporaryDirectory() as t:
            out=Path(t).resolve();identity=self.evidence(a,out,overlap=True)
            self.assertEqual(a['host'].replay(h,out,identity)['stages'],7)
            with self.assertRaisesRegex(ValueError,'overlap before prior'):b['host'].replay(h,out,identity)
        with tempfile.TemporaryDirectory() as t:
            out=Path(t).resolve();identity=self.evidence(a,out)
            self.assertEqual(b['host'].replay(h,out,identity)['stages'],7)
            # A legitimate next request can precede post-ACK readback, but
            # not the prior capturedAt. Preserve this race tolerance.
            root=out/'f04-state';p=root/'baseline.ack.json';obj=a['state'].jsonobj(p.read_bytes());obj['observedAt']=16.;p.write_bytes(a['state'].canonical(obj))
            self.assertEqual(b['host'].replay(h,out,identity)['stages'],7)
    def test_exact_baseline_anchor_old_accepts_new_rejects_and_live_bound(self):
        a=v.old_receipt(REPO).modules(REPO);b=v.load(REPO,COMMIT).modules(REPO);self.assertIs(b['host'].st,b['state']);self.assertIs(b['lifecycle'].st,b['state'])
        bad={n:self.fixture(a['state'],a['prepare_runner'],n,True) for n in a['state'].STAGES};self.assertEqual(a['state'].validate_prefix(bad)['stages'],7)
        with self.assertRaisesRegex(ValueError,'baseline serialized anchor mismatch'):b['state'].validate_prefix(bad)
        valid={n:self.fixture(b['state'],b['prepare_runner'],n) for n in b['state'].STAGES};self.assertEqual(b['state'].validate_prefix(valid)['stages'],7)
    def test_distinct_failure_receipt_identity(self):
        old=v.old_receipt(REPO);new=v.load(REPO,COMMIT)
        with tempfile.TemporaryDirectory() as t:
            out=Path(t).resolve();p=out/'cleanup.json';p.write_bytes(b'{}');p.chmod(0o600)
            stream=io.BytesIO();manifest=new.pack(out,stream,'123',COMMIT,reason='lifecycle-incomplete');self.assertEqual(manifest['version'],'F04-NEGATIVE-2');stream.seek(0);self.assertEqual(new.check(stream,'123',COMMIT)[0],manifest)
            stream.seek(0)
            with self.assertRaises(ValueError):old.check(stream,'123',COMMIT)
            earlier=io.BytesIO();old.pack(out,earlier,'123',COMMIT,reason='lifecycle-incomplete');earlier.seek(0)
            with self.assertRaises(ValueError):new.check(earlier,'123',COMMIT)
if __name__=='__main__':unittest.main()
