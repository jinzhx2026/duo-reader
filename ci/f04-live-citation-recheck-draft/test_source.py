"""Exact source/inverse and independent deterministic same-length stale-source projection."""
import hashlib,importlib.util,json,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
ACT='78e94919ff2500b96f36e271248faf99b0763621';TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
PATH='DuoReader/CitationReview.swift';PRE='11c9cfb6dff53c16a62981b03a648d1997d56fea3b4ffb11705efc0a861b918c';POST='b8f2d7dcd59d0d16139b9413a0bbb72f81f752cbc4de4e4795885ccfbbd742d5'
PATCH='951da7b61da7ff24413fd0b06aadac801bed2f81b37e83aab69e64cd4bc18b79'
RUN='ci/combined36-purge-filelist-draft/run.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
class Tests(unittest.TestCase):
 def test_exact_source_reversal_and_actual36(self):
  ref=git(REPO,'rev-parse','HEAD').decode().strip()
  self.assertEqual(git(REPO,'rev-parse',ACT+'^{tree}').decode().strip(),TREE);git(REPO,'merge-base','--is-ancestor',ACT,ref)
  original=git(REPO,'show',ACT+':'+PATH)
  self.assertEqual(sha(original),PRE);self.assertEqual(git(REPO,'show',ref+':'+PATH),original)
  self.assertEqual(sha((HERE/'live-citation-recheck.patch').read_bytes()),PATCH)
  spec=importlib.util.spec_from_file_location('actual36',REPO/RUN);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  cwd=Path.cwd();os.chdir(REPO)
  try:
   _,_,_,_,_,overlay,_,finalmap,_,_,_=m.load(REPO,ref);_,final=overlay.reconstruct(REPO,ref)
  finally:os.chdir(cwd)
  self.assertEqual(len(final),36);self.assertNotIn(PATH,final)
  self.assertEqual(m.mapsha(finalmap),'29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f')
  with tempfile.TemporaryDirectory() as t:
   work=Path(t);p=work/PATH;p.parent.mkdir();p.write_bytes(original);p.chmod(0o644)
   patch=HERE/'live-citation-recheck.patch'
   self.assertEqual(git(work,'apply','--numstat','-z',str(patch)).split(b'\t')[-1],PATH.encode()+b'\0')
   git(work,'apply','--check','--whitespace=error',str(patch));git(work,'apply','--whitespace=error',str(patch))
   new=p.read_bytes();self.assertEqual(sha(new),POST)
   git(work,'apply','-R','--check',str(patch));git(work,'apply','-R',str(patch));self.assertEqual(p.read_bytes(),original)
  # Exact worker-only insertion; old main actor gate and quote/permissions/
  # decision mutation sections byte-identical.
  old=original.decode();s=new.decode()
  boundary='        let result = await withTaskCancellationHandler'
  self.assertEqual(old.split(boundary)[1],s.split(boundary)[1])
  self.assertEqual(old.split('        let work = Task.detached')[0],s.split('        let work = Task.detached')[0])
  worker=s.split('        let work = Task.detached')[1].split(boundary)[0]
  self.assertEqual(worker.count('snapshot.matchesFile(source.file)'),1)
  self.assertIn('Set(proposedPairs.flatMap { [$0.left.key, $0.right.key] })',worker)
  self.assertIn('currentKeys.contains($0.left.key) && currentKeys.contains($0.right.key)',worker)
  self.assertIn('if Task.isCancelled { return [] }',worker)
  self.assertIn('guard !Task.isCancelled else { return [] }',worker)
  self.assertNotIn('UserDefaults',worker)
  self.assertEqual(len({**finalmap,PATH:POST}),37)
  print('F04 live citation candidate map',m.mapsha({**finalmap,PATH:POST}))
 def test_deterministic_same_length_late_replacement_projection(self):
  # Independent Python proof of the source race boundary, not Swift/UI.
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);a=root/'a';b=root/'b';c=root/'c'
   for p,data in ((a,b'AAA'),(b,b'BBB'),(c,b'CCC')):p.write_bytes(data)
   expected={p:sha(p.read_bytes()) for p in (a,b,c)}
   proposals={(a,b),(b,c)}
   # A valid original A snapshot has already opened before B completes.
   # Same-length source swap while collection/defaults remain unchanged.
   a.write_bytes(b'XXX');self.assertEqual(a.stat().st_size,3)
   volume_and_record_gate=True
   old=proposals if volume_and_record_gate else set()
   self.assertIn((a,b),old)
   current={p for pair in proposals for p in pair if sha(p.read_bytes())==expected[p]}
   new={pair for pair in proposals if set(pair)<=current}
   self.assertEqual(new,{(b,c)});self.assertEqual({pair for pair in {(a,b)} if set(pair)<=current},set())
   a.write_bytes(b'AAA');self.assertEqual(sha(a.read_bytes()),expected[a])
   current={p for p in expected if sha(p.read_bytes())==expected[p]}
   self.assertEqual({pair for pair in proposals if set(pair)<=current},proposals)
if __name__=='__main__':unittest.main()
