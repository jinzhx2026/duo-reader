"""Offline source/command/binary/receipt synthetic replay; no Apple Swift/age."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
import invoke as i,receipt as r
REPO=Path(sys.argv.pop(1)).resolve();COMMIT=i.git(REPO,'rev-parse','HEAD').decode().strip();RUN='123'
def report():
 src=Path('/private/synthetic/scratch/sources');actual_repo=Path('/private/synthetic/repo');py='/usr/bin/python3';sdk=i.DEVELOPER_RC+i.SDK_SUFFIX
 hashes={v:i.sha(v.encode()) for v in i.VARIANTS};rows=[]
 def cmd(label,args,out=''):
  return dict(label=label,argv=args,returnCode=0,stdout=i.stream(out.encode()),stderr=i.stream(b''))
 for k,n in enumerate(i.PHASES):
  row=dict(phase=n,start=10*k,end=10*k+1,status='ok',commands=[]);rows.append(row)
  if n=='toolchain':
   row['commands']=[cmd('xcode',['xcodebuild','-version'],i.XCODE+'\n'),cmd('developer-realpath',[py,'-I','-B','-c',i.RESOLVE_DEVELOPER,i.DEVELOPER],i.DEVELOPER_RC+'\n'),cmd('sdk-path',['xcrun','--sdk','macosx','--show-sdk-path'],sdk+'\n'),cmd('sdk-version',['xcrun','--sdk','macosx','--show-sdk-version'],'27.3\n'),cmd('swift-version',['xcrun','--sdk','macosx','swiftc','--version'],'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n')]
  elif n=='source':row['commands']=[cmd('prepare',[py,'-I','-B',str(actual_repo/i.DIR/'prepare.py'),'--repo',str(actual_repo),'--out',str(src)],json.dumps(i.GENERATED,sort_keys=True)+'\n')]
  elif n.startswith('compile-'):
   v=n.removeprefix('compile-');binary=src.parent/(v+'-host');row.update(binarySHA256=hashes[v],commands=[cmd('compile',i.compiler_args(src,binary,sdk,v)),cmd('arch',['xcrun','lipo','-archs',str(binary)],'arm64\n')])
  elif n.startswith('run-'):
   v=n.removeprefix('run-');binary=src.parent/(v+'-host');row.update(binarySHA256=hashes[v],privateTempRootEmpty=True,commands=[cmd('execute',[str(binary)],i.MARKERS[v]+'\n')])
 return dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='complete',phaseLedger=rows,result=i.result_for(hashes))
class Tests(unittest.TestCase):
 def test_exact_source_and_commands(self):
  i.input_guard(REPO)
  import subprocess as sp
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();src=root/'sources'
   raw=sp.check_output([sys.executable,'-I','-B',str(REPO/i.DIR/'prepare.py'),'--repo',str(REPO),'--out',str(src)],timeout=120)
   self.assertEqual(json.loads(raw),i.GENERATED);i.prepared(src)
   sdk=i.DEVELOPER_RC+i.SDK_SUFFIX
   old=i.compiler_args(src,root/'old-host',sdk,'old');new=i.compiler_args(src,root/'new-host',sdk,'new')
   self.assertIn('F04_LEGACY',old);self.assertNotIn('F04_LEGACY',new)
   self.assertIn(str(src/'old/CitationWorker.swift'),old);self.assertIn(str(src/'new/CitationWorker.swift'),new)
   self.assertNotIn(str(src/'old/CitationWorker.swift'),new);self.assertNotIn(str(src/'new/CitationWorker.swift'),old)
   self.assertFalse(any('simctl' in x or 'xcodebuild' in x for x in old+new))
   (src/'common/extra.swift').write_bytes(b'bad')
   with self.assertRaises(ValueError):i.prepared(src)
 def test_complete_and_negatives(self):
  v=report();self.assertEqual(r.parse(i.canon(v),RUN,COMMIT,REPO,'complete')['classification'],'complete-apple-extracted-citation-worker-synthetic-parser')
  for fault in ('sdk','marker','binary','source','argv','temp','scope','order','exit','status'):
   x=copy.deepcopy(v);rows=x['phaseLedger']
   if fault=='sdk':rows[0]['commands'][2]['stdout']=i.stream((i.DEVELOPER_RC+'/wrong.sdk\n').encode())
   if fault=='marker':rows[5]['commands'][0]['stdout']=i.stream((i.MARKERS['old']+'\n').encode())
   if fault=='binary':rows[5]['binarySHA256']=rows[3]['binarySHA256']
   if fault=='source':rows[1]['commands'][0]['stdout']=i.stream(b'{}\n')
   if fault=='argv':rows[4]['commands'][0]['argv'].insert(4,'F04_LEGACY')
   if fault=='temp':rows[5]['privateTempRootEmpty']=False
   if fault=='scope':x['result']['actualApp']=True
   if fault=='order':rows[2],rows[4]=rows[4],rows[2]
   if fault=='exit':rows[5]['commands'][0]['returnCode']=1
   if fault=='status':x['status']='blocked'
   with self.subTest(fault=fault),self.assertRaises(ValueError):r.parse(i.canon(x),RUN,COMMIT,REPO,'complete')
  blocked=dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='blocked',phaseLedger=[],blocker='UnexpectedInvocationExit')
  self.assertFalse(r.parse(i.canon(blocked),RUN,COMMIT,REPO,'blocked')['complete'])
 def test_prior_rc_alias_only(self):
  self.assertTrue(i.sdk_valid(i.DEVELOPER_RC+i.SDK_SUFFIX,i.DEVELOPER_RC))
  for root in ('/Applications/Xcode_27.4.app/Contents/Developer','/Applications/Xcode_27.3_beta.app/Contents/Developer'):
   self.assertFalse(i.sdk_valid(root+i.SDK_SUFFIX,root))
  self.assertFalse(i.sdk_valid(i.DEVELOPER+i.SDK_SUFFIX,i.DEVELOPER_RC))
if __name__=='__main__':unittest.main()
