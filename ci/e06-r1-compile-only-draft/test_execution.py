"""Exact reconstructed E06/R1 source and synthetic compiler/receipt tests; no Xcode."""
import copy,os,plistlib,sys,tempfile,unittest,zipfile,subprocess as sp
from unittest.mock import patch
from pathlib import Path
import scope as s,invoke as i,receipt as q
REPO=Path(sys.argv.pop(1)).resolve();COMMIT=s.git(REPO,'rev-parse','HEAD').decode().strip();RUN='123'
def cmd(label,raw=b'',rc=0,err=b''):return dict(label=label,returnCode=rc,stdout=i.stream(raw),stderr=i.stream(err))
def plist(v):return plistlib.dumps(v,fmt=plistlib.FMT_XML,sort_keys=True)
def complete(m,tools,missing=False):
 v,metal,files,audit=tools;root=Path('/private/synthetic/build-source');derived=root.parent/'derived'
 generated=dict(plists={n:s.payload(plist(audit.EXPECTED[n])) for n in s.GEN},pbx=s.payload(b'INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;\n'))
 lists={}
 for target,names in s.targets(m).items():
  p=f'Build/Intermediates.noindex/DuoReader.build/Debug-iphonesimulator/{target}.build/Objects-normal/arm64/source.SwiftFileList'
  rows=[str(root/n) for n in names]+[str(derived/f'Build/Intermediates.noindex/DuoReader.build/Debug-iphonesimulator/{target}.build/DerivedSources/GeneratedAssetSymbols.swift')]
  raw=('\n'.join(rows)+'\n').encode()
  lists[target]=dict(path=p,raw=s.payload(raw),required=len(names),actualRecords=len(rows),matchingSHA256=[s.sha(raw)])
 bins={}
 for k,(bundle,bid,exe) in s.BUNDLES.items():
  bins[k]=dict(executable=bundle+'/'+exe,info=s.payload(plist(dict(CFBundleIdentifier=bid,CFBundleExecutable=exe))),binarySHA256=s.sha(k.encode()),binaryBytes=123)
 plan=dict(TestConfigurations=[dict(TestTargets=[dict(TestHostPath='__TESTROOT__/Debug-iphonesimulator/DuoReaderUITests-Runner.app',UITargetAppPath='__TESTROOT__/Debug-iphonesimulator/DuoReader.app',TestBundlePath='__TESTHOST__/PlugIns/DuoReaderUITests.xctest')])])
 artifacts=dict(planPath=s.PLAN,plan=s.payload(plist(plan)),binaries=bins)
 record=dict(root=str(root),derived=str(derived),source=s.summary(m),generated=generated,filelists=lists,artifacts=artifacts,metalSHA256='a'*64)
 rows=[]
 for j,n in enumerate(i.PHASES):
  row=dict(phase=n,start=2*j,end=2*j+1,status='ok',commands=[])
  if n=='toolchain':row['commands']=[cmd('xcode',(v.XCODE+'\n').encode()),cmd('developer-realpath',(v.DEVELOPER_RC+'\n').encode()),cmd('sdk-path',(v.DEVELOPER_RC+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk\n').encode()),cmd('sdk-version',b'27.3\n'),cmd('swift-version',b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n')]
  if n=='source':row['commands']=[cmd('prepare',s.canon(record['source'])+b'\n')]
  if n=='metal':
   ready=b'Apple metal version 1.0 synthetic\n'
   row['commands']=([cmd('metal-probe',rc=1,err=metal.MISSING.encode()),cmd('metal-install'),cmd('metal-post-install',ready)] if missing else [cmd('metal-probe',ready)])+[cmd('metal-compile'),cmd('metal-link')]
   row['metalSHA256']=record['metalSHA256']
  if n=='generator':row.update(commands=[cmd('fetch'),cmd('unzip'),cmd('version',b'Version: 2.46.0\n'),cmd('generate')],generatedSHA256=s.sha(s.canon(generated)))
  if n=='build':row['commands']=[cmd('build')]
  if n=='audit':row.update(commands=[cmd('arch-'+k,b'arm64\n') for k in ('app','share','runner','xctest')],auditSHA256=s.sha(s.canon(record)))
  rows.append(row)
 return dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='complete',phaseLedger=rows,result=dict(scope=i.SCOPE,actualAppCompile=True,actualNativeTest=False,actualLayoutObservation=False,**record))
def resign_audit(r):r['phaseLedger'][5]['auditSHA256']=s.sha(s.canon({k:v for k,v in r['result'].items() if k not in ('scope','actualAppCompile','actualNativeTest','actualLayoutObservation')}))
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.tools=s.inputs(REPO);cls.m=s.expected_map(REPO)
 def parse(self,*args):
  # Only synthetic protocol replay uses the already independently rebuilt exact map.
  with patch.object(s,'expected_map',return_value=self.m):return q.parse(*args)
 def test_exact_source_and_compile_only(self):
  with tempfile.TemporaryDirectory() as t:
   out=Path(t).resolve()/'source'
   raw=s.sp.check_output([sys.executable,'-I','-B',str(Path(s.__file__).resolve()),'--repo',str(REPO),'--out',str(out)],timeout=180)
   self.assertEqual(raw,s.canon(s.summary(self.m))+b'\n');s.source_guard(out,self.m)
   self.assertEqual(len(self.m),133);self.assertEqual(s.sha(s.canon(self.m)),s.FULL)
   self.assertEqual(s.summary(self.m)['baseE06MapSHA256'],s.BASE37)
   self.assertEqual({n:s.sha((out/n).read_bytes()) for n in s.POST},s.POST)
   self.assertEqual({n:len(xs) for n,xs in s.targets(self.m).items()},{'DuoReader':84,'BookShare':2,'DuoReaderUITests':16})
   args=i.build_args(Path(t)/'derived');self.assertEqual(args[1],'build-for-testing')
   self.assertNotIn('test-without-building',' '.join(args));self.assertNotIn('simctl',' '.join(args))
   (out/'DuoReader/E06R1LayoutProbe.swift').write_text('bad')
   with self.assertRaises(ValueError):s.source_guard(out,self.m)
 def test_actual_synthetic_filelist_complete(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve()/'build-source';derived=root.parent/'derived';root.mkdir();derived.mkdir()
   r=complete(self.m,self.tools)
   originals={}
   for target,row in r['result']['filelists'].items():
    p=derived/row['path'];p.parent.mkdir(parents=True)
    raw=s.unpayload(row['raw']).replace(b'/private/synthetic/',(str(root.parent)+'/').encode());p.write_bytes(raw);originals[target]=(p,raw)
   out=s.filelists(root,derived,self.m,self.tools[2])
   self.assertEqual({k:v['required'] for k,v in out.items()},{'DuoReader':84,'BookShare':2,'DuoReaderUITests':16})
   p,raw=originals['DuoReader'];missing=raw.replace(os.fsencode(str(root/'DuoReader/E06R1LayoutProbe.swift'))+b'\n',b'')
   p.write_bytes(missing);(p.parent/'other.SwiftFileList').write_bytes(os.fsencode(str(root/'DuoReader/E06R1LayoutProbe.swift'))+b'\n')
   with self.assertRaises(ValueError):s.filelists(root,derived,self.m,self.tools[2])
   p.write_bytes(raw.replace(b'E06R1LayoutProbe.swift',b'E06R1LayoutProbe.swift.disabled'))
   with self.assertRaises(ValueError):s.filelists(root,derived,self.m,self.tools[2])
 def test_complete_and_negative_receipts(self):
  for missing in (False,True):
   r=complete(self.m,self.tools,missing);self.assertTrue(self.parse(s.canon(r),RUN,COMMIT,REPO,'complete')['complete'])
   self.assertFalse(self.parse(s.canon(r),RUN,COMMIT,REPO,'complete')['actualLayoutObservation'])
  for what in ('source','metal','sdk','build','list','wrong-target','xctest','bundle','arch','generated','native','layout','status'):
   r=complete(self.m,self.tools)
   if what=='source':r['phaseLedger'][1]['commands'][0]=cmd('prepare',b'{}\n')
   if what=='metal':r['phaseLedger'][2]['commands'][0]=cmd('metal-probe',b'unknown\n')
   if what=='sdk':r['phaseLedger'][0]['commands'][2]=cmd('sdk-path',b'/tmp/SDK\n')
   if what=='build':r['phaseLedger'][4]['commands'][0]=cmd('build',rc=65)
   if what in ('list','wrong-target','xctest'):
    target='DuoReaderUITests' if what=='xctest' else 'DuoReader';row=r['result']['filelists'][target];raw=s.unpayload(row['raw'])
    if what=='list':raw=raw.replace(b'E06R1LayoutProbe.swift',b'E06R1LayoutProbe.swift.disabled')
    if what=='wrong-target':raw+=b'/private/synthetic/build-source/DuoReaderUITests/ShelfAtlasTests.swift\n';row['actualRecords']+=1
    if what=='xctest':raw=raw.replace(b'ShelfAtlasTests.swift',b'ShelfAtlasTests.swift.disabled')
    row['raw']=s.payload(raw);row['matchingSHA256']=[s.sha(raw)];resign_audit(r)
   if what=='bundle':
    row=r['result']['artifacts']['binaries']['share'];row['info']=s.payload(plist({'CFBundleIdentifier':'wrong','CFBundleExecutable':'BookShare'}));resign_audit(r)
   if what=='arch':r['phaseLedger'][5]['commands'][2]=cmd('arch-runner',b'x86_64\n')
   if what=='generated':r['result']['generated']['plists']['Config/Reader.plist']=s.payload(plist({}));resign_audit(r)
   if what=='native':r['result']['actualNativeTest']=True
   if what=='layout':r['result']['actualLayoutObservation']=True
   if what=='status':r['status']='blocked'
   with self.subTest(what=what),self.assertRaises(ValueError):self.parse(s.canon(r),RUN,COMMIT,REPO,'complete')
 def test_exact_actual_repeated_metal_prefix_only(self):
  # Both sender and receiver obtain the same exact V5 adapter; the old V4
  # classification of the actually observed literal was unknown.
  _,metal,_,_=self.tools
  old=s.module(s.exact(REPO,s.METAL,s.METAL_SHA),REPO/s.METAL,'old_v4_for_negative')
  observed="error: error: cannot execute tool 'metal' due to missing Metal Toolchain; use: xcodebuild -downloadComponent MetalToolchain\n"
  self.assertEqual(len(observed.encode()),124)
  self.assertEqual(old.metal_status(1,'',observed),'unknown')
  self.assertEqual(metal.metal_status(1,'',observed),'missing')
  self.assertEqual(metal.PROBE,old.PROBE);self.assertEqual(metal.INSTALL,old.INSTALL)
  self.assertEqual(metal.PROBE_TIMEOUT,45);self.assertEqual(metal.INSTALL_TIMEOUT,540)
  r=complete(self.m,self.tools,True)
  r['phaseLedger'][2]['commands'][0]=cmd('metal-probe',rc=1,err=observed.encode())
  self.assertTrue(self.parse(s.canon(r),RUN,COMMIT,REPO,'complete')['complete'])
  for code,out,err in ((0,'',observed),(1,'unexpected',observed),(1,'',observed.rstrip('\n')),(1,'',observed+'extra\n'),(1,'','error: '+observed),(1,observed,'') ):
   with self.subTest(code=code,out=out,err=err):
    self.assertEqual(metal.metal_status(code,out,err),'unknown')
    bad=copy.deepcopy(r);bad['phaseLedger'][2]['commands'][0]=cmd('metal-probe',out.encode(),rc=code,err=err.encode())
    with self.assertRaises(ValueError):self.parse(s.canon(bad),RUN,COMMIT,REPO,'complete')
  for what in ('failed-install','unknown-postprobe','duplicate-install','old-schema'):
   bad=copy.deepcopy(r);rows=bad['phaseLedger'][2]['commands']
   if what=='failed-install':rows[1]=cmd('metal-install',rc=1)
   elif what=='unknown-postprobe':rows[2]=cmd('metal-post-install',rc=1,err=observed.encode())
   elif what=='duplicate-install':rows[2]=cmd('metal-install')
   else:bad['schema']='F02-F03-MINIMAL-APP-COMPILE-2'
   with self.subTest(what=what),self.assertRaises(ValueError):self.parse(s.canon(bad),RUN,COMMIT,REPO,'complete')
  blocked=copy.deepcopy(r);blocked.pop('result');blocked['status']='blocked';blocked['blocker']='ValueError';blocked['phaseLedger']=blocked['phaseLedger'][:3]
  metalphase=blocked['phaseLedger'][-1];metalphase.pop('metalSHA256');metalphase.update(status='error',error={'type':'ValueError','detail':'synthetic actual failure prefix'},commands=[cmd('metal-probe',rc=1,err=observed.encode()),cmd('metal-install',rc=1)])
  self.assertFalse(self.parse(s.canon(blocked),RUN,COMMIT,REPO,'blocked')['complete'])
  # V1 report remains distinct even under a newer source checkout.
  blocked['schema']='F02-F03-MINIMAL-APP-COMPILE-2'
  with self.assertRaises(ValueError):self.parse(s.canon(blocked),RUN,COMMIT,REPO,'blocked')
 def test_blocked_build_no_result_and_zip_shape(self):
  r=complete(self.m,self.tools);r.pop('result');r['status']='blocked';r['blocker']='ValueError';r['phaseLedger']=r['phaseLedger'][:5]
  r['phaseLedger'][-1].update(status='error',error={'type':'ValueError','detail':'synthetic build fail'},commands=[cmd('build',rc=65,err=b'synthetic compiler error')])
  self.assertEqual(self.parse(s.canon(r),RUN,COMMIT,REPO,'blocked')['lastPhase'],'build')
  r['result']={'actualAppCompile':True}
  with self.assertRaises(ValueError):self.parse(s.canon(r),RUN,COMMIT,REPO,'blocked')
  fallback=dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='blocked',phaseLedger=[],blocker='UnexpectedInvocationExit')
  self.assertFalse(self.parse(s.canon(fallback),RUN,COMMIT,REPO,'blocked')['complete'])
  m=q.receiver(REPO);payload=m.AGE_HEADER+b'synthetic-only'
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'one.zip'
   with zipfile.ZipFile(p,'w') as z:z.writestr('diagnostics.age',payload)
   with tempfile.TemporaryFile() as f:m.zip_cipher(p,s.sha(p.read_bytes()),s.sha(payload),f)
   with zipfile.ZipFile(p,'a') as z:z.writestr('extra',b'forbidden')
   with tempfile.TemporaryFile() as f,self.assertRaises(ValueError):m.zip_cipher(p,s.sha(p.read_bytes()),s.sha(payload),f)
 @unittest.skipUnless(os.environ.get('E06_TEST_AGE') and os.environ.get('E06_TEST_AGE_KEYGEN'),'optional ephemeral age binaries not supplied')
 def test_ephemeral_age_complete_and_blocked(self):
  age=os.environ['E06_TEST_AGE'];keygen=os.environ['E06_TEST_AGE_KEYGEN']
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);key=p/'identity'
   sp.run([keygen,'-o',str(key)],check=True,capture_output=True)
   recipient=sp.check_output([keygen,'-y',str(key)],text=True).strip()
   for status in ('complete','blocked'):
    obj=complete(self.m,self.tools) if status=='complete' else dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='blocked',phaseLedger=[],blocker='UnexpectedInvocationExit')
    payload=sp.check_output([age,'--encrypt','--recipient',recipient],input=s.canon(obj))
    z=p/(status+'.zip')
    with zipfile.ZipFile(z,'w') as f:f.writestr('diagnostics.age',payload)
    with patch.object(s,'expected_map',return_value=self.m):
     result=q.verify(z,s.sha(z.read_bytes()),s.sha(payload),RUN,COMMIT,REPO,key,age,status)
     self.assertEqual(result['complete'],status=='complete')
     self.assertFalse(result['actualLayoutObservation'])
     with self.assertRaises(ValueError):q.verify(z,s.sha(z.read_bytes()),'0'*64,RUN,COMMIT,REPO,key,age,status)
if __name__=='__main__':unittest.main()
