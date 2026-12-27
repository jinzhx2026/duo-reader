"""D06 exact source stage and synthetic receipt negatives; no Apple Swift or age."""
import os,subprocess as sp,sys,tempfile,unittest,zipfile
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
   row['commands']=[cmd('xcode',(i.XCODE+'\n').encode()),cmd('developer-realpath',(i.DEVELOPER_RC+'\n').encode()),cmd('sdk-path',(i.DEVELOPER_RC+i.SDK_SUFFIX+'\n').encode()),cmd('sdk-version',b'27.3\n'),cmd('swift-version',b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n')]
  if n=='source':row['commands']=[cmd('prepare',i.canon(sources)+b'\n')]
  if n.startswith('compile-'):
   row['commands']=[cmd('compile'),cmd('arch',b'arm64\n')];row['binarySHA256']=hashes[n.removeprefix('compile-')]
  if n.startswith('run-'):
   v=n.removeprefix('run-');row['commands']=[cmd('execute',(i.MARKERS[v]+'\n').encode())];row['binarySHA256']=hashes[v]
   if v=='candidate':row['commands'].append(cmd('injection',(i.MARKERS['injection']+'\n').encode()))
  rows.append(row)
 result=i.result_for(hashes)
 return dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='complete',phaseLedger=rows,result=result)
class Tests(unittest.TestCase):
 def test_exact_source_and_compile_inputs(self):
  with tempfile.TemporaryDirectory() as t:
   dest=Path(t).resolve()/'source';self.assertEqual(i.source(REPO,dest),i.provenance())
   for v in i.VARIANTS:
    folder=dest/v;i.prepared(folder,v);args=i.compiler_args(folder,Path(t)/'test','/sdk',v)
    self.assertEqual([Path(a).name for a in args if a.endswith('.swift')],['RegionHarness.swift','AuthorizationHostCheck.swift'])
    self.assertNotIn('-lsqlite3',args);self.assertEqual('D06_CANDIDATE' in args,v=='candidate');self.assertIn('-Onone',args)
    self.assertNotIn('Benchmark.swift',' '.join(args));self.assertNotIn('simctl',' '.join(args))
   with self.assertRaises(ValueError):i.source(REPO,dest)
   (dest/'candidate'/'RegionHarness.swift').write_text('corrupt')
   with self.assertRaises(ValueError):i.prepared(dest/'candidate','candidate')
 def test_complete_and_negative_receipts(self):
  self.assertTrue(q.parse(i.canon(complete()),RUN,COMMIT,REPO,'complete')['complete'])
  for what in ('marker','extra-marker','injection','missing-injection','binary','same-binary','phase','exit','source','clock','private-tail','toolchain','arch','status','result','actual-OS','actual-simulator','actual-app'):
   r=complete()
   if what=='marker':r['phaseLedger'][3]['commands'][0]=cmd('execute',(i.MARKERS['candidate']+'\n').encode())
   if what=='extra-marker':r['phaseLedger'][5]['commands'][0]=cmd('execute',(i.MARKERS['candidate']+'\n'+i.MARKERS['candidate']+'\n').encode())
   if what=='injection':r['phaseLedger'][5]['commands'][1]=cmd('injection',b'wrong\n')
   if what=='missing-injection':r['phaseLedger'][5]['commands'].pop()
   if what=='binary':r['phaseLedger'][5]['binarySHA256']='d'*64
   if what=='same-binary':
    r['phaseLedger'][4]['binarySHA256']=r['phaseLedger'][5]['binarySHA256']='a'*64;r['result']['binarySHA256']['candidate']='a'*64
   if what=='phase':r['phaseLedger'].pop(5)
   if what=='exit':r['phaseLedger'][4]['commands'][0]=cmd('compile',rc=1)
   if what=='source':r['phaseLedger'][1]['commands'][0]=cmd('prepare',b'{}\n')
   if what=='clock':r['phaseLedger'][-1]['end']=1201
   if what=='private-tail':r['phaseLedger'][2]['commands'][0]['stderr']['tailSHA256']='0'*64
   if what=='toolchain':r['phaseLedger'][0]['commands'][0]=cmd('xcode',b'Xcode 27.2\n')
   if what=='arch':r['phaseLedger'][4]['commands'][1]=cmd('arch',b'x86_64\n')
   if what=='status':r['status']='blocked'
   if what=='result':r['result']['legacyStaleAuthorizationCounterexample']=False
   if what=='actual-OS':r['result']['actualOSPermission']=True
   if what=='actual-simulator':r['result']['actualSimulator']=True
   if what=='actual-app':r['result']['actualApp']=True
   with self.subTest(what=what),self.assertRaises(ValueError):q.parse(i.canon(r),RUN,COMMIT,REPO,'complete')
 def test_exact_v2_toolchain_and_realpath_helper(self):
  raw=i.exact(REPO,i.V2,i.V2_INVOKE,i.V2_SHA);import types
  v=types.ModuleType('old_exact_toolchain');v.__file__=str(REPO/i.V2_INVOKE);exec(compile(raw,v.__file__,'exec'),v.__dict__)
  for name in ('XCODE','DEVELOPER','DEVELOPER_RC','SDK_SUFFIX','SDK_VERSION','RESOLVE_DEVELOPER'):self.assertEqual(getattr(v,name),getattr(i,name))
  for developer in (i.DEVELOPER,i.DEVELOPER_RC,'/invalid'):
   self.assertEqual(v.developer_valid(developer),i.developer_valid(developer));self.assertEqual(v.sdk_valid(developer+i.SDK_SUFFIX,developer),i.sdk_valid(developer+i.SDK_SUFFIX,developer))
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();target=root/'actual';target.mkdir();alias=root/'alias';alias.symlink_to(target,target_is_directory=True)
   argv=[sys.executable,'-I','-B','-c',i.RESOLVE_DEVELOPER]
   self.assertEqual(sp.check_output(argv+[str(alias)],timeout=30),(str(target)+'\n').encode())
   p=sp.run(argv+[str(root/'missing')],capture_output=True,timeout=30)
   self.assertNotEqual(p.returncode,0)
 def test_exact_sdk_alias_and_receipt_gates(self):
  for developer in (i.DEVELOPER,i.DEVELOPER_RC):
   r=complete();commands=r['phaseLedger'][0]['commands']
   commands[1]=cmd('developer-realpath',(developer+'\n').encode())
   commands[2]=cmd('sdk-path',(developer+i.SDK_SUFFIX+'\n').encode())
   self.assertTrue(i.sdk_valid(developer+i.SDK_SUFFIX,developer))
   self.assertTrue(q.parse(i.canon(r),RUN,COMMIT,REPO,'complete')['complete'])
  negatives=[
   (i.DEVELOPER_RC,i.DEVELOPER+i.SDK_SUFFIX,'27.3'),
   (i.DEVELOPER,i.DEVELOPER_RC+i.SDK_SUFFIX,'27.3'),
   (i.DEVELOPER_RC,i.DEVELOPER_RC+i.SDK_SUFFIX.replace('27.3','27.2'),'27.3'),
   (i.DEVELOPER_RC,i.DEVELOPER_RC+i.SDK_SUFFIX.replace('MacOSX27.3.sdk','MacOSX.sdk'),'27.3'),
   (i.DEVELOPER_RC,i.DEVELOPER_RC+i.SDK_SUFFIX.replace('MacOSX.platform','iPhoneSimulator.platform'),'27.3'),
   (i.DEVELOPER_RC,i.DEVELOPER_RC+i.SDK_SUFFIX.replace('/SDKs/','/Other/SDKs/'),'27.3'),
   (i.DEVELOPER_RC+'.other',i.DEVELOPER_RC+'.other'+i.SDK_SUFFIX,'27.3'),
   (i.DEVELOPER_RC.replace('Release_Candidate','Beta'),i.DEVELOPER_RC.replace('Release_Candidate','Beta')+i.SDK_SUFFIX,'27.3'),
   (i.DEVELOPER_RC,i.DEVELOPER_RC+i.SDK_SUFFIX,'27.2'),
   (i.DEVELOPER_RC,i.DEVELOPER_RC+i.SDK_SUFFIX+' ','27.3'),
  ]
  for developer,sdk,version in negatives:
   r=complete();commands=r['phaseLedger'][0]['commands']
   commands[1]=cmd('developer-realpath',(developer+'\n').encode())
   commands[2]=cmd('sdk-path',(sdk+'\n').encode())
   commands[3]=cmd('sdk-version',(version+'\n').encode())
   with self.subTest(developer=developer,sdk=sdk,version=version),self.assertRaises(ValueError):
    q.parse(i.canon(r),RUN,COMMIT,REPO,'complete')
  r=complete();r['schema']='F02-F03-EXACT-HOST-REGRESSION-2'
  with self.assertRaises(ValueError):q.parse(i.canon(r),RUN,COMMIT,REPO,'complete')
  r=complete();r['phaseLedger'][0]['commands'].pop(1)
  with self.assertRaises(ValueError):q.parse(i.canon(r),RUN,COMMIT,REPO,'complete')
 def test_blocked_failure_only(self):
  r=complete();r.pop('result');r['status']='blocked';r['blocker']='ValueError';r['phaseLedger']=r['phaseLedger'][:5]
  last=r['phaseLedger'][-1];last.pop('binarySHA256');last.update(status='error',error=dict(type='ValueError',detail='synthetic failure'),commands=[cmd('compile',rc=1,e=b'x'*20000)])
  x=q.parse(i.canon(r),RUN,COMMIT,REPO,'blocked');self.assertFalse(x['complete']);self.assertEqual(x['lastPhase'],'compile-candidate')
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
