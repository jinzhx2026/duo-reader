"""Exact selected36 V2 runner initialization and intercepted actual RC toolchain."""
import ast,io,json,os,sys,types,unittest,uuid,subprocess as sp
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scope as s,invoke as i,receipt as q
REPO=Path(sys.argv.pop(1)).resolve()
def disjoint_mock_scratch(repo):
 repo=Path(repo).resolve()
 return next(p for p in (Path('/tmp').resolve(),Path('/var/tmp').resolve(),Path('/dev/shm').resolve(),Path('/dev').resolve()) if p.is_dir() and not p.is_relative_to(repo) and not repo.is_relative_to(p))
class Tests(unittest.TestCase):
 def test_every_inherited_scope_reference(self):
  v1=s.module(s.exact(REPO,s.V1+'/scope.py',s.V1_SHA,s.FREEZE),REPO/s.V1/'scope.py','selected36_v1_actual_missing_alias')
  requirements={}
  for name,h in [('invoke.py','c57db5ed96cf2509410fcc667795aad9bb8d68089e332ae84c4c153f88c948d4'),('receipt.py','900f6bd4155dbbf08261956fd9e711e362c0dc47a621ab246f045a56e1f9e259')]:
   tree=ast.parse(s.exact(REPO,s.PREVIOUS+'/'+name,h))
   requirements[name]={x.attr for x in ast.walk(tree) if isinstance(x,ast.Attribute) and isinstance(x.value,ast.Name) and x.value.id=='s'}
   self.assertTrue(all(hasattr(s,n) for n in requirements[name]))
  self.assertEqual({n for n in requirements['invoke.py'] if not hasattr(v1,n)},{'COLLECT','COLLECT_SHA'})
  self.assertEqual({n for n in requirements['receipt.py'] if not hasattr(v1,n)},set())
  self.assertEqual((len(requirements['invoke.py']),len(requirements['receipt.py'])),(16,14))
  self.assertEqual((s.COLLECT,s.COLLECT_SHA),(s.old.COLLECT,s.old.COLLECT_SHA))
  self.assertEqual(s.sha(s.exact(REPO,s.COLLECT,s.COLLECT_SHA)),s.COLLECT_SHA)
 def test_actual_inherited_initialization_and_toolchain_path(self):
  # The real inherited run(), scope.inputs(), exact collector module and
  # command construction execute. Intercept only owned native subprocess
  # calls and the final report write. Deliberately stop at source admission.
  class StopBeforeSource(RuntimeError):pass
  class Sink(io.BytesIO):
   def close(self):pass
  v,_,_,_=s.inputs(REPO);scratch=disjoint_mock_scratch(REPO);out=scratch/('selected36-intercept-'+str(uuid.uuid4())+'.json');sink=Sink();calls=[];collector=[]
  developer=v.DEVELOPER_RC;commands=[
   (['xcodebuild','-version'],30,(v.XCODE+'\n').encode()),
   ([sys.executable,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],30,(developer+'\n').encode()),
   (['xcrun','--sdk','iphonesimulator','--show-sdk-path'],30,(developer+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk\n').encode()),
   (['xcrun','--sdk','iphonesimulator','--show-sdk-version'],30,b'27.3\n'),
   (['xcrun','--sdk','iphonesimulator','swiftc','--version'],30,b'Apple Swift version 6.3 synthetic\nTarget: arm64-apple-macosx26.6\n'),
  ]
  # No real tool invocation (not even version). Real source imports and git provenance stay on.
  real_module=s.module
  def module(raw,path,name):
   m=real_module(raw,path,name)
   if name=='minimal_bounded':
    self.assertEqual(Path(path),REPO/s.COLLECT);self.assertEqual(s.sha(raw),s.COLLECT_SHA)
    self.assertTrue(callable(m.bounded_run));collector.append(name)
    def fake(args,**kw):
     index=len(calls);self.assertLess(index,len(commands),'unexpected extra native command')
     expected,timeout,stdout=commands[index];self.assertEqual(args,expected);self.assertGreater(kw['timeout'],0);self.assertLessEqual(kw['timeout'],timeout)
     self.assertEqual({k:kw[k] for k in ('check','capture_output','text')},{'check':False,'capture_output':True,'text':True})
     calls.append(args);return sp.CompletedProcess(args,0,stdout,b'')
    m.bounded_run=fake
   return m
  def stop(repo):raise StopBeforeSource('intentional offline boundary after exact toolchain')
  real_open=Path.open
  def opener(path,*args,**kw):
   if path==out:self.assertEqual(args,('xb',));return sink
   return real_open(path,*args,**kw)
  shallow=Path('/tmp').resolve()/'synthetic-shallow'/'repo';candidate=disjoint_mock_scratch(shallow);self.assertFalse(candidate.is_relative_to(shallow) or shallow.is_relative_to(candidate))
  ref=s.git(REPO,'rev-parse','HEAD').decode().strip();cwd=Path.cwd()
  try:
   os.chdir(REPO)
   with patch.object(i.platform,'system',lambda:'Darwin'),patch.object(i.platform,'machine',lambda:'arm64'),patch.dict(os.environ,DEVELOPER_DIR=v.DEVELOPER,GITHUB_RUN_ID='123',GITHUB_SHA=ref),patch.object(s,'module',module),patch.object(s,'expected_map',stop),patch.object(Path,'open',opener):
    self.assertEqual(i.run(REPO,scratch,out,'123',ref),1)
  finally:os.chdir(cwd)
  self.assertEqual(collector,['minimal_bounded']);self.assertEqual(calls,[x[0] for x in commands]);self.assertFalse(out.exists())
  report=json.loads(sink.getvalue());self.assertEqual(report['schema'],i.SCHEMA);self.assertEqual(report['blocker'],'StopBeforeSource')
  rows=report['phaseLedger'];self.assertEqual([(r['phase'],r['status']) for r in rows],[('toolchain','ok'),('source','error')]);self.assertEqual(tuple(x['label'] for x in rows[0]['commands']),i.COMMANDS['toolchain'][0])
  self.assertEqual(rows[1]['commands'],[]);self.assertNotIn('result',report)
  # Actual independent receiver accepts this intentional blocked synthetic
  # prefix only, using the exact full source map metadata, not an App pass.
  prior=json.loads(s.exact(REPO,s.MANIFEST,s.MANIFEST_SHA))['oldMap']
  full={**s.hashes(s.previous(REPO).source_rows(REPO)),**prior,**s.POST};self.assertEqual(s.summary(full)['sourceMapSHA256'],s.NEW_FULL)
  with patch.object(s,'expected_map',lambda repo:full):
   result=q.parse(sink.getvalue(),'123',ref,REPO,'blocked');self.assertFalse(result['complete']);self.assertFalse(result['actualAppCompile'])
   report['schema']='COMBINED36-F02-F03-E06-D06-APP-COMPILE-1'
   with self.assertRaises(ValueError):q.parse(s.canon(report),'123',ref,REPO,'blocked')
if __name__=='__main__':unittest.main()
