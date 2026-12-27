"""Synthetic disposable paths and exact source tests only; no real Mac/app/UI/ACK claims."""
import json,os,plistlib,sys,tempfile,time,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from owned_fs import Tree,need
import native as n,transaction as t,prepare_probe as probe
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.c=t.contract(REPO)
 def test_owned_path_and_transaction(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp).resolve();(root/'col').mkdir();a=root/'col'/'A';a.write_bytes(b'old')
   tree=Tree(root)
   try:
    tree.replace(('col','A'),b'old',b'new',lambda:None);self.assertEqual(a.read_bytes(),b'new')
    with self.assertRaises(ValueError):tree.replace(('col','A'),b'old',b'new',lambda:None)
    tree.replace(('col','A'),b'new',b'old',lambda:None)
    # Same-directory private ACK staging guard receives only its own temp leaf.
    observed=[]
    def guard(leaf):observed.append(leaf);self.assertEqual(tree.names(('col',)),{'A',leaf})
    tree.exclusive(('col','ACK'),b'nonce',36,guard_with_temp=guard)
    self.assertEqual((root/'col'/'ACK').read_bytes(),b'nonce');self.assertEqual(len(observed),1)
    with self.assertRaises(FileExistsError):tree.exclusive(('col','ACK'),b'other',36)
    tree.remove_exact(('col','ACK'),b'nonce',lambda:None)
    outside=root/'outside';outside.write_bytes(b'untouched')
    (root/'col'/'link').symlink_to(outside)
    with self.assertRaises(OSError):tree.read(('col','link'),20)
    os.link(outside,root/'col'/'hard')
    with self.assertRaises(ValueError):tree.read(('col','hard'),20)
    (root/'dirlink').symlink_to(root/'col',target_is_directory=True)
    with self.assertRaises(OSError):tree.read(('dirlink','A'),10)
    self.assertEqual(outside.read_bytes(),b'untouched')
    # Swap ancestor inside guard: old fd remains confined and fails rather than
    # writing a replacement into the moved/new directory.
    def swap():
     (root/'col').rename(root/'old-col');(root/'col').mkdir();(root/'col'/'A').write_bytes(b'bad')
    with self.assertRaises(ValueError):tree.replace(('col','A'),b'old',b'new',swap)
    self.assertEqual((root/'old-col'/'A').read_bytes(),b'old');self.assertEqual((root/'col'/'A').read_bytes(),b'bad')
   finally:tree.close()
 def test_exact_proc_redaction_and_lease(self):
  self.assertTrue(callable(n.bounded_collector().bounded_run));raw=probe.prepare(REPO);self.assertIn(b'/DuoReader.app/DuoReader',raw);self.assertNotIn(b'/DuoBootCapabilityProbe.app',raw);self.assertIn(b'identity-mismatch-redacted',raw)
  self.assertIn(b'proc_pidpath',raw);self.assertIn(b'PROC_PIDTASKALLINFO',raw);self.assertEqual(raw.count(b'/DuoReader.app/DuoReader'),1)
  pid=42;now=time.time();good=dict(pid=pid,status='matched',pathBracketMatched=True,effectiveUIDMatchesHost=True,startSec=int(now)-1,startUsec=1,bsdStatus=2,processState='non-zombie',userCPU=1,systemCPU=1)
  self.assertEqual(n.proc_result(json.dumps(good),pid,now-3,now),(pid,good['startSec'],1))
  for change in ({'pid':43},{'status':'identity-mismatch-redacted'},{'processState':'unknown'},{'startSec':int(now)-20},{'effectiveUIDMatchesHost':False}):
   with self.assertRaises(ValueError):n.proc_result(json.dumps({**good,**change}),pid,now-3,now)
  u=str(uuid.uuid4()).upper();name='DuoF04Late-'+str(uuid.uuid4());row=dict(name=name,udid=u,deviceTypeIdentifier=n.TYPE,state='Booted')
  self.assertEqual(n.row([(n.RUNTIME,row)],name,u),row)
  for rows in [[(n.RUNTIME,{**row,'name':'other'})],[(n.RUNTIME,row),(n.RUNTIME,row)],[(n.RUNTIME,{**row,'udid':str(uuid.uuid4()).upper()})],[('wrong',row)]]:
   with self.assertRaises(ValueError):n.row(rows,name,u)
 def fixture(self,root):
  c=self.c;data=root/'data';runner=root/'runner'
  col=data.joinpath(*t.COLLECTION);col.mkdir(parents=True);prefs=data.joinpath(*t.PREFS);prefs.parent.mkdir(parents=True)
  catalog=[];rec={}
  for k,(_,title,text),raw,anchor in zip(c.KEYS,c.ROWS,c.RAW,(0,1,0)):
   catalog.append(dict(id=k[6:],file=k[6:]+'.txt',title=title,source=None));(col/(k[6:]+'.txt')).write_bytes(raw)
   lines=text.splitlines();rev='import-1:'+k[6:]
   rec[k]=json.dumps(dict(paragraphCount=len(lines),page=anchor,visited=[anchor],extracts=[dict(index=i,text=line,capturedRevision=rev,dwellRevision=rev) for i,line in enumerate(lines)])).encode();rec[k+'.paragraph']=anchor
  (col/'index.json').write_bytes(json.dumps(dict(volumes=catalog,removed=[])).encode());prefs.write_bytes(plistlib.dumps(rec))
  (data/'Documents').mkdir();(runner/'Documents').mkdir(parents=True)
  return Tree(data),Tree(runner)
 def test_snapshot_and_exact_rollback(self):
  c=self.c
  with tempfile.TemporaryDirectory() as tmp:
   tree,runner=self.fixture(Path(tmp).resolve())
   try:
    base=t.snapshot(tree,c);a=t.COLLECTION+(c.KEYS[0][6:]+'.txt',);tree.replace(a,c.RAW[0],c.CHANGED,lambda:None)
    changed=t.snapshot(tree,c);t.compare(base,changed,c,True)
    with self.assertRaises(ValueError):t.compare(base,changed,c,False)
    class SyntheticOwned:
     data=tree
     def cleanup_binding(self,deadline):self.data.verify();need(time.monotonic()<deadline,'expired')
    x=t.Transaction.__new__(t.Transaction);x.native=SyntheticOwned();x.c=c;x.tamper_attempted=True;x.restored=False
    x.rollback(time.monotonic()+5);self.assertTrue(x.restored);t.compare(base,t.snapshot(tree,c),c,False)
    tree.replace(a,c.RAW[0],b'x'*len(c.RAW[0]),lambda:None)
    with self.assertRaises(ValueError):x.rollback(time.monotonic()+5)
    self.assertEqual(tree.read(a,256)[0],b'x'*len(c.RAW[0]))
   finally:tree.close();runner.close()
 def test_runner_prefix_and_real_deadline_shape(self):
  c=self.c
  with tempfile.TemporaryDirectory() as tmp:
   data,tree=self.fixture(Path(tmp).resolve())
   try:
    token=str(uuid.uuid4()).upper();path=tree.path/'Documents'/('f04-late-runner-'+token);path.mkdir();prior={};started=time.time()-1
    def req(stage,nonce):return t.canonical(dict(schema=c.SCHEMA,token=token,stage=stage,nonce=nonce))
    for stage in t.STAGES[:10]:
     nonce=str(uuid.uuid4()).upper();raw=req(stage,nonce);(path/(stage+'.request')).write_bytes(raw);(path/(stage+'.ack')).write_bytes(nonce.encode());prior[stage]=(raw,nonce.encode())
    r=t.Runner(tree,token,prior,c,started);stage=t.STAGES[10];q=path/(stage+'.request');q.write_bytes(req(stage,str(uuid.uuid4()).upper()));actual=r.inspect(stage);self.assertIsNotNone(actual)
    # Stale, duplicate, wrong-prefix request, wrong stage, pre-existing ACK.
    q.write_bytes(req(stage,prior[t.STAGES[0]][1].decode()))
    with self.assertRaises(ValueError):r.inspect(stage)
    q.write_bytes(req(stage,str(uuid.uuid4()).upper()));os.utime(q,(started-10,started-10))
    with self.assertRaises(ValueError):r.inspect(stage)
    q.write_bytes(req(stage,str(uuid.uuid4()).upper()));(path/(stage+'.ack')).touch()
    with self.assertRaises(ValueError):r.inspect(stage)
    with self.assertRaises(ValueError):t.Transaction.local(time.time()-55,time.monotonic()+100,50)
    self.assertLessEqual(t.Transaction.local(time.time(),time.monotonic()+1,50),time.monotonic()+1)
   finally:data.close();tree.close()
 def test_disposable_orchestration_and_failure_rollback(self):
  # Explicitly synthetic host process and runner messages, no App/receipt.
  # Exercise real transaction methods over isolated temporary filesystem;
  # no simulated UI is claimed and no native constructor or command is called.
  c=self.c
  for fail in (False,True):
   with self.subTest(fail=fail),tempfile.TemporaryDirectory() as tmp:
    data,runner=self.fixture(Path(tmp).resolve())
    try:
     token=str(uuid.uuid4()).upper();path=runner.path/'Documents'/('f04-late-runner-'+token);path.mkdir();prior={};started=time.time()-1
     def req(stage,nonce):return t.canonical(dict(schema=c.SCHEMA,token=token,stage=stage,nonce=nonce))
     for stage in t.STAGES[:10]:
      nonce=str(uuid.uuid4()).upper();raw=req(stage,nonce)
      (path/(stage+'.request')).write_bytes(raw);(path/(stage+'.ack')).write_bytes(nonce.encode());prior[stage]=(raw,nonce.encode())
     a=t.COLLECTION+(c.KEYS[0][6:]+'.txt',)
     class SyntheticProcess:
      def poll(self):return None
     class SyntheticOwned:
      def __init__(self):self.data=data;self.runner=runner;self.since=started;self.samples=0
      def bindings(self,end):self.data.verify();self.runner.verify();need(time.monotonic()<end,'expired')
      def cleanup_binding(self,end):self.data.verify();need(time.monotonic()<end,'expired')
      def observe(self,pid,end):
       need(pid==123,'wrong synthetic probe PID');self.samples+=1
       if fail and self.samples==4:
        need(data.read(a,256)[0]==c.CHANGED,'must have changed before deliberate live-process rejection')
        raise ValueError('synthetic PID identity lost after mutation')
       return (pid,1,2)
     x=t.Transaction.__new__(t.Transaction);x.native=SyntheticOwned();x.test=SyntheticProcess();x.deadline=time.monotonic()+30;x.c=c;x.token=token
     x.runner=t.Runner(runner,token,prior,c,started);x.control=('Documents','f04-late-'+token);x.base=None;x.process=None;x.arm_epoch=None;x.tamper_attempted=False;x.restored=False;x.events=[]
     def wait(stage):
      # Only synthetic fixture input. Actual implementation uses real wait().
      if stage=='late-only-BC':
       self.assertEqual(data.read(a,256)[0],c.CHANGED)
       self.assertEqual(c.parse(data.read(x.control+('ack.json',),1024)[0])['changedSHA256'],c.sha(c.CHANGED))
      if stage=='restored-both':self.assertEqual(data.read(a,256)[0],c.RAW[0]);self.assertNotIn('arm',data.names(x.control))
      (path/(stage+'.request')).write_bytes(req(stage,str(uuid.uuid4()).upper()))
      r=x.runner.inspect(stage);return r,x.local(r[3],x.deadline,65)
     x.wait=wait;real_ack=x.ack_runner
     def after_ack(stage,r,end,state):
      real_ack(stage,r,end,state)
      if stage=='arm-late-list':
       body=dict(schema=c.SCHEMA,nonce=token,stage=c.STAGE,pid=123,keys=list(c.KEYS),recordsSHA256=[c.sha(state['records'][k]) for k in c.KEYS],originalSHA256=c.sha(c.RAW[0]),changedSHA256=c.sha(c.CHANGED),bytes=len(c.RAW[0]))
       (data.path.joinpath(*x.control)/'request.json').write_bytes(t.canonical(body))
     x.ack_runner=after_ack
     if fail:
      with self.assertRaisesRegex(ValueError,'synthetic PID identity lost'):x.run()
      self.assertNotIn('ack.json',data.names(x.control));self.assertTrue(x.restored)
     else:
      result=x.run();self.assertFalse(result['actualNativeTest']);self.assertFalse(result['actualUIAcceptance'])
      self.assertEqual([row['stage'] for row in x.events],['healthy-baseline','arm-late-list','app-late-ack','late-only-BC','restore-A','restored-both'])
     self.assertEqual(data.read(a,256)[0],c.RAW[0])
    finally:data.close();runner.close()
if __name__=='__main__':unittest.main()
