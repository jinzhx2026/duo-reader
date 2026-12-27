"""Exact nested synthetic receipt and setup command ledger tests; no Mac."""
import copy,sys,types,unittest
from pathlib import Path
import invoke as i,diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve()
VERSION='Apple metal version 27.3.0\n'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.mods=i.modules(REPO);life,sr,rec,*_=cls.mods;cls.sr=sr
  names={'prepare':rec.p,'state_replay':sr,'lifecycle':life,'receipt':rec};old={k:sys.modules.get(k) for k in names};argv=list(sys.argv);sys.modules.update(names)
  try:
   sys.argv=['test_native.py',str(REPO)];path=REPO/i.NATIVE/'test_native.py';raw=path.read_bytes();i.need(i.sha(raw)=='563c70fdb5cfc4e6f41ded492f5cfe12f7ffcd140210496f76ce71c481737ffa','exact nested synthetic fixture');m=types.ModuleType('b10_nested_test');m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);m.Tests.setUpClass();cls.native=m.Tests().report()
  finally:
   sys.argv[:]=argv
   for k,v in old.items():
    if v is None:sys.modules.pop(k,None)
    else:sys.modules[k]=v
 def report(self,missing=False):
  r=i.fresh_report();r.update(diagnosticCompleted=True,native=copy.deepcopy(self.native),setupLedger=[dict(phase=n,start=j*10,end=j*10+1,status='ok') for j,n in enumerate(i.SETUP)],generatorArchiveSHA256=d.ZIP_SHA)
  def row(phase,argv,out='',label='setup-command',code=0,err=''):
   r['setupCommands'].append(dict(phase=phase,argv=argv,code=code,label=label,stdout=out,stderr=err))
  row('xcode',['uname','-m'],'arm64\n');row('xcode',['xcodebuild','-version'],'Xcode 27.3\nBuild version 27C47\n');row('xcode',['xcrun','--sdk','iphonesimulator','--show-sdk-version'],'27.3\n')
  if missing:
   row('metal',d.PROBE,label='metal-probe',code=1,err=self.mods[4].MISSING);row('metal',['xcodebuild','-downloadComponent','MetalToolchain'],label='metal-install');row('metal',d.PROBE,VERSION,label='metal-post-install');r['metalReport']=dict(metalInitialStatus='missing',metalInstallAttempted=True,metalPostStatus='ready',metalReady=True)
  else:
   row('metal',d.PROBE,VERSION,label='metal-probe');r['metalReport']=dict(metalInitialStatus='ready',metalInstallAttempted=False,metalPostStatus='not-needed',metalReady=True)
  for k,argv in enumerate(d.LINK):row('metal-link',argv,VERSION if k<3 else '')
  row('generator-fetch',d.FETCH);row('generator-install',d.INSTALL[0]);row('generator-install',d.INSTALL[1],'Version: 2.46.0\n')
  r['linkProof']={n:self.sr.blob(raw,1<<20) for n,raw in [('probe.metal',d.SHADER),('probe.air',b'synthetic-air'),('probe.metallib',b'synthetic-lib')]};return r
 def content(self,r):return {'checks.json':i.canon(r),'run.log':b'synthetic only\n','toolchain.txt':b'Xcode 27.3\nBuild version 27C47\n27.3\n'}
 def test_ready_and_single_missing(self):
  for missing in (False,True):
   r=self.report(missing);d.verify_setup(r,self.mods);result=d.replay(REPO,self.content(r));self.assertEqual(result['classification'],'phone-cover-00-01-policy-observed-cleanup-confirmed');self.assertFalse(result['opticalEvidence'])
 def test_setup_rejection(self):
  for kind in ('extra-install','unknown','wrong-link','wrong-shader','phase','archive','inner-incomplete','wrong-version'):
   r=self.report(True)
   if kind=='extra-install':r['setupCommands'].insert(5,copy.deepcopy(r['setupCommands'][4]))
   elif kind=='unknown':r['setupCommands'][3]['stderr']='other error'
   elif kind=='wrong-link':r['setupCommands'][9]['argv']=['xcrun','bad']
   elif kind=='wrong-shader':r['linkProof']['probe.metal']=self.sr.blob(b'wrong',1<<20)
   elif kind=='phase':r['setupLedger'][0]['phase']='wrong'
   elif kind=='archive':r['generatorArchiveSHA256']='f'*64
   elif kind=='inner-incomplete':r['native']['diagnosticCompleted']=False
   elif kind=='wrong-version':r['setupCommands'][-1]['stdout']='2.46.0-unknown'
   with self.subTest(kind=kind),self.assertRaises((ValueError,RuntimeError)):d.replay(REPO,self.content(r))
 def test_incomplete_never_promotes(self):
  r=i.fresh_report();r.update(blocker='test',outerError=dict(type='test',detail='synthetic only'));self.assertEqual(d.replay(REPO,self.content(r))['classification'],'blocked-or-incomplete-no-b10-phone-proof')
if __name__=='__main__':unittest.main()
