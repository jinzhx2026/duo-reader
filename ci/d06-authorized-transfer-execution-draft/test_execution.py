"""Exact source stage and synthetic receipt negatives only; no Swift/age."""
import os,subprocess as sp,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
import invoke as i,receipt as q
REPO=Path(sys.argv.pop(1)).resolve();COMMIT=i.git(REPO,'rev-parse','HEAD').decode().strip();RUN='123'
PATHS={'repo':'/private/repo','scratch':'/private/scratch','python':'/usr/bin/python3'}
def cmd(label,s=b'',rc=0,e=b''):
 v=i.input_guard(REPO);repo=PATHS['repo'];scratch=Path(PATHS['scratch']);src=scratch/'sources';exe=scratch/'authorization-transfer-host';python=PATHS['python'];sdk=v.DEVELOPER_RC+v.SDK_SUFFIX
 args={'xcode':['xcodebuild','-version'],'developer-realpath':[python,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],'sdk-path':['xcrun','--sdk','macosx','--show-sdk-path'],'sdk-version':['xcrun','--sdk','macosx','--show-sdk-version'],'swift-version':['xcrun','--sdk','macosx','swiftc','--version'],'uid':['/usr/bin/id','-u'],'prepare':[python,'-I','-B',str(Path(repo)/i.DIR/'prepare.py'),'--repo',repo,'--out',str(src)],'compile':i.compiler_args(src,exe,sdk),'arch':['xcrun','lipo','-archs',str(exe)],'execute':[str(exe)]}
 return dict(label=label,argv=args[label],returnCode=rc,stdout=i.stream(s),stderr=i.stream(e))
def complete():
 v=i.input_guard(REPO);binary='a'*64
 commands=[cmd('xcode',(v.XCODE+'\n').encode()),cmd('developer-realpath',(v.DEVELOPER_RC+'\n').encode()),cmd('sdk-path',(v.DEVELOPER_RC+v.SDK_SUFFIX+'\n').encode()),cmd('sdk-version',b'27.3\n'),cmd('swift-version',b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n'),cmd('uid',b'501\n')]
 rows=[]
 for k,n in enumerate(i.PHASES):
  row=dict(phase=n,start=2*k,end=2*k+1,status='ok',commands=[])
  if n=='toolchain':row['commands']=commands
  if n=='source':row['commands']=[cmd('prepare',i.stage_stdout().encode())]
  if n=='compile':row.update(commands=[cmd('compile'),cmd('arch',b'arm64\n')],binarySHA256=binary)
  if n=='run':row.update(commands=[cmd('execute',(i.MARKER+'\n').encode())],binarySHA256=binary,privateTempRootEmpty=True)
  rows.append(row)
 return dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='complete',phaseLedger=rows,hostPaths=dict(PATHS),result=i.result_for(binary))
class Tests(unittest.TestCase):
 def test_exact_source_stage_and_three_compile_inputs(self):
  i.input_guard(REPO)
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();out=root/'source'
   raw=sp.check_output([sys.executable,'-I','-B',str(REPO/i.DIR/'prepare.py'),'--repo',str(REPO),'--out',str(out)],cwd=REPO,timeout=180)
   self.assertEqual(raw,i.stage_stdout().encode());i.prepared(out)
   args=i.compiler_args(out,root/'binary','/sdk')
   self.assertEqual([Path(x).name for x in args if x.endswith('.swift')],list(i.GENERATED))
   self.assertIn('-Onone',args);self.assertNotIn('simctl',' '.join(args));self.assertNotIn('Benchmark',' '.join(args))
   (out/'TransferChecks.swift').write_text('corrupt')
   with self.assertRaises(ValueError):i.prepared(out)
 def test_complete_and_negative_receipt(self):
  self.assertTrue(q.parse(i.canon(complete()),RUN,COMMIT,REPO,'complete')['complete'])
  for what in ('schema','source','marker','extra-marker','binary','phase','exit','clock','private-tail','toolchain','alias','sdk-version','uid','arch','temp','durability','os','case','provider','argv','path','status'):
   r=complete()
   if what=='schema':r['schema']='F02-F03-EXACT-HOST-REGRESSION-2'
   if what=='source':r['phaseLedger'][1]['commands'][0]=cmd('prepare',b'{}\n')
   if what=='marker':r['phaseLedger'][3]['commands'][0]=cmd('execute',b'WRONG\n')
   if what=='extra-marker':r['phaseLedger'][3]['commands'][0]=cmd('execute',((i.MARKER+'\n')*2).encode())
   if what=='binary':r['phaseLedger'][3]['binarySHA256']='b'*64
   if what=='phase':r['phaseLedger'].pop(2)
   if what=='exit':r['phaseLedger'][3]['commands'][0]=cmd('execute',rc=1)
   if what=='clock':r['phaseLedger'][-1]['end']=901
   if what=='private-tail':r['phaseLedger'][2]['commands'][0]['stderr']['tailSHA256']='0'*64
   if what=='toolchain':r['phaseLedger'][0]['commands'][0]=cmd('xcode',b'Xcode 27.2\n')
   if what=='alias':r['phaseLedger'][0]['commands'][1]=cmd('developer-realpath',b'/Applications/Xcode_27.3_Beta.app/Contents/Developer\n')
   if what=='sdk-version':r['phaseLedger'][0]['commands'][3]=cmd('sdk-version',b'27.2\n')
   if what=='uid':r['phaseLedger'][0]['commands'][5]=cmd('uid',b'0\n')
   if what=='arch':r['phaseLedger'][2]['commands'][1]=cmd('arch',b'x86_64\n')
   if what=='temp':r['phaseLedger'][3]['privateTempRootEmpty']=False
   if what=='durability':r['result']['actualProductDurability']=True
   if what=='os':r['result']['actualOSPermission']=True
   if what=='provider':r['result']['actualProvider']=True
   if what=='case':r['result']['caseIDs'].pop()
   if what=='argv':r['phaseLedger'][2]['commands'][0]['argv'].append('/other.swift')
   if what=='path':r['hostPaths']['scratch']=r['hostPaths']['repo']+'/unsafe'
   if what=='status':r['status']='blocked'
   with self.subTest(what=what),self.assertRaises(ValueError):q.parse(i.canon(r),RUN,COMMIT,REPO,'complete')
 def test_blocked_failure_only(self):
  r=complete();r.pop('result');r['status']='blocked';r['blocker']='ValueError';r['phaseLedger']=r['phaseLedger'][:4]
  last=r['phaseLedger'][-1];last.pop('binarySHA256');last.pop('privateTempRootEmpty');last.update(status='error',error=dict(type='ValueError',detail='synthetic failure'),commands=[cmd('execute',rc=1,e=b'x'*20000)])
  x=q.parse(i.canon(r),RUN,COMMIT,REPO,'blocked');self.assertFalse(x['complete']);self.assertEqual(x['lastPhase'],'run')
  r['phaseLedger'][-1]['binarySHA256']='a'*64
  with self.assertRaises(ValueError):q.parse(i.canon(r),RUN,COMMIT,REPO,'blocked')
  fallback=dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='blocked',phaseLedger=[],blocker='UnexpectedInvocationExit')
  self.assertFalse(q.parse(i.canon(fallback),RUN,COMMIT,REPO,'blocked')['complete'])
  fallback['blocker']='invented'
  with self.assertRaises(ValueError):q.parse(i.canon(fallback),RUN,COMMIT,REPO,'blocked')
 def test_nonapple_sender_blocks_without_any_commands(self):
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
