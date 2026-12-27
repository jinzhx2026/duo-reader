"""Synthetic exact classifier/setup counterexamples; never native."""
import json,os,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import setup as s
REPO=Path(sys.argv.pop(1)).resolve()
RT,M,C,G=s.modules(REPO)
ROW={'identifier':RT.RT,'version':'27.3','buildversion':'24C64','isAvailable':True}
READY=(0,'Apple metal version 33000.1','')
MISSING=(1,'',"error: error: cannot execute tool 'metal' due to missing Metal Toolchain; use: xcodebuild -downloadComponent MetalToolchain\n")
class Tests(unittest.TestCase):
 def runmock(self,phase,rows,fail=False):
  seen=[];gen=[]
  def call(args,**kw):
   seen.append((args,kw['timeout']));want,limit,out=rows[len(seen)-1];self.assertEqual((args,kw['timeout']),(want,limit))
   rc,a,b=out
   if 'metallib' in args and rc==0:Path('../probe.metallib').write_bytes(b'fake synthetic')
   return sp.CompletedProcess(args,rc,a,b)
  c=types.SimpleNamespace(bounded_run=call,decode=C.decode,pairs=C.pairs,reject_constant=C.reject_constant)
  g=types.SimpleNamespace(generator_fetch=lambda:gen.append('fetch'),generator_install=lambda:gen.append('install'))
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'repo';p.mkdir();cwd=Path.cwd();os.chdir(p)
   try:
    if fail:
     with self.assertRaises((RuntimeError,ValueError,json.JSONDecodeError)):s.prereq(REPO,phase,(RT,M,c,g))
    else:s.prereq(REPO,phase,(RT,M,c,g))
   finally:os.chdir(cwd)
  self.assertEqual(len(seen),len(rows))
  self.assertEqual(gen,['fetch','install'] if phase=='toolchain' and not fail else [])
 def inv(self,rows):return (RT.LIST,45,(0,json.dumps({'runtimes':rows}),'' ))
 def good(self,args,limit=45,out=''):return args,limit,(0,out,'')
 def toolbase(self):return [self.good(['uname','-m'],out='arm64'),self.good(['xcodebuild','-version'],out='Xcode 27.3\nBuild version 27C47'),self.good(['xcrun','--sdk','iphonesimulator','--show-sdk-version'],out='27.3')]
 def tooltail(self):
  sdk=['--sdk','iphonesimulator']
  return [self.good(['xcrun','--no-cache',*sdk,'metal','--version']),self.good(['xcrun',*sdk,'metal','--version']),self.good(['xcrun',*sdk,'metal','-c','-target','air64-apple-ios27.3-simulator','../probe.metal','-o','../probe.air'],120),self.good(['xcrun',*sdk,'metallib','../probe.air','-o','../probe.metallib'],120)]
 def test_exact_runtime_and_one_repair(self):
  self.runmock('runtime',[self.inv([ROW])])
  for before in ([],[{**ROW,'isAvailable':False}]):
   self.runmock('runtime',[self.inv(before),self.good(RT.INSTALL,540),self.inv([ROW])])
   self.runmock('runtime',[self.inv(before),self.good(RT.INSTALL,540),self.inv(before)],True)
 def test_runtime_negatives(self):
  for rows in ([{**ROW,'buildversion':'other'}],[{**ROW,'version':'27.2'}],[{**ROW,'isAvailable':1}],[ROW,ROW],[{'identifier':RT.RT,'version':'27.3','isAvailable':False}]):
   self.runmock('runtime',[self.inv(rows)],True)
  self.runmock('runtime',[(RT.LIST,45,(0,'{"runtimes":[],"runtimes":[]}',''))],True)
  self.runmock('runtime',[self.inv([]),(RT.INSTALL,540,(1,'','failed'))],True)
 def test_ready_and_observed_metal(self):
  self.assertEqual(len(MISSING[2].encode()),124)
  self.runmock('toolchain',self.toolbase()+[(M.PROBE,45,READY)]+self.tooltail())
  self.runmock('toolchain',self.toolbase()+[(M.PROBE,45,MISSING),self.good(M.INSTALL,540),(M.PROBE,45,READY)]+self.tooltail())
 def test_metal_negative_no_retry(self):
  for status in ((1,'',MISSING[2][:-1]),(1,'noise',MISSING[2]),(1,'','error: '+MISSING[2]),(0,'',MISSING[2]),(1,'',MISSING[2]+'unknown\n')):
   self.runmock('toolchain',self.toolbase()+[(M.PROBE,45,status)],True)
  self.runmock('toolchain',self.toolbase()+[(M.PROBE,45,MISSING),(M.INSTALL,540,(1,'','failed'))],True)
  self.runmock('toolchain',self.toolbase()+[(M.PROBE,45,MISSING),self.good(M.INSTALL,540),(M.PROBE,45,MISSING)],True)
if __name__=='__main__':unittest.main()
