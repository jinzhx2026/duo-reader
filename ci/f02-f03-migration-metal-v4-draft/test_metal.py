"""Synthetic actual inherited lifecycle Metal branch and independent replay."""
import copy,os,subprocess as sp,sys,types,unittest
from pathlib import Path
from unittest.mock import patch
import support as s,receipt as q,diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve();PURE='--pure' in sys.argv
if PURE:sys.argv.remove('--pure')
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.b,cls.h,cls.life,cls.old=s.modules(REPO);cls.mods=cls.b.modules(REPO)
 def run_prefix(self,kind):
  b,h,life,mods=self.b,self.h,self.life,self.mods;v,metal=mods[3:5];seen=[];logs=[];out=Path('/private/synthetic/migration')
  ready=b'Apple metal version 1.0\n';missing=b"error: error: cannot execute tool 'metal' due to missing Metal Toolchain; use: xcodebuild -downloadComponent MetalToolchain\n"
  self.assertEqual(h.sha(missing),'89b399788c3fe43373dc237205a99106a2cdb97aa7565465bddb133346329425')
  def call(argv,**kw):
   seen.append((argv,kw['timeout']));rc=0;stdout=b'';stderr=b''
   if argv==['xcodebuild','-version']:stdout=(v.XCODE+'\n').encode()
   elif argv[1:4]==['-I','-B','-c']:stdout=(v.DEVELOPER_RC+'\n').encode()
   elif argv==['xcrun','--sdk','iphonesimulator','--show-sdk-path']:stdout=(v.DEVELOPER_RC+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk\n').encode()
   elif argv==['xcrun','--sdk','iphonesimulator','--show-sdk-version']:stdout=b'27.3\n'
   elif argv==['xcrun','--sdk','iphonesimulator','swiftc','--version']:stdout=b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n'
   elif argv==[*h.SIM,'list','runtimes','-j']:stdout=b.canon({'runtimes':[dict(identifier=h.RT,isAvailable=True,version='27.3',buildversion='24C64')]})
   elif argv==metal.PROBE:
    if kind=='ready' or sum(a==metal.PROBE for a,_ in seen)>1 and kind!='post-bad':stdout=ready
    else:
     rc=1;stderr=missing
     if kind=='unknown':stderr+=b'other\n'
     if kind=='no-newline':stderr=stderr.rstrip()
     if kind=='mixed':stdout=b'unexpected'
   elif argv==metal.INSTALL:
    if kind=='install-bad':rc=1
   elif argv[:4]==['xcrun','--sdk','iphonesimulator','metal']:
    if kind=='compile-bad':rc=1
   elif argv[:4]==['xcrun','--sdk','iphonesimulator','metallib']:
    if kind=='link-bad':rc=1
   else:raise ValueError('synthetic stop after Metal link')
   return sp.CompletedProcess(argv,rc,stdout,stderr)
  with patch.object(mods[7],'bounded_run',side_effect=call),patch.object(Path,'write_text',return_value=0),patch.object(mods[2],'regular',return_value=b'probe'),patch.dict(os.environ,{'DEVELOPER_DIR':v.DEVELOPER}):
   with self.assertRaises((ValueError,RuntimeError)):life.execute_build(REPO,out,out,mods,None,{},logs)
  report=dict(buildLog=logs,setupLedger=[dict(phase='build',status='error')])
  result=q.metal_evidence(report,mods,self.old,h)
  return report,result,seen
 def test_exact_branch(self):
  for kind,install,link in [('ready',False,True),('missing',True,True),('unknown',False,False),('no-newline',False,False),('mixed',False,False),('install-bad',True,False),('post-bad',True,False),('compile-bad',True,False),('link-bad',True,False)]:
   with self.subTest(kind=kind):
    r,e,seen=self.run_prefix(kind);self.assertEqual(e['installAttempted'],install);self.assertEqual(e['linkSucceeded'],link)
    self.assertEqual(sum(a==self.mods[4].INSTALL for a,_ in seen),int(install))
    if install:self.assertIn((self.mods[4].INSTALL,540),seen)
 def test_receiver_negative(self):
  r,_,_=self.run_prefix('missing');metal=self.mods[4]
  for kind in ('missing-newline','unknown-install','install-argv','failed-install','post-bad','missing-compile','link-argv','duplicate','raw-digest'):
   x=copy.deepcopy(r);log=x['buildLog']
   if kind=='missing-newline':log[6]['stderr']=self.life.stream(metal.MISSING.encode().join([b'error: error: ',b'']))
   elif kind=='unknown-install':log[6]['stderr']=self.life.stream(b'other\n')
   elif kind=='install-argv':log[7]['argv']+=['--bad']
   elif kind=='failed-install':log[7]['rc']=1
   elif kind=='post-bad':log[8]['stdout']=self.life.stream(b'unknown\n')
   elif kind=='missing-compile':log.pop(9)
   elif kind=='link-argv':log[10]['argv'][-1]+='.other'
   elif kind=='duplicate':log.append(copy.deepcopy(log[7]))
   elif kind=='raw-digest':log[6]['stderr']['sha256']='0'*64
   with self.subTest(kind=kind),self.assertRaises((ValueError,RuntimeError,KeyError)):q.metal_evidence(x,self.mods,self.old,self.h)
 @unittest.skipIf(PURE,'requires original SQLite fixture temporary directory')
 def test_original_complete_replay_raw_newline(self):
  b,h,life,old=self.b,self.h,self.life,self.old
  prior={'build':b,'bridge':h,'lifecycle':life,'replay':old,'receipt':q};saved={k:sys.modules.get(k) for k in prior};argv=sys.argv[:]
  try:
   sys.modules.update(prior);sys.argv=['test_native.py',str(REPO)]
   m=types.ModuleType('migration_v4_complete_fixture');p=REPO/s.PRIOR/'test_native.py'
   exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);report=m.make(self.mods)
  finally:
   sys.argv[:]=argv
   for k,v in saved.items():
    if v is None:sys.modules.pop(k,None)
    else:sys.modules[k]=v
  report['buildLog'][6:7]=self.run_prefix('missing')[0]['buildLog'][6:9]
  self.assertEqual(old.replay(REPO,report)['classification'],'actual-native-files-migration-structural-state-only')
  report['buildLog'][6]['stderr']=life.stream(b'error: error: '+self.mods[4].MISSING.encode())
  with self.assertRaises(ValueError):old.replay(REPO,report)
 def test_distinct_fallback(self):
  b,h,life=self.b,self.h,self.life;commit=s.git(REPO,'rev-parse','HEAD').decode().strip()
  r=dict(schema=life.SCHEMA,scope=life.SCOPE,run='123',commit=commit,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,blocker='UnexpectedInvocationExit',runtimeAdmissionVersion='F02-F03-RUNTIME-ABSENT-V3',metalAdmissionVersion=s.METAL_VERSION)
  self.assertFalse(q.parse(b.canon(r),'123',commit,REPO)['metalProvision']['installAttempted'])
  r.pop('metalAdmissionVersion')
  with self.assertRaises(ValueError):q.parse(b.canon(r),'123',commit,REPO)
if __name__=='__main__':unittest.main()
