"""Source reconstruction and synthetic metadata only (no Apple Swift measurements)."""
import copy,sys,tempfile,unittest
from pathlib import Path
import driver as d
REPO=Path(sys.argv.pop(1)).resolve()
def report(variant,phase,pid):
 candidate=variant=='candidate';damaged=phase=='damage' or (phase=='damaged' and not candidate)
 n=d.BOOKS if phase=='seed' or (phase=='legacy' and candidate) else (1 if phase=='damaged' and candidate else 0)
 metrics={'reconcile':111,'hotReconcile':123,'hotHit':105,'hotLongMiss':107} if phase=='healthy' else ({'reconcile':111} if phase in ('legacy','damaged') else {})
 return dict(version='F03-HOST-COLD-COUNT-BENCH-1',pid=pid,variant=variant,phase=phase,books=d.BOOKS,originalRows=d.TOTAL,bytes=d.BYTES,parses=n,targetParses=int(n>0),otherParses=n-int(n>0),facts=dict(rows=d.TOTAL-int(damaged),books=d.BOOKS,targetRows=d.ROWS-int(damaged),countTable=candidate,witnesses=d.BOOKS if candidate else 0,witnessRows=d.TOTAL if candidate else 0),repaired=not damaged,tailHits=-1 if phase=='damage' else int(not damaged),unavailable=-1 if phase=='damage' else 0,nanos=metrics)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.out=Path(cls.tmp.name)/'source';cls.source=d.source(REPO,cls.out)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def test_exact_source_and_identical_parser(self):
  self.assertEqual(self.source['baseline'],d.PRE);self.assertEqual(self.source['candidate'],d.POST)
  for kind in d.VARIANTS:
   folder=self.out/kind;self.assertEqual({p.name for p in folder.iterdir()},{'CollectionPassages.swift','PassageIndex.swift','Benchmark.swift','SyntheticImportedBook.swift'})
   self.assertEqual(d.sha((folder/'SyntheticImportedBook.swift').read_bytes()),d.PARSER_SHA);self.assertEqual(d.sha((folder/'Benchmark.swift').read_bytes()),d.BENCH_SHA)
   args=d.compile_args(folder,Path('/private/bin'));self.assertEqual(args[:8],['xcrun','--sdk','macosx','swiftc','-swift-version','5','-O','-parse-as-library']);self.assertEqual(args[-3:],['-lsqlite3','-o','/private/bin'])
  text=(self.out/'baseline/Benchmark.swift').read_text();self.assertIn('bytes == 2757745',text);self.assertIn("rows<>128 OR rev<>('import-1:' || substr(book,7))",text);self.assertIn('verifySnapshots(root,c,damaged:damaged)',text);self.assertIn('tailHits = -1;unavailable = -1',text)
  seed=text.split('if phase=="seed" {',1)[1].split('} else if phase=="damage" {',1)[0];self.assertIn('worker.search(tail',seed);self.assertIn('worker.search(hit',seed);self.assertIn('seed queries do not reparse',seed)
 def test_closed_seed_fingerprint_and_sidecars(self):
  want=d.corpus();self.assertEqual(len(want),169);self.assertEqual(sum(map(len,want.values())),2757745)
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();a=root/'a';a.mkdir();cache=a/'PassageCache';cache.mkdir()
   for n,b in want.items():(a/n).write_bytes(b)
   (cache/'index.sqlite').write_bytes(b'synthetic fingerprint, not measured database')
   baseline=d.fingerprints(a,want);import shutil;z=root/'z';shutil.copytree(a,z);self.assertEqual(d.fingerprints(z,want),baseline)
   (z/'PassageCache/index.sqlite-wal').write_bytes(b'not closed')
   with self.assertRaises(ValueError):d.fingerprints(z,want)
 def test_report_and_paired_medians(self):
  pairs=[];pid=1
  for k in range(d.PAIRS):
   seed=report('baseline','seed',pid);pid+=1;reports={}
   for v in d.VARIANTS:
    reports[v]={}
    for phase in d.PHASES:reports[v][phase]=report(v,phase,pid);pid+=1
   pairs.append(dict(pair=k,order=list(d.paired_order(k)),closedCopiesIdentical=True,seedFingerprintSHA256='a'*64,copyFingerprintSHA256={v:'a'*64 for v in d.VARIANTS},executionOrder=[dict(phase=p,variants=list(d.paired_order(k))) for p in d.PHASES],seed=seed,reports=reports))
  med=d.medians(pairs);self.assertEqual(med['legacy']['reconcile']['pairedMedianRatio'],1)
  self.assertEqual(med['damaged']['reconcile']['comparison'],'baseline-wrong-result-not-performance-win');self.assertNotIn('pairedMedianRatio',med['damaged']['reconcile'])
  for c in ('missing-pair','repeat-pid','bad-order','bad-counter','bad-tail','bad-facts','bad-timing'):
   bad=copy.deepcopy(pairs)
   if c=='missing-pair':bad.pop()
   elif c=='repeat-pid':bad[1]['seed']['pid']=bad[0]['seed']['pid']
   elif c=='bad-order':bad[1]['order']=bad[0]['order']
   elif c=='bad-counter':bad[0]['reports']['candidate']['damaged']['parses']=0
   elif c=='bad-tail':bad[0]['reports']['baseline']['damage']['tailHits']=0
   elif c=='bad-facts':bad[0]['reports']['candidate']['healthy']['facts']['witnessRows']=1
   elif c=='bad-timing':bad[0]['reports']['candidate']['legacy']['nanos']['reconcile']=0
   with self.subTest(c=c),self.assertRaises(ValueError):d.medians(bad)
if __name__=='__main__':unittest.main()
