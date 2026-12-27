"""Source-only negative controls. No simulator, native build or media generation."""
import json,os,plistlib,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import lifecycle as l
REPO=Path(sys.argv.pop(1)).resolve()
REF=l.FREEZE
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name).resolve()/'repo'
  l.git(REPO,'clone','-q','--shared','--no-checkout',str(REPO),str(cls.repo));l.git(cls.repo,'checkout','-q','--detach',REF)
  cls.m=l.modules(cls.repo,REF);cls.s=l.source(cls.repo,REF,cls.m)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def test_exact_new_source_map_and_full_compiler_lists(self):
  s=self.s;m=self.m;self.assertEqual(m.prepare.mapsha(s['final']),m.prepare.NATIVE_MAP)
  self.assertEqual(sum(n.startswith('DuoReader/') and n.endswith('.swift') for n in s['final']),36)
  self.assertEqual(sum(n.startswith('DuoReaderUITests/') and n.endswith('.swift') for n in s['final']),2)
  self.assertEqual(s['final'][m.prepare.ASSET],m.prepare.BAD_SHA)
  for target,w in s['targets'].items():
   rows=[os.fsencode(str(self.repo/n)) for n in w]
   good=b'\n'.join(rows)+b'\n'
   self.assertEqual(l.records(good,self.repo,target,w,m.fl)['required'],len(w))
   for bad in (b'\n'.join(rows[:-1]),good+rows[0]+b'\n',good+os.fsencode(str(self.repo/m.prepare.ASSET))+b'\n'):
    with self.assertRaises(ValueError):l.records(bad,self.repo,target,w,m.fl)
 def test_bound_exact_prepared_and_generated_only_exceptions(self):
  m=self.m;s=self.s
  with tempfile.TemporaryDirectory() as t:
   build=Path(t).resolve()/'build';l.git(self.repo,'clone','-q','--shared','--no-checkout',str(self.repo),str(build));l.git(build,'checkout','-q','--detach',REF)
   l.prepare_candidate(build,REF,m);l.build_scope(self.repo,build,REF,m,s)
   asset=build/m.prepare.ASSET;asset.write_bytes(b'missing actual resource')
   with self.assertRaises(ValueError):l.build_scope(self.repo,build,REF,m,s)
   asset.write_bytes(m.prepare.BAD)
   # Synthetic XcodeGen lexical and raw plist fixtures only; no compile claim.
   audit=m.gen.load_audit(self.repo)
   for n,v in audit.EXPECTED.items():(build/n).write_bytes(audit.canonical(v))
   pbx=build/'DuoReader.xcodeproj/project.pbxproj';pbx.parent.mkdir();pbx.write_text('INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;\nB02RealCanopyFailureUITests.swift Genesis.mp4')
   gen=l.build_scope(self.repo,build,REF,m,s,True)
   files={k:m.gen.blob(b'\n'.join(os.fsencode(str(build/n)) for n in w)) for k,w in s['targets'].items()}
   proof=dict(version='B02-CANOPY-BUILD-1',commit=REF,case=l.CASE,sourceMap=m.prepare.NATIVE_MAP,sourceRoot=str(build),before=gen,after=gen,filelists=files,resourceSHA256=m.prepare.BAD_SHA)
   result=l.validate_build(self.repo,REF,m,proof);self.assertEqual({k:v['required'] for k,v in result.items()},{'DuoReader':82,'BookShare':2,'DuoReaderUITests':17})
   proof['resourceSHA256']='0'*64
   with self.assertRaises(ValueError):l.validate_build(self.repo,REF,m,proof)
   proof['resourceSHA256']=m.prepare.BAD_SHA
   (build/'DuoReader'/'unexpected.swift').write_text('not allowed')
   with self.assertRaises(ValueError):l.build_scope(self.repo,build,REF,m,s,True)
 def test_source_only_native_entry_forbidden(self):
  # A Linux/mock host cannot enter the actual diagnostic from the CLI.
  cmd=[sys.executable,'-B',str(Path(l.__file__)),'diagnostic','--repo',str(self.repo),'--ref',REF,'--scratch','/never-created-b02','--out','/never-created-b02-out']
  env=dict(os.environ);env.pop('GITHUB_SHA',None);env.pop('GITHUB_RUN_ID',None)
  r=sp.run(cmd,capture_output=True,env=env);self.assertNotEqual(r.returncode,0);self.assertIn(b'actual authorized CI only',r.stderr)
  self.assertNotIn(b'B02_CANOPY_NATIVE_STRUCTURAL_OK',r.stdout)
 def test_actual_case_invocation_and_original_span(self):
  u='12345678-9ABC-4DEF-8012-3456789ABCD0'
  cmd=('xcodebuild test-without-building -xctestrun /tmp/DuoReader_iphonesimulator27.3-arm64.xctestrun -destination "platform=iOS Simulator,id='+u+'" -parallel-testing-enabled NO -resultBundlePath /tmp/Phone.xcresult -only-testing:'+l.CASE)
  case="Test Case '-[DuoReaderUITests.B02RealCanopyFailureUITests testNormalLaunchRealCanopyFailure]'"
  raw=(cmd+'\n'+case+' started.\n'+case+' passed.\n').encode();l.invocation(self.m,raw,u)
  for bad in (raw.replace(b'passed.',b'failed.'),raw+raw,raw.replace(b'-parallel-testing-enabled NO',b'-parallel-testing-enabled YES')):
   with self.assertRaises(ValueError):l.invocation(self.m,bad,u)
  ev={k:{'epoch':t} for k,t in zip(('record-request','record-ready','test-start','test-exit','record-stop'),(10,11,12,30,31))}
  self.assertEqual(l.span(self.m,[0,20],ev,13,14,15,16,29)['visual'],'not-evaluated')
  for times,pts in (((13,14,15,16,29),[0,12]),((13,14,18,16,29),[0,20]),((13,14,15,16,32),[0,20])):
   with self.assertRaises(ValueError):l.span(self.m,pts,ev,*times)
 def test_actual_installed_resource_and_runner_identity_mock(self):
  m=self.m;u='12345678-9ABC-4DEF-8012-3456789ABCD0'
  with tempfile.TemporaryDirectory() as t:
   dev=Path(t).resolve()/u/'data';dev.mkdir(parents=True)
   def bundle(name,identifier,where,raw):
    root=where/name;root.mkdir(parents=True);exe=name.split('.')[0]
    (root/'Info.plist').write_bytes(plistlib.dumps(dict(CFBundleIdentifier=identifier,CFBundleExecutable=exe)))
    (root/exe).write_bytes(raw);return root
   def data(suffix,bid):
    root=dev/'Containers/Data/Application'/(u[:-1]+suffix);root.mkdir(parents=True)
    (root/'.com.apple.mobile_container_manager.metadata.plist').write_bytes(plistlib.dumps(dict(MCMMetadataIdentifier=bid)));return root
   a=bundle('DuoReader.app',l.BUNDLE,dev/'Containers/Bundle/Application'/(u[:-1]+'1'),b'app')
   r=bundle('DuoReaderUITests-Runner.app',l.RUNNER,dev/'Containers/Bundle/Application'/(u[:-1]+'2'),b'runner')
   share=bundle('BookShare.appex',l.BUNDLE+'.share',a/'PlugIns',b'share')
   plug=bundle('DuoReaderUITests.xctest',l.BUNDLE+'.uitests',r/'PlugIns',b'plugin')
   ad=data('3',l.BUNDLE);rd=data('4',l.RUNNER)
   resource=a/'Genesis.mp4';resource.write_bytes(m.prepare.BAD)
   pins=dict(apps={l.BUNDLE:l.sha(b'app'),l.RUNNER:l.sha(b'runner')},shareSHA256=l.sha(b'share'),pluginSHA256=l.sha(b'plugin'),resourceSHA256=m.prepare.BAD_SHA)
   paths={(l.BUNDLE,'app'):a,(l.BUNDLE,'data'):ad,(l.RUNNER,'app'):r,(l.RUNNER,'data'):rd}
   def command(cmd,timeout):self.assertEqual(cmd[:4],[*l.SIM,'get_app_container',u]);return str(paths[tuple(cmd[4:])])
   with patch.object(m.life,'command',side_effect=command):
    before,raw,got=l.install_view(m,dev,u,pins);self.assertEqual(raw,m.prepare.BAD);self.assertEqual(got,ad)
    gate,raw,got=l.install_view(m,dev,u,pins,True);self.assertEqual(gate['apps'],pins['apps']);self.assertEqual(gate['appContainer'],before['appContainer'])
    resource.write_bytes(b'not the actual malformed file')
    with self.assertRaises(ValueError):l.install_view(m,dev,u,pins,True)
    resource.write_bytes(m.prepare.BAD);(plug/'DuoReaderUITests').write_bytes(b'wrong plugin')
    with self.assertRaises(ValueError):l.install_view(m,dev,u,pins,True)
 def test_incomplete_failure_lifecycle_never_replays(self):
  with tempfile.TemporaryDirectory() as t:
   out=Path(t).resolve();(out/'lifecycle.json').write_bytes(l.canon(dict(version='B02-CANOPY-LIFECYCLE-1',case=l.CASE,commit=REF,events=[],diagnosticCompleted=False,acceptance='not-evaluated',failure={'phase':'build'})))
   with self.assertRaises(ValueError):l.evaluate(self.repo,REF,out)
if __name__=='__main__':unittest.main()
