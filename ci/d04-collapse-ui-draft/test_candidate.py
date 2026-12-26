"""Exact source reconstruction and synthetic state/ACK protocol only."""
import sys,tempfile,unittest,time,types,uuid
from pathlib import Path
import prepare as p,state as s,host as h
REPO=Path(sys.argv.pop(1)).resolve()
def states():
 groups=[dict(id=s.GROUPS[s.A][0],name=s.GROUPS[s.A][1],words=[])]
 batch=str(uuid.uuid4());book=s.expected(s.A);files={s.A+'.txt':s.ORIGINALS[s.A]}
 return {n:s.snapshot(s.canonical(dict(volumes=[book] if n=='a-selected' else [],removed=[] if n=='a-selected' else [dict(book=book,position=0,batch=batch)],groups=groups,automatic=True)),files) for n in s.STAGES}
class T(unittest.TestCase):
 def test_actual_exact_latest36(self):
  rows,m=p.render(REPO)
  self.assertEqual(len(rows),132);self.assertEqual(len(m['latest36']),36);self.assertEqual(m['latest36MapSHA256'],p.MAP)
  self.assertEqual(m['diagnosticDelta'],{p.STORE:p.STORE_POST,p.TEST:p.TEST_SHA});self.assertEqual(m['originalFixtureDigests'],[s.A]);self.assertEqual(p.sha(rows[p.LIBRARY]),p.LIBRARY_POST)
  test=rows[p.TEST].decode();store=rows[p.STORE].decode()
  self.assertEqual(s.sha(s.ORIGINALS[s.A]),s.A)
  self.assertIn('index.volumes = [item]',store);self.assertIn('try Data(contentsOf: path) == bytes',store)
  self.assertIn('try archiveA()',test);self.assertNotIn('try purge',test);self.assertNotIn('Orbit2',test)
  self.assertIn('try verifyUpper(selected: 0)',test);self.assertIn('levels.waitForNonExistence',test)
  for n in s.STAGES:self.assertEqual(test.count('try checkpoint("'+n+'")'),1)
  self.assertLess(test.index('try archiveA()'),test.index('try checkpoint("a-archived")'))
 def test_preserved_original_and_exact_archived_position(self):
  self.assertEqual(s.validate_prefix(states())['checkpoints'],4)
  for stage in s.STAGES:
   for wrong in ({},{s.A+'.txt':s.blob(b'X'+s.ORIGINALS[s.A][1:])}):
    r=states();r[stage]['files']=wrong
    with self.assertRaises(ValueError):s.validate_prefix(r)
  for key,val in [('position',1),('batch',str(uuid.uuid4()))]:
   r=states();c=s.obj(s.unblob(r['ground-retained']['catalog'],2<<20));c['removed'][0][key]=val;r['ground-retained']['catalog']=s.blob(s.canonical(c))
   with self.assertRaises(ValueError):s.validate_prefix(r)
 def test_actual_local_ack_and_independent_replay(self):
  with tempfile.TemporaryDirectory() as d:
   top=Path(d).resolve();out=top/'out';out.mkdir(mode=0o700);runner=top/'runner';folder=runner/'Documents'/('d04-collapse-'+str(uuid.uuid4()));folder.mkdir(parents=True)
   prim=h.module(REPO,h.PRIMITIVES,h.PRIMITIVES_SHA);base=states()
   class Native:
    udid=str(uuid.uuid4()).upper();name='DuoD04Collapse-'+str(uuid.uuid4());since=time.time()-1;binaries={h.BUNDLE:'a'*64,h.RUNNER:'b'*64};plugin='c'*64
    current=base['a-selected'];fixture='FiveRacks-'+str(uuid.uuid4())
    def runner(self):return runner
    def snapshot(self):return dict(fixture=self.fixture,**self.current)
   native=Native();proc=types.SimpleNamespace(poll=lambda:None);host=h.Host(prim,native,out,proc,proc,time.monotonic()+60)
   for stage in s.STAGES:
    native.current=base[stage];nonce=str(uuid.uuid4());(folder/(stage+'.request')).write_bytes(s.canonical(dict(name=stage,nonce=nonce,time=str(time.time()))))
    host.capture(stage,host.inspect(stage));self.assertEqual((folder/(stage+'.ack')).read_text(),nonce)
   root=out/'d04-collapse-state';identity=s.obj((root/'session.json').read_bytes());self.assertEqual(h.replay(prim,out,identity)['checkpoints'],4)
   v=s.obj((root/'ground-unfiltered.json').read_bytes());v['snapshot']['files']={};raw=s.canonical(v);(root/'ground-unfiltered.json').write_bytes(raw)
   a=s.obj((root/'ground-unfiltered.ack.json').read_bytes());a['stateSHA256']=s.sha(raw);(root/'ground-unfiltered.ack.json').write_bytes(s.canonical(a))
   with self.assertRaisesRegex(ValueError,'retained A original inventory'):h.replay(prim,out,identity)
if __name__=='__main__':unittest.main()
