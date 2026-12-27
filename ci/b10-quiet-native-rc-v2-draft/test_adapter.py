import copy,io,json,sys,types,unittest,subprocess as sp
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import adapter as a
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.i,cls.d,cls.rt,cls.pure=a.load(REPO);cls.mods=cls.i.modules(REPO)
  old={n:sys.modules.get(n) for n in ('invoke','diagnostic')};argv=list(sys.argv)
  sys.modules.update(invoke=cls.i,diagnostic=cls.d)
  try:
   sys.argv=['test_invoke.py',str(REPO)];p=REPO/a.OLD/'test_invoke.py';raw=p.read_bytes()
   cls.i.need(cls.i.sha(raw)=='3960cad4bbe0d841041251d7acef84311603cd9e2ddfdf5c013d300dc378b7ec','exact old synthetic fixture')
   m=types.ModuleType('old_b10_test');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);m.Tests.setUpClass();cls.old=m.Tests()
  finally:
   sys.argv[:]=argv
   for k,v in old.items():
    if v is None:sys.modules.pop(k,None)
    else:sys.modules[k]=v
 def ready(self):
  return {'runtimes':[dict(identifier=self.rt.RT,version='27.3',buildversion='24C64',isAvailable=True,supportedDeviceTypes=[dict(identifier=self.pure.MODEL_TYPE)])]}
 def commands(self,r,missing=False):
  def row(label,argv,out=''):return dict(phase='runtime',label=label,argv=argv,code=0,stdout=out,stderr='')
  if missing:
   r['setupCommands'] += [row('runtimes',self.rt.LIST,json.dumps({'runtimes':[]})),row('runtime-install',self.rt.INSTALL),row('runtimes-post-install',self.rt.LIST,json.dumps(self.ready()))]
  else:r['setupCommands'].append(row('runtimes',self.rt.LIST,json.dumps(self.ready())))
  r['runtimeReport']=dict(runtimeInitialStatus='missing' if missing else 'ready',runtimePostStatus='ready' if missing else 'not-needed',runtimeInstallAttempted=missing,runtimeReady=True,runtimeModelSupported=True)
 def report(self,missing=False):
  r=self.old.report(missing);self.commands(r,missing)
  if missing:r['setupCommands'][3]['stderr']='error: error: '+self.mods[4].MISSING+'\n'
  return r
 def test_native_receipt_preserved(self):
  for missing in (False,True):
   r=self.report(missing);self.d.verify_setup(r,self.mods);result=self.d.replay(REPO,self.old.content(r))
   self.assertEqual(result['classification'],'phone-cover-00-01-policy-observed-cleanup-confirmed');self.assertFalse(result['opticalEvidence'])
 def test_receiver_negatives(self):
  for kind in ('unavailable','wrong-build','dup','unsupported','unknown','extra-install','wrong-post','false-claim','metal-unknown','native-incomplete'):
   r=self.report(True);rows=[x for x in r['setupCommands'] if x['phase']=='runtime']
   if kind in ('unavailable','wrong-build','dup','unsupported','unknown'):
    data=self.ready();item=data['runtimes'][0]
    if kind=='unavailable':item['isAvailable']=False
    elif kind=='wrong-build':item['buildversion']='other'
    elif kind=='dup':data['runtimes'].append(copy.deepcopy(item))
    elif kind=='unsupported':item['supportedDeviceTypes']=[]
    elif kind=='unknown':item.pop('version')
    rows[0]['stdout']=json.dumps(data)
   elif kind=='extra-install':r['setupCommands'].append(copy.deepcopy(rows[1]))
   elif kind=='wrong-post':rows[2]['stdout']='{"runtimes":[]}'
   elif kind=='false-claim':r['runtimeReport']['runtimeInstallAttempted']=False
   elif kind=='metal-unknown':r['setupCommands'][3]['stdout']='unexpected'
   elif kind=='native-incomplete':r['native']['diagnosticCompleted']=False
   with self.subTest(kind=kind),self.assertRaises((ValueError,RuntimeError)):self.d.replay(REPO,self.old.content(r))
 def test_actual_adapter_commands_synthetic(self):
  ready=self.ready()
  for mode in ('ready','missing','unavailable','contradiction','failed-install','post-missing'):
   rows=[];seq=[]
   if mode=='ready':seq=[(0,ready)]
   elif mode=='missing':seq=[(0,{'runtimes':[]}),(0,{}),(0,ready)]
   elif mode=='unavailable':
    data=copy.deepcopy(ready);data['runtimes'][0]['isAvailable']=False;seq=[(0,data)]
   elif mode=='contradiction':
    data=copy.deepcopy(ready);data['runtimes'][0]['buildversion']='other';seq=[(0,data)]
   elif mode=='failed-install':seq=[(0,{'runtimes':[]}),(1,{})]
   else:seq=[(0,{'runtimes':[]}),(0,{}),(0,{'runtimes':[]})]
   def fake(args,**kw):
    rows.append((args,kw['timeout']));code,data=seq.pop(0);return sp.CompletedProcess(args,code,json.dumps(data).encode(),b'')
   old=self.i.module
   self.i.module=lambda *args:types.SimpleNamespace(strict_bounded=lambda raw:fake)
   r=self.i.fresh_report();log=io.BytesIO()
   try:
    if mode in ('ready','missing'):self.i.runtime_setup(REPO,r,self.mods,log)
    else:
     with self.assertRaises((ValueError,RuntimeError)):self.i.runtime_setup(REPO,r,self.mods,log)
   finally:self.i.module=old
   self.assertFalse(seq)
   read=(self.rt.LIST,45);install=(self.rt.INSTALL,540)
   expected=[read,install,read] if mode in ('missing','post-missing') else [read,install] if mode=='failed-install' else [read]
   self.assertEqual(rows,expected)
 def test_blocked_receipt_not_promoted(self):
  r=self.i.fresh_report();r.update(blocker='test');self.assertEqual(self.d.replay(REPO,self.old.content(r))['classification'],'blocked-or-incomplete-no-b10-phone-proof')
if __name__=='__main__':unittest.main()
