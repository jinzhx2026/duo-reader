"""Actual exact source/old fixture blocker, synthetic local host state/ACK tests."""
import json,sys,tempfile,unittest,uuid,time,types
from pathlib import Path
import prepare as p,state as s,host as h
REPO=Path(sys.argv.pop(1)).resolve()
class T(unittest.TestCase):
 def states(self):
  def book(i):return s.expected(i)
  groups=[dict(id=s.GROUPS[x][0],name=s.GROUPS[x][1],words=[]) for x in (s.A,s.B)]
  result={}
  for stage in s.STAGES:
   live=[book(s.A),book(s.B)] if stage=='b-selected' else [book(s.A)]
   bin=[dict(book=book(s.B),position=1,batch=str(uuid.uuid4()))] if stage=='b-archived' else []
   files={i+'.txt':s.ORIGINALS[i] for i in ((s.A,s.B) if stage in ('b-selected','b-archived') else (s.A,))}
   result[stage]=s.snapshot(s.canonical(dict(volumes=live,removed=bin,groups=groups,automatic=True)),files)
  return result
 def test_latest_36_actual_old_fixture_blocker_and_new_diagnostic_only(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d).resolve()/'prepared';m=p.prepare(REPO,out);self.assertEqual(len(m['latest36']),36);self.assertEqual(m['latest36MapSHA256'],p.MAP);self.assertEqual(m['latest36'][p.LIBRARY],p.LIBRARY_POST)
   self.assertEqual(set(m['diagnosticDelta']),{p.STORE,p.TEST})
   for n,w in m['latest36'].items():
    if n!=p.STORE:self.assertEqual(p.sha((out/n).read_bytes()),w)
   source=(out/p.STORE).read_text();test=(out/p.TEST).read_text()
   self.assertIn('file: "sample\\(n).txt"',source);self.assertIn('String(format: "%064x", n)',source)
   purge=source.split('func purge(_ book: OwnedVolume) -> Bool {',1)[1].split('func receive(',1)[0]
   self.assertIn('book.file == book.id + $0',purge)
   # Exact old twinProof source generates fake numeric id and sample2.txt;
   # actual product purge requires own digest filename; no weakening.
   self.assertFalse('sample2.txt' in ['0'*63+'2'+ext for ext in ('.txt','.epub','.pdf','.docx')])
   self.assertIn('SHA256.hash(data: bytes)',source);self.assertIn('file: digest + ".txt"',source);self.assertIn('try Data(contentsOf: path) == bytes',source)
   self.assertEqual(m['originalFixtureDigests'],[s.A,s.B]);self.assertTrue(all(s.sha(v)==k for k,v in s.ORIGINALS.items()))
   self.assertIn('try archiveB()',test);self.assertIn('try purgeBFromNestedRecycle()',test);self.assertLess(test.index('try purgeBFromNestedRecycle()'),test.index('try closeInventory()',test.index('try purgeBFromNestedRecycle()')))
   self.assertIn('try verifyUpper(selected: nil)',test);self.assertIn('try verifyUpper(selected: 0)',test);self.assertNotIn('-twinProof',test);self.assertNotIn('store.purge(',test)
 def test_actual_digest_state_and_preserved_A(self):
  self.assertEqual(s.validate_prefix(self.states())['checkpoints'],5)
 def test_missing_digest_corruption_or_wrong_bin_reject(self):
  for stage in ('b-selected','b-archived','b-purged','a-retained'):
   rows=self.states();rows[stage]['files'][s.A+'.txt']=s.blob(b'X'+s.ORIGINALS[s.A][1:])
   with self.assertRaises(ValueError):s.validate_prefix(rows)
  rows=self.states();rows['b-purged']['files'][s.B+'.txt']=s.blob(s.ORIGINALS[s.B])
  with self.assertRaises(ValueError):s.validate_prefix(rows)
  rows=self.states();cat=s.obj(s.unblob(rows['b-archived']['catalog'],2<<20));cat['removed']=[];rows['b-archived']['catalog']=s.blob(s.canonical(cat))
  with self.assertRaises(ValueError):s.validate_prefix(rows)
 def test_actual_local_ACK_guard_synthetic_state_only(self):
  with tempfile.TemporaryDirectory() as d:
   top=Path(d).resolve();out=top/'out';out.mkdir(mode=0o700);runner=top/'runner';folder=runner/'Documents'/('d04-consumer-'+str(uuid.uuid4()));folder.mkdir(parents=True)
   h0=h.module(REPO,h.PRIMITIVES,h.PRIMITIVES_SHA);base=self.states()
   class Native:
    udid=str(uuid.uuid4()).upper();name='DuoD04Consumer-'+str(uuid.uuid4());since=time.time()-1;binaries={h.BUNDLE:'a'*64,h.RUNNER:'b'*64};plugin='c'*64
    current=base['b-selected'];fixture='FiveRacks-'+str(uuid.uuid4())
    def runner(self):return runner
    def snapshot(self):return dict(fixture=self.fixture,**self.current)
   native=Native();proc=types.SimpleNamespace(poll=lambda:None);host=h.Host(h0,native,out,proc,proc,time.monotonic()+60)
   def request(stage):
    path=folder/(stage+'.request');nonce=str(uuid.uuid4());path.write_bytes(s.canonical(dict(name=stage,nonce=nonce,time=str(time.time()))));return nonce
   for stage in s.STAGES:
    native.current=base[stage];nonce=request(stage);host.capture(stage,host.inspect(stage));self.assertEqual((folder/(stage+'.ack')).read_text(),nonce)
   identity=s.obj((out/'d04-consumer-state/session.json').read_bytes());self.assertEqual(h.replay(h0,out,identity)['checkpoints'],5)
   root=out/'d04-consumer-state';v=s.obj((root/'b-purged.json').read_bytes());v['snapshot']['files'][s.B+'.txt']=s.blob(s.ORIGINALS[s.B]);raw=s.canonical(v);(root/'b-purged.json').write_bytes(raw)
   a=s.obj((root/'b-purged.ack.json').read_bytes());a['stateSHA256']=s.sha(raw);(root/'b-purged.ack.json').write_bytes(s.canonical(a))
   with self.assertRaisesRegex(ValueError,'original file inventory'):h.replay(h0,out,identity)
if __name__=='__main__':unittest.main()
