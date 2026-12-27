"""Pure selected assembly + optional full disposable source and receipt fixture."""
import copy,os,sys,tempfile,types,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scope as s,invoke as i,receipt as q
REPO=Path(sys.argv.pop(1)).resolve();PURE='--pure' in sys.argv
if PURE:sys.argv.remove('--pure')
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  s.verify_freezes(REPO);cls.p,c,d,co=s.source_inputs(REPO);cls.inputs=(cls.p,c,d,co)
  rows={n:s.git(REPO,'show',s.BASE+':'+n) for n in (s.WORKER,s.INDEX)}
  for patch in cls.p[:2]:rows=s.pair(rows,patch)
  rows[s.CHAPTER]=s.exact(REPO,'ci/chapter-suggestions-draft/ChapterSuggestions.swift',s.PRE[s.CHAPTER])
  path='ci/d06-current-authorization-draft/test_source.py'
  d06=s.module(s.exact(REPO,path,'0d8aea43a67222246cf211b89f4cfe08090155a7727590461bce857fa33cd1fa'),REPO/path,'selected_d06_source')
  rows[s.POLICY]=d06.reconstruct(REPO,s.git(REPO,'rev-parse','HEAD').decode().strip())
  cls.old=rows
  formal=s.hashes(s.previous(REPO).source_rows(REPO));manifest=__import__('json').loads(s.exact(REPO,s.MANIFEST,s.MANIFEST_SHA));prior=manifest['oldMap']
  cls.prior=prior;cls.m={**formal,**prior,**s.POST}
  assert s.sha(s.canon(prior))==s.OLD_MAP and s.sha(s.canon({**formal,**prior}))==s.OLD_FULL
  cls.tools=s.inputs(REPO)
 def test_exact_selected_four_and_map(self):
  self.assertEqual(s.hashes(self.old),s.PRE);self.assertEqual(s.hashes(s.compose(self.old,*self.inputs)),s.POST)
  self.assertEqual(s.sha(s.canon({**self.prior,**s.POST})),s.NEW_MAP)
  self.assertEqual(s.summary(self.m)['sourceMapSHA256'],s.NEW_FULL)
  self.assertEqual({n:len(x) for n,x in s.targets(self.m).items()},s.COUNTS)
  for n in s.PRE:
   changed=dict(self.old);changed[n]+=b'\n'
   with self.assertRaises(ValueError):s.compose(changed,*self.inputs)
  p,c,d,co=self.inputs
  for changed in ((p,c+b'\n',d,co),(p,c,d+b'\n',co),(p,c,d,co+b'\n')):
   with self.assertRaises(ValueError):s.compose(self.old,*changed)
 def test_compile_and_receiver_synthetic(self):
  args=i.build_args(Path('/private/synthetic/derived'));self.assertEqual(args[1],'build-for-testing');self.assertNotIn('simctl',' '.join(args));self.assertNotIn('test-without-building',' '.join(args))
  path='ci/f02-f03-minimal-app-compile-v2-draft/test_execution.py';raw=s.exact(REPO,path,'b5801927063909bce168be51ba29a8dc7e31939af3bc241678f4161f509d2daa')
  argv=list(sys.argv)
  try:
   sys.argv=['test_execution.py',str(REPO)];m=s.module(raw,REPO/path,'selected_prior_synthetic_fixture')
  finally:sys.argv[:]=argv
  oldmap=s.expected_map;s.expected_map=lambda repo:self.m
  try:
   for missing in (False,True):
    result=m.complete(self.m,self.tools,missing)
    if missing:result['phaseLedger'][2]['commands'][0]=m.cmd('metal-probe',rc=1,err=('error: error: '+self.tools[1].MISSING+'\n').encode())
    parsed=q.parse(s.canon(result),m.RUN,m.COMMIT,REPO,'complete')
    self.assertEqual(parsed['classification'],'complete-selected36-app-share-xct-compile-only');self.assertFalse(parsed['actualNativeTest']);self.assertEqual(parsed['sourceMapSHA256'],s.NEW_FULL)
   for kind in ('wrong-source','missing-path','wrong-app-count','wrong-plist','native','wrong-metal','wrong-schema'):
    r=m.complete(self.m,self.tools)
    if kind=='wrong-source':r['result']['source']['selected36Map']='a'*64;m.resign_audit(r)
    elif kind=='missing-path':
     row=r['result']['filelists']['DuoReader'];raw=s.unpayload(row['raw']).replace(b'ChapterSuggestions.swift',b'ChapterSuggestions.swift.disabled');row['raw']=s.payload(raw);row['matchingSHA256']=[s.sha(raw)];m.resign_audit(r)
    elif kind=='wrong-app-count':r['result']['filelists']['DuoReader']['required']=73;m.resign_audit(r)
    elif kind=='wrong-plist':
     row=r['result']['generated']['plists']['Config/Reader.plist'];raw=s.unpayload(row)+b'\n';r['result']['generated']['plists']['Config/Reader.plist']=s.payload(raw);r['phaseLedger'][3]['generatedSHA256']=s.sha(s.canon(r['result']['generated']));m.resign_audit(r)
    elif kind=='native':r['result']['actualNativeTest']=True
    elif kind=='wrong-metal':r['phaseLedger'][2]['commands'][0]=m.cmd('metal-probe',rc=1,err=b'unknown')
    elif kind=='wrong-schema':r['schema']='F02-F03-MINIMAL-APP-COMPILE-2'
    with self.subTest(kind=kind),self.assertRaises(ValueError):q.parse(s.canon(r),m.RUN,m.COMMIT,REPO,'complete')
  finally:s.expected_map=oldmap
 @unittest.skipIf(PURE,'pure mode excludes temporary source preparation')
 def test_full_actual36_reconstruction_and_disjoint_prepare(self):
  self.assertEqual(s.expected_map(REPO),self.m)
  with tempfile.TemporaryDirectory() as t:
   out=Path(t).resolve()/'build-source';self.assertEqual(s.prepare(REPO,out),s.summary(self.m));s.source_guard(out,self.m)
   self.assertEqual({n:s.sha((out/n).read_bytes()) for n in s.POST},s.POST)
   self.assertEqual({n:s.sha((out/n).read_bytes()) for n in s.SUPPORT},s.SUPPORT)
   (out/s.CHAPTER).write_bytes(b'bad')
   with self.assertRaises(ValueError):s.source_guard(out,self.m)
if __name__=='__main__':unittest.main()
