"""Source staging and synthetic receipt negatives only; no Apple Swift or age."""
import os,sys,tempfile,unittest,zipfile
from unittest.mock import patch
from pathlib import Path
import invoke as i,receipt as q
REPO=Path(sys.argv.pop(1)).resolve();COMMIT=i.git(REPO,'rev-parse','HEAD').decode().strip();RUN='123'
def cmd(label,s=b'',rc=0,e=b''):
 return dict(label=label,returnCode=rc,stdout=i.stream(s),stderr=i.stream(e))
def complete():
 sources=i.provenance();hashes={v:chr(97+k)*64 for k,v in enumerate(i.VARIANTS)}
 rows=[]
 for k,n in enumerate(i.PHASES):
  row=dict(phase=n,start=2*k,end=2*k+1,status='ok',commands=[])
  if n=='toolchain':
   row['commands']=[cmd('xcode',(i.XCODE+'\n').encode()),cmd('sdk-path',(i.DEVELOPER+'/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk\n').encode()),cmd('sdk-version',b'27.3\n'),cmd('swift-version',b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n')]
  if n=='source':row['commands']=[cmd('prepare',i.canon(sources)+b'\n')]
  if n.startswith('compile-'):
   row['commands']=[cmd('compile'),cmd('arch',b'arm64\n')];row['binarySHA256']=hashes[n.removeprefix('compile-')]
  if n.startswith('run-'):
   v=n.removeprefix('run-');row['commands']=[cmd('execute',(i.MARKERS[v]+'\n').encode())];row['binarySHA256']=hashes[v]
  rows.append(row)
 result=dict(scope=i.SCOPE,source=sources,binarySHA256=hashes,markers=i.MARKERS,legacyCounterexample=True,f02VerifiedSnapshot=True,f03AdmittedCap=True,actualAppleSwift=True)
 return dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='complete',phaseLedger=rows,result=result)
class Tests(unittest.TestCase):
 def test_exact_source_and_compile_inputs(self):
  with tempfile.TemporaryDirectory() as t:
   dest=Path(t).resolve()/'source';self.assertEqual(i.source(REPO,dest),i.provenance())
   for v in i.VARIANTS:
    folder=dest/v;i.prepared(folder,v);args=i.compiler_args(folder,Path(t)/'test','/sdk',v)
    self.assertEqual([Path(a).name for a in args if a.endswith('.swift')],['CollectionPassages.swift','PassageIndex.swift','SyntheticImportedBook.swift','AdmittedHitCapCheck.swift' if v=='f03' else 'F02SnapshotSwapCheck.swift'])
    self.assertEqual(args.count('-lsqlite3'),1);self.assertEqual('F02_SNAPSHOT_MAIN' in args,v!='f03')
    self.assertNotIn('Benchmark.swift',' '.join(args));self.assertNotIn('simctl',' '.join(args))
   with self.assertRaises(ValueError):i.source(REPO,dest)
   (dest/'f03'/'PassageIndex.swift').write_text('corrupt')
   with self.assertRaises(ValueError):i.prepared(dest/'f03','f03')
 def test_complete_and_negative_receipts(self):
  self.assertTrue(q.parse(i.canon(complete()),RUN,COMMIT,REPO,'complete')['complete'])
  for what in ('marker','extra-marker','binary','same-binary','phase','exit','source','clock','private-tail','toolchain','arch','status','result'):
   r=complete()
   if what=='marker':r['phaseLedger'][3]['commands'][0]=cmd('execute',(i.MARKERS['f02']+'\n').encode())
   if what=='extra-marker':r['phaseLedger'][7]['commands'][0]=cmd('execute',(i.MARKERS['f03']+'\n'+i.MARKERS['f03']+'\n').encode())
   if what=='binary':r['phaseLedger'][5]['binarySHA256']='d'*64
   if what=='same-binary':
    r['phaseLedger'][4]['binarySHA256']=r['phaseLedger'][5]['binarySHA256']='a'*64;r['result']['binarySHA256']['f02']='a'*64
   if what=='phase':r['phaseLedger'].pop(5)
   if what=='exit':r['phaseLedger'][6]['commands'][0]=cmd('compile',rc=1)
   if what=='source':r['phaseLedger'][1]['commands'][0]=cmd('prepare',b'{}\n')
   if what=='clock':r['phaseLedger'][-1]['end']=1501
   if what=='private-tail':r['phaseLedger'][2]['commands'][0]['stderr']['tailSHA256']='0'*64
   if what=='toolchain':r['phaseLedger'][0]['commands'][0]=cmd('xcode',b'Xcode 27.2\n')
   if what=='arch':r['phaseLedger'][4]['commands'][1]=cmd('arch',b'x86_64\n')
   if what=='status':r['status']='blocked'
   if what=='result':r['result']['legacyCounterexample']=False
   with self.subTest(what=what),self.assertRaises(ValueError):q.parse(i.canon(r),RUN,COMMIT,REPO,'complete')
 def test_blocked_failure_only(self):
  r=complete();r.pop('result');r['status']='blocked';r['blocker']='ValueError';r['phaseLedger']=r['phaseLedger'][:5]
  last=r['phaseLedger'][-1];last.pop('binarySHA256');last.update(status='error',error=dict(type='ValueError',detail='synthetic failure'),commands=[cmd('compile',rc=1,e=b'x'*20000)])
  x=q.parse(i.canon(r),RUN,COMMIT,REPO,'blocked');self.assertFalse(x['complete']);self.assertEqual(x['lastPhase'],'compile-f02')
  r['phaseLedger'][-1]['commands'].append(cmd('arch',b'arm64\n'))
  with self.assertRaises(ValueError):q.parse(i.canon(r),RUN,COMMIT,REPO,'blocked')
  fallback=dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='blocked',phaseLedger=[],blocker='UnexpectedInvocationExit')
  self.assertFalse(q.parse(i.canon(fallback),RUN,COMMIT,REPO,'blocked')['complete'])
  fallback['blocker']='invented'
  with self.assertRaises(ValueError):q.parse(i.canon(fallback),RUN,COMMIT,REPO,'blocked')
 def test_sender_rejects_nonapple_without_any_commands(self):
  with tempfile.TemporaryDirectory() as t:
   scratch=Path(t).resolve();out=scratch/'report.json';cwd=Path.cwd()
   try:
    os.chdir(REPO)
    with patch.dict(os.environ,{'GITHUB_RUN_ID':RUN,'GITHUB_SHA':COMMIT}),patch.object(i.platform,'system',return_value='Linux'):
     self.assertEqual(i.run(REPO,scratch,out,RUN,COMMIT),1)
   finally:os.chdir(cwd)
   raw=out.read_bytes();r=i.json.loads(raw)
   self.assertEqual(r['phaseLedger'][0]['commands'],[])
   self.assertEqual(q.parse(raw,RUN,COMMIT,REPO,'blocked')['lastPhase'],'toolchain')
 def test_zip_shape_no_actual_age(self):
  m=q.receiver(REPO);payload=m.AGE_HEADER+b'synthetic-only'
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'one.zip'
   with zipfile.ZipFile(p,'w') as z:z.writestr('diagnostics.age',payload)
   with tempfile.TemporaryFile() as f:m.zip_cipher(p,i.sha(p.read_bytes()),i.sha(payload),f)
   with tempfile.TemporaryFile() as f,self.assertRaises(ValueError):m.zip_cipher(p,'0'*64,i.sha(payload),f)
   with zipfile.ZipFile(p,'a') as z:z.writestr('extra',b'forbidden')
   with tempfile.TemporaryFile() as f,self.assertRaises(ValueError):m.zip_cipher(p,i.sha(p.read_bytes()),i.sha(payload),f)
if __name__=='__main__':unittest.main()
