import sys,unittest,json
from pathlib import Path
REPO=Path(sys.argv[1]).resolve();sys.path.insert(0,str(REPO/'ci/archive-live-host-draft'))
import test_host
import state_pack as p
import receipt_contract as r
class State(test_host.Offline):
 def identity(self):return dict(udid=self.udid,name=self.name,binaries=self.binaries,plugin_sha=self.plugin)
 def test_lossless_empty_prefs(self):
  self.complete();raw=p.packed(REPO,self.out,**self.identity());d=json.loads(raw)
  e=d['entries']['01-imported/prefs.bin'];self.assertEqual((e['size'],e['base64']),(0,''))
  self.assertEqual(p.unpacked(REPO,raw,**self.identity()),self.replay())
 def test_bad_paths_and_bytes(self):
  self.complete();h=p.host(REPO);raw=p.packed(REPO,self.out,**self.identity());d=json.loads(raw)
  d['entries']['../escape']=d['entries'].pop('session.json')
  with self.assertRaises(ValueError):p.unpacked(REPO,h.canonical(d),**self.identity())
  d=json.loads(raw);d['entries']['01-imported/prefs.bin']['base64']='AAAA'
  with self.assertRaises(ValueError):p.unpacked(REPO,h.canonical(d),**self.identity())
 def test_pack_rejects_mutation_and_wrong_identity(self):
  self.complete();raw=p.packed(REPO,self.out,**self.identity())
  with self.assertRaises(ValueError):p.unpacked(REPO,raw,**{**self.identity(),'plugin_sha':'c'*64})
  (self.stage('restored')/'ack.json').unlink()
  with self.assertRaises(ValueError):p.packed(REPO,self.out,**self.identity())
 def test_noncanonical_duplicate(self):
  self.complete();raw=p.packed(REPO,self.out,**self.identity())
  with self.assertRaises(ValueError):p.unpacked(REPO,raw+b' ',**self.identity())
  with self.assertRaises(ValueError):p.unpacked(REPO,b'{"version":1,"version":2}',**self.identity())
class Receipt(unittest.TestCase):
 def test_fail_accurate_pass_disabled(self):
  files={'archive-state.json':{'bytes':2,'sha256':'a'*64}}
  m=r.manifest('123','b'*40,'fail',files,reason='visual-not-evaluated');self.assertEqual(m['version'],'D10-ARCHIVE-1');self.assertEqual(set(m['missing']),set(r.ALLOWED)-set(files))
  with self.assertRaises(ValueError):r.manifest('123','b'*40,'pass',files,reason='visual-not-evaluated')
  with self.assertRaises(ValueError):r.manifest('123','b'*40,'fail',{'01-export.mp4':files['archive-state.json']},reason='native-test-failed')
if __name__=='__main__':unittest.main()
