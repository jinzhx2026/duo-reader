"""Source-only exact reconstruction and synthetic passive-state negatives, no native."""
import json,plistlib,sys,tempfile,unittest,uuid,time,types
from pathlib import Path
import prepare as p,state as s,host as h
REPO=Path(sys.argv.pop(1)).resolve()
class T(unittest.TestCase):
 def states(self):
  token=str(uuid.uuid4()).upper();renewed=str(uuid.uuid4()).upper()
  records={k:s.canonical(dict(page=0,visited=[0],bookmarks=[])) for k in s.BOOKS}
  values=[{},records,dict(records,**{s.KEY:token}),dict(records,**{s.KEY:token}),dict(records,**{s.KEY:''}),dict(records,**{s.KEY:renewed}),dict(records,**{s.KEY:''})]
  modes=('desk','disabled','unavailable','available-idle','disabled','unavailable','disabled')
  return {n:dict(mode=mode,snapshot=s.snapshot(plistlib.dumps(value))) for n,mode,value in zip(s.STAGES,modes,values)}
 def test_exact_actual_final30_only_new_ui(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d).resolve()/'prepared';m=p.prepare(REPO,out)
   self.assertEqual(len(m['actualFinal30']),30);self.assertEqual(len(m['sourceSHA256']),130);self.assertEqual(m['diagnosticDelta'],{p.TEST:p.TEST_SHA});self.assertEqual(m['e07'],p.POST)
   for n,b in m['actualFinal30'].items():self.assertEqual(p.sha((out/n).read_bytes()),b)
   test=(out/p.TEST).read_text();self.assertIn('app.launchArguments = []',test);self.assertIn('try visit(2, title: "夜行手记")',test);self.assertIn('try visit(0, title: "雾港来信")',test)
   self.assertNotIn('tap("atlas-summarize")',test);self.assertNotIn('action.tap()',test);self.assertNotIn('UserDefaults',test);self.assertNotIn('LanguageModelSession',test)
   atlas=(out/'DuoReader/AtlasCard.swift').read_text();self.assertLess(atlas.index('excerpt("甲"'),atlas.index('if let blocked'))
   self.assertLess(atlas.index('guard let ticket = scheduled else { return }'),atlas.index('let session = LanguageModelSession'))
 def test_passive_state_cycles_and_no_result_claim(self):
  r=s.validate_prefix(self.states());self.assertEqual((r['checkpoints'],r['consentCycles'],r['sampleRecords']),(7,2,2));self.assertEqual(r['modelInference'],'not-requested')
 def test_stale_cold_token_reuse_and_wrong_mode(self):
  for stage,edit in [('cold-on',lambda r:r['snapshot'].update(token=str(uuid.uuid4()).upper())),('pair-reenabled',lambda r:r['snapshot'].update(token=rows['pair-on']['snapshot']['token'])),('pair-revoked',lambda r:r.update(mode='available-idle'))]:
   rows=self.states();edit(rows[stage])
   with self.assertRaises(ValueError):s.validate_prefix(rows)
 def test_seed_legacy_and_reading_record_drift(self):
  with self.assertRaises(ValueError):s.snapshot(plistlib.dumps({s.LEGACY:True}))
  with self.assertRaises(ValueError):s.snapshot(plistlib.dumps({'reader.sample.river':b'x'}))
  rows=self.states();rows['initial-off']['snapshot']['records']=rows['pair-off']['snapshot']['records']
  with self.assertRaises(ValueError):s.validate_prefix(rows)
  for value in (dict(page=0,visited=[False],bookmarks=[]),dict(page=1,visited=[0],bookmarks=[]),dict(page=0,visited=[0],bookmarks=[0]),dict(page=0,visited=[0],bookmarks=[],annotations={'0':{'text':'unexpected'}})):
   rows=self.states();rows['cold-on']['snapshot']['records'][s.BOOKS[0]]=s.blob(s.canonical(value))
   with self.assertRaises(ValueError):s.validate_prefix(rows)
 def test_replay_all_seven_ack_and_rehashed_token_revoke_negative(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d).resolve();root=out/'e07-state';root.mkdir(mode=0o700)
   h0=h.module(REPO,h.PRIMITIVES,h.PRIMITIVES_SHA)
   identity=dict(case=h.CASE,udid=str(uuid.uuid4()).upper(),name='DuoE07-'+str(uuid.uuid4()),since=100,binaries={h.BUNDLE:'a'*64,h.RUNNER:'b'*64},pluginSHA256='c'*64)
   def put(n,v):p=root/n;p.write_bytes(s.canonical(v));p.chmod(0o600)
   put('session.json',identity);session='e07-consent-'+str(uuid.uuid4());rows=self.states()
   for i,stage in enumerate(s.STAGES):
    t=101+i;nonce=str(uuid.uuid4());request=s.canonical(dict(name=stage,nonce=nonce,time=str(t),mode=rows[stage]['mode']))
    snap=rows[stage]['snapshot'];pref={k:s.unblob(b) for k,b in snap['records'].items()};token=snap['token']
    if token is not None:pref[s.KEY]=token
    v=dict(stage=stage,session=session,request=s.blob(request),requestEpoch=t,requestMtime=t,observedAt=t+.1,prefs=s.blob(plistlib.dumps(pref)),state=rows[stage]);put(stage+'.json',v)
    put(stage+'.ack.json',dict(stage=stage,stateSHA256=s.sha(s.canonical(v)),ack=s.blob(nonce.encode()),observedAt=t+.2))
   self.assertEqual(h.replay(h0,out,identity)['checkpoints'],7)
   n='pair-revoked';v=s.obj((root/(n+'.json')).read_bytes());v['state']['snapshot']['token']=rows['pair-on']['snapshot']['token'];put(n+'.json',v)
   a=s.obj((root/(n+'.ack.json')).read_bytes());a['stateSHA256']=s.sha(s.canonical(v));put(n+'.ack.json',a)
   with self.assertRaisesRegex(ValueError,'raw preference snapshot mismatch'):h.replay(h0,out,identity)
   raw=plistlib.loads(s.unblob(v['prefs'],4<<20));raw[s.KEY]=rows['pair-on']['snapshot']['token'];v['prefs']=s.blob(plistlib.dumps(raw));put(n+'.json',v);a['stateSHA256']=s.sha(s.canonical(v));put(n+'.ack.json',a)
   with self.assertRaisesRegex(ValueError,'consent revoked/default off'):h.replay(h0,out,identity)
 def test_actual_local_runner_ACK_guard_synthetic_state_only(self):
  with tempfile.TemporaryDirectory() as d:
   top=Path(d).resolve();out=top/'out';out.mkdir(mode=0o700);runner=top/'runner';folder=runner/'Documents'/('e07-consent-'+str(uuid.uuid4()));folder.mkdir(parents=True)
   h0=h.module(REPO,h.PRIMITIVES,h.PRIMITIVES_SHA);base=self.states()
   class Native:
    udid=str(uuid.uuid4()).upper();name='DuoE07-'+str(uuid.uuid4());since=time.time()-1;binaries={h.BUNDLE:'a'*64,h.RUNNER:'b'*64};plugin='c'*64
    current=base['initial-off']['snapshot']
    def runner(self):return runner
    def snapshot(self):
     pref={k:s.unblob(b) for k,b in self.current['records'].items()};token=self.current['token']
     if token is not None:pref[s.KEY]=token
     return plistlib.dumps(pref),self.current
   native=Native();process=types.SimpleNamespace(poll=lambda:None);host=h.Host(h0,native,out,process,process,time.monotonic()+60)
   def request(stage,mode):
    path=folder/(stage+'.request');nonce=str(uuid.uuid4());path.write_bytes(s.canonical(dict(name=stage,nonce=nonce,time=str(time.time()),mode=mode)));return nonce
   nonce=request('initial-off','desk');host.capture('initial-off',host.inspect('initial-off'));self.assertEqual((folder/'initial-off.ack').read_text(),nonce)
   native.current=base['pair-off']['snapshot'];request('pair-off','disabled');original=host.put
   def change(n,b):
    original(n,b);native.current=base['pair-on']['snapshot']
   host.put=change
   with self.assertRaisesRegex(ValueError,'state/request changed before ACK'):host.capture('pair-off',host.inspect('pair-off'))
   self.assertFalse((folder/'pair-off.ack').exists())
if __name__=='__main__':unittest.main()
