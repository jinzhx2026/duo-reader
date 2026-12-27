"""Offline exact source and disposable filesystem fixture tests; no native evidence."""
import copy,json,os,plistlib,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import fixture as f
import prepare as p
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def model(self):return {k:{s:f.expected(k,s) for s in f.PHASES} for k in f.KINDS}
 def test_exact_source(self):
  ref=p.git(REPO,'rev-parse','HEAD').decode().strip();rows,m=p.render(REPO,ref)
  self.assertEqual(len(m),37);self.assertEqual(m[p.PATH],p.POST);self.assertEqual(m[p.TEST],p.TEST_SHA)
  self.assertEqual(p.mapsha({n:h for n,h in m.items() if n!=p.TEST}),p.MAP)
  source=rows[p.PATH].decode();self.assertIn('return URL.applicationSupportDirectory.appendingPathComponent("Collection", isDirectory: true)',source)
  purge=source.split('    func purge(_ book: OwnedVolume) -> Bool {',1)[1].split('    func receive(',1)[0]
  order=[purge.index(x) for x in ('let prior = index.bin','guard change({ $0.removed = prior.filter','guard Self.unlinkPurgeLeaf(url(book))','if change({ $0.removed = prior })','_ = Self.unlinkPurgeLeaf(book.jacketURL)','UserDefaults.standard.removeObject','return true')]
  self.assertEqual(order,sorted(order));self.assertIn('try JSONEncoder().encode(next).write(to: manifest, options: .atomic)',source)
  self.assertIn('if store.purge(book) { forget(book) }',rows['DuoReader/PersonalShelf.swift'].decode())
  self.assertIn('app.launchArguments = []',rows[p.TEST].decode())
 def test_raw_replay_and_negative(self):
  baseline=self.model();self.assertEqual(f.verify_sequence(baseline)['nativeLifecycle'],'requires-independent-proof')
  for kind,phase,key,value in [('success','stopped','manifest',baseline['success']['launched']['manifest']),('rollback','relaunched','sentinel-A',b'x'),('success','relaunched','original-B',b'x'),('rollback','action','cache-A',b'x'),('success','stopped','prefs',baseline['success']['launched']['prefs']),('rollback','action','prefs',baseline['success']['action']['prefs'])]:
   rows=copy.deepcopy(baseline);rows[kind][phase][key]=value
   with self.subTest(kind=kind,phase=phase,key=key),self.assertRaises((ValueError,KeyError)):f.verify_sequence(rows)
  rows=copy.deepcopy(baseline);d=f.parse(rows['success']['action']['manifest']);d['automatic']=1;rows['success']['action']['manifest']=f.canonical(d)
  with self.assertRaises(ValueError):f.verify_sequence(rows)
  rows=copy.deepcopy(baseline);rows['success']['relaunched']['manifest']=json.dumps(f.parse(rows['success']['relaunched']['manifest']),ensure_ascii=False,indent=2).encode()
  with self.assertRaises(ValueError):f.verify_sequence(rows)
 def test_exclusive_seed_capture_and_disjoint_cases(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();containers={k:root/k for k in f.KINDS}
   for k,c in containers.items():
    c.mkdir(mode=0o700);self.assertEqual(f.seed_owned_path(c,k),f.expected(k,'launched'));self.assertEqual(f.capture(c,k,'launched'),f.expected(k,'launched'))
    with self.assertRaises(ValueError):f.seed_owned_path(c,k)
   # Model the expected durable state only in exclusively-owned synthetic scratch.
   c=containers['success'];a=c.joinpath(*f.ROOT,f.A+'.txt');a.unlink();c.joinpath(*f.CACHE,f.cache_name(f.A)).unlink()
   c.joinpath(*f.ROOT,'index.json').write_bytes(f.canonical(f.manifest(False)));c.joinpath(*f.PREFS).write_bytes(f.prefs_bytes(False))
   self.assertEqual(f.capture(c,'success','stopped'),f.expected('success','stopped'))
   self.assertEqual(f.capture(containers['rollback'],'rollback','relaunched'),f.expected('rollback','relaunched'))
   sentinel=containers['rollback'].joinpath(*f.ROOT,f.A+'.txt','sentinel');self.assertEqual(sentinel.read_bytes(),f.SENTINEL)
   extra=sentinel.with_name('extra');extra.write_bytes(b'x')
   with self.assertRaises(ValueError):f.capture(containers['rollback'],'rollback','relaunched')
 def test_link_and_existing_refusal(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();container=root/'c';outside=root/'outside';container.mkdir();outside.mkdir()
   sentinel=outside/'keep';sentinel.write_bytes(b'untouched');(container/'Library').symlink_to(outside,target_is_directory=True)
   with self.assertRaises(OSError):f.seed_owned_path(container,'success')
   self.assertEqual(sentinel.read_bytes(),b'untouched');self.assertEqual(list(outside.iterdir()),[sentinel])
   (container/'Library').unlink();f.seed_owned_path(container,'rollback')
   path=container.joinpath(*f.ROOT,f.B+'.txt');path.unlink();path.symlink_to(sentinel)
   with self.assertRaises(OSError):f.capture(container,'rollback','launched')
   self.assertEqual(sentinel.read_bytes(),b'untouched')
   path.unlink();os.link(sentinel,path)
   with self.assertRaises(ValueError):f.capture(container,'rollback','launched')
if __name__=='__main__':unittest.main()
