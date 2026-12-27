"""Exact V1 regression projection plus V2 only missing-runtime/replay negatives."""
import ast,copy,io,json,os,tempfile,unittest
from pathlib import Path
import diagnostic as d
REPO=Path.cwd().resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()
# Reuse all exact V1 synthetic identity/receipt/age cases, only runtime
# fixture gains an explicit supported device list. No native test.
raw=d.v1_provenance(REPO,REF)
oldtest=(REPO/d.V1_FOLDER/'test_capability.py').read_bytes()
d._need(d._sha(oldtest)==d.V1_FILES['test_capability.py'],'exact prior synthetic regression')
text=oldtest.decode();text=d._one(text,"if __name__=='__main__':unittest.main()","")
exec(compile(text,str(REPO/d.V1_FOLDER/'test_capability.py'),'exec'),globals())
OldFake=Fake
class Fake(OldFake):
 def __init__(self,s,out,mode='good',runtime='ready'):
  super().__init__(s,out,mode);self.runtime=runtime
 def command(self,label,argv,timeout):
  if label not in ('runtimes','runtime-install','runtimes-post-install'):return super().command(label,argv,timeout)
  ready=dict(identifier=d.RT,version='27.3',buildversion='24C64',isAvailable=True,supportedDeviceTypes=[dict(identifier=d.MODEL_TYPE,name='iPhone 17')])
  old=dict(identifier='com.apple.CoreSimulator.SimRuntime.iOS-27-2',version='27.2',buildversion='24B22',isAvailable=True)
  rows=[copy.deepcopy(old),copy.deepcopy(ready)]
  mode=self.runtime
  code=0
  if label=='runtime-install':
   assert argv==d.RT_INSTALL and timeout==540
   code=1 if mode=='install-fails' else 0;raw=''
  else:
   assert argv==d.RT_LIST and timeout==45
   if label=='runtimes':
    if mode in ('missing','install-fails','post-missing','post-wrong-build','post-no-model','post-conflict'):rows=[old]
    elif mode=='unavailable':rows[-1]['isAvailable']=False
    elif mode=='conflict':rows=[old,dict(ready,identifier='unknown-27.3')]
    elif mode=='duplicate':rows.append(copy.deepcopy(ready))
    elif mode=='malformed':rows=[dict(identifier=old['identifier'])]
    elif mode=='wrong-build':rows[-1]['buildversion']='wrong'
    elif mode=='no-model':rows[-1]['supportedDeviceTypes']=[]
   else:
    if mode=='post-missing':rows=[old]
    elif mode=='post-wrong-build':rows[-1]['buildversion']='wrong'
    elif mode=='post-no-model':rows[-1]['supportedDeviceTypes']=[]
    elif mode=='post-conflict':rows.append(dict(ready,identifier='unknown-27.3'))
   raw=json.dumps(dict(runtimes=rows))
  r=dict(label=label,argv=list(argv),timeoutSeconds=timeout,status='returned',code=code,stdout=raw,stderr='',jsonState='not-requested',json=None);self.rows.append(r);return r
class RuntimeTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.s=d.source(REPO,REF);cls.r=receipt.configure(REPO,REF)
 def produce(self,tmp,mode):
  out=Path(tmp).resolve()/'citation-proof';out.mkdir(mode=0o700);f=Fake(self.s,out,runtime=mode);r=d.plan(self.s,f,True,out)
  put(out,'checks.json',d.canon(r));put(out,'run.log',b''.join(d.canon(x)+b'\n' for x in f.rows)+d.canon({'phoneCapability':r})+b'\n');put(out,'toolchain.txt',('\n'.join(d.SDK)+'\n').encode());self.r.failure(out,'lifecycle-incomplete',ValueError('synthetic'));return out,r,f
 def test_exact_immutable_v1_capture_identity_cleanup_functions(self):
  after=d.derive(raw);a=ast.parse(raw.decode());b=ast.parse(after)
  def nodes(x):return {n.name:ast.dump(n,include_attributes=False) for n in x.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
  av,bv=nodes(a),nodes(b);self.assertEqual(set(av),set(bv));self.assertEqual({n for n in av if av[n]!=bv[n]},{'source','base','plan'})
  self.assertTrue(d.VERSION.endswith('-2'));self.assertNotEqual(d.KIND,'coredevice-phone-primary-capture-capability-v1')
 def test_runtime_exact_missing_only_and_independent_replay(self):
  for mode in ('ready','missing','install-fails','post-missing','post-wrong-build','post-no-model','post-conflict','unavailable','conflict','duplicate','malformed','wrong-build','no-model'):
   with self.subTest(mode=mode),tempfile.TemporaryDirectory() as t:
    out,r,f=self.produce(t,mode);labels=[x['label'] for x in f.rows];install=mode in ('missing','install-fails','post-missing','post-wrong-build','post-no-model','post-conflict')
    self.assertEqual(labels.count('runtime-install'),int(install));self.assertEqual(labels.count('runtimes-post-install'),int(install and mode!='install-fails'))
    self.assertEqual(r['runtimeInstallAttempted'],install);self.assertEqual(r['runtimeReady'],mode in ('ready','missing'));self.assertEqual(r['deviceCreated'],mode in ('ready','missing'));self.assertEqual(r['recordingAttempted'],mode in ('ready','missing'))
    if mode not in ('ready','missing'):self.assertNotIn('create',labels);self.assertNotIn('capture',labels)
    self.assertFalse(r['capabilityPass']);stream=io.BytesIO();m=self.r.pack(out,stream,'1',REF,reason='lifecycle-incomplete');self.assertEqual(m['version'],'COREDEVICE-PHONE-CAP-2');stream.seek(0);self.assertFalse(self.r.replay(REPO,stream,'1',REF)['capabilityPass'])
 def test_tampered_install_command_replay_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   out,r,f=self.produce(t,'missing');row=next(x for x in f.rows if x['label']=='runtime-install');row['argv'][-1]='27.2'
   put(out,'run.log',b''.join(d.canon(x)+b'\n' for x in f.rows)+d.canon({'phoneCapability':r})+b'\n')
   stream=io.BytesIO();self.r.pack(out,stream,'1',REF,reason='lifecycle-incomplete');stream.seek(0)
   with self.assertRaises(ValueError):self.r.replay(REPO,stream,'1',REF)
if __name__=='__main__':unittest.main()
