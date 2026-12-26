"""Exact actual host state and synthetic 13-checkpoint ACK/replay regression."""
import sys,json,types,unittest,tempfile,shutil,subprocess as sp,os,io
from pathlib import Path
import version as v
REPO=Path(sys.argv.pop(1)).resolve()
OLD_FIX='ci/knowledge-two-files-state-evidence-draft/test_state_evidence.py'
OLD_FIX_SHA='0d452cfcafe592deff8a0cb5dcff26a2dedf823d3a981a486346afa9d1b494ac'
def old():
 rev=v.old_receipt(REPO).modules(REPO,v.git(REPO,'rev-parse','HEAD').decode().strip())
 return rev,rev.bound(REPO)
def fixture(state,compile_host,comp):
 p=REPO/OLD_FIX;raw=p.read_bytes();assert v.sha(raw)==OLD_FIX_SHA
 text=raw.decode();intro=text.index('REPO=Path(sys.argv.pop(1)).resolve()');end=text.index('\nclass Offline(',intro)
 text=text[:intro]+text[end:];text=text.replace('import compose\nimport state_evidence as e\n','')
 text=text[:text.index('    def test_actual_local_ack_and_full_replay_synthetic_only(self):')]
 ns=dict(__name__='k2_prefix_synthetic_fixture',REPO=REPO,compose=types.SimpleNamespace(compile_evidence_host=compile_host),e=state)
 exec(compile(text,str(p),'exec'),ns)
 f=ns['Offline']();f.setUp();return f
def mutation(meta):
 first=meta['callbacks'][0];new=(first['time']+meta['since'])/2
 assert meta['since']<=new<first['time'];first['time']=new
class Test(unittest.TestCase):
 def test_exact_old_counterexample_and_new_live_rejection(self):
  rev,(state,comp,life)=old()
  for corrected in (False,True):
   if corrected:_,_,_,_,factory=v.bound(REPO);s=factory(REPO).State(REPO)
   else:s=comp.compile_evidence_host(REPO).State(REPO)
   def rows(plan,times):return [dict(bundle=b,event=e,file=f,digest=h,time=t) for (b,e,f,h),t in zip(plan,times)]
   a=rows(s.callback_plan('txt-export-confirmed'),[10,12]);p,r=s.validate('txt-export-confirmed',a,None,1,20)
   if corrected:s.commit('txt-export-confirmed',None,p,r,20,callbacks=a)
   else:s.commit('txt-export-confirmed',None,p,r,20)
   b=rows(s.callback_plan('epub-export-confirmed'),[11,12,22,23])
   if corrected:
    with self.assertRaisesRegex(ValueError,'previous ACKed callback rows changed'):s.validate('epub-export-confirmed',b,None,1,30)
   else:self.assertEqual(len(s.validate('epub-export-confirmed',b,None,1,30)[0]),4)
 def test_actual_local_ack_and_replayed_all_13(self):
  _,state,comp,life,host=v.bound(REPO);f=fixture(state,host,comp);self.addCleanup(f.doCleanups);f.full();r=f.replay()
  self.assertEqual((r['checkpoints'],r['stateSnapshots'],r['callbackEvents'],r['visual']),(13,7,6,'not-evaluated'))
  self.assertEqual(json.loads((f.out/'state-evidence/integration.json').read_bytes())['schema'],'K2-STATE-3')
  self.assertTrue(callable(v.compile_lifecycle(REPO).diagnostic))
  f.mutate_meta('epub-export-confirmed',mutation)
  with self.assertRaisesRegex(ValueError,'previous ACKed callback rows changed'):f.replay()
 def test_old_replay_accepts_same_rehashed_prefix_counterexample(self):
  rev,(state,comp,life)=old();f=fixture(state,comp.compile_evidence_host,comp);self.addCleanup(f.doCleanups);f.full();f.mutate_meta('epub-export-confirmed',mutation)
  self.assertEqual(f.replay()['checkpoints'],13)
 def test_live_changed_prefix_never_ACKs(self):
  _,state,comp,life,host=v.bound(REPO);f=fixture(state,host,comp);self.addCleanup(f.doCleanups);f.checkpoint(state.STAGES[0])
  first=f.callbacks[0];first['time']=(first['time']+f.native.since)/2
  with self.assertRaisesRegex(ValueError,'previous ACKed callback rows changed'):f.checkpoint(state.STAGES[1])
  self.assertFalse((f.folder/(state.STAGES[1]+'.ack')).exists())
 def test_old_state_identity_rejected(self):
  _,state,comp,life,host=v.bound(REPO);f=fixture(state,host,comp);self.addCleanup(f.doCleanups);f.full()
  (f.out/'state-evidence/integration.json').write_bytes(state.canonical(dict(state.integration_identity(),schema='K2-STATE-2')))
  with self.assertRaisesRegex(ValueError,'wrong exact diagnostic integration identity'):f.replay()
 def test_distinct_v2_transport_replays_and_v1_rejects(self):
  import receipt_v2 as adapter
  path=REPO/'ci/knowledge-two-files-structural-receipt-draft/test_receipt.py';text=path.read_text()
  with tempfile.TemporaryDirectory() as d:
   root=Path(d).resolve()/'repo'
   sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(root)],check=True)
   def git(*a):return v.git(root,*a).decode().strip()
   git('checkout','-q','--detach',v.git(REPO,'rev-parse','HEAD').decode().strip())
   folder=root/v.DIR;folder.mkdir(parents=True,exist_ok=True)
   for n in ('version.py','receipt_v2.py'):shutil.copyfile(Path(__file__).with_name(n),folder/n)
   git('add','--',v.DIR);git('-c','user.name=Offline K2','-c','user.email=offline@example.invalid','commit','-qm','offline K2 v2 source only')
   commit=git('rev-parse','HEAD');r,_=adapter.load(root,commit)
   text=text.replace('import receipt as r\n','')
   line="REPO=Path.cwd().resolve();RUN='987654321';COMMIT=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()"
   self.assertEqual(text.count(line),1);text=text.replace(line,'')
   ns=dict(__name__='k2_prefix_transport_synthetic',REPO=root,RUN='987654321',COMMIT=commit,r=r)
   exec(compile(text,str(path),'exec'),ns)
   case=ns['Receipt']('test_exact_private_round_trip_and_negative_transport')
   try:
    case.test_exact_private_round_trip_and_negative_transport()
    out,udid=case.fixture();stream=io.BytesIO();m=adapter.pack(root,out,stream,run=ns['RUN'],commit=commit,udid=udid)
    self.assertEqual(m['version'],'K2-STRUCTURAL-2');self.assertEqual(m['visualReview'],'not-evaluated')
    with tempfile.TemporaryDirectory() as x:
     fresh=Path(x).resolve()
     with self.assertRaisesRegex(ValueError,'manifest identity'):v.old_receipt(root).receive(root,io.BytesIO(stream.getvalue()),fresh,run=ns['RUN'],commit=commit,udid=udid)
   finally:case.doCleanups()
if __name__=='__main__':unittest.main()
