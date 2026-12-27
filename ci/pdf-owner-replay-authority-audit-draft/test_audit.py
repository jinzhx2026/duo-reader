"""Read-only focused comparison of exact owner replay, V2 admission and old Plan."""
import hashlib,os,signal,subprocess as sp,sys,types,unittest
from pathlib import Path
from unittest.mock import patch
REPO=Path(sys.argv.pop(1)).resolve()
OWNER='394cdcc4c84442476c80679519833bcb170a6ab1';TREE='f06248c03ba5243b54dcba61ebcef7290c18c374'
V2='ce12f81912c90d424b3aafeb327432d38e18fcd9';V2_TREE='f8fff408cf191d05e4f6bdd475d10175afbb331f'
DIR='ci/pdf-owned-cleanup-equivalent-replay-draft'
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=30)
def exact(ref,path,h):
 raw=git('show',ref+':'+path);assert hashlib.sha256(raw).hexdigest()==h;return raw
def module(raw,name,path):
 m=types.ModuleType(name);m.__file__=str(REPO/path);sys.modules[name]=m;exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
assert git('rev-parse',OWNER+'^{tree}').decode().strip()==TREE
assert git('rev-parse',V2+'^{tree}').decode().strip()==V2_TREE
R=exact(OWNER,DIR+'/replay.py','ab784e2a93d12d6837e4221746bf51399cda8352d005ccd7f4dd82ee6ccd3dd7')
T=exact(OWNER,DIR+'/control/deadline.py','128fb86e7a97e3914ec18216e8f2fc1f0ce0055f698126275387e4db1f830939')
S=exact(V2,'ci/pdf-owned-cleanup-synthetic-v2/supervisor.py','75969534020fdd13f44b6e0590724025052de64439c3b62b6c5ea3ab436a05dd')
replay=module(R,'pdf_owner_replay_audit',DIR+'/replay.py');deadline=module(T,'pdf_old_timeline_audit',DIR+'/control/deadline.py');v2=module(S,'pdf_v2_gate_audit','ci/pdf-owned-cleanup-synthetic-v2/supervisor.py')
G=21001;W=21002
class Tests(unittest.TestCase):
 def test_exact_historical_esrch_rejected_not_signal_permission(self):
  # Actual owner source requires both dead workload queries after TERM15.
  self.assertIn(b"state=b'LIVE' if ended is None else b'TERM15'",R)
  self.assertIn(b'os.getpgid(child.pid)==os.getpid()==os.getsid(child.pid)',R)
  self.assertIn(b'os.getpgid(child)==pid and os.getsid(child)==pid',R)
  guardian=types.SimpleNamespace(pid=G)
  with patch.object(replay,'supported',return_value=True),patch.object(replay.os,'waitid',return_value=None),patch.object(replay.os,'getpgid',side_effect=lambda pid:G if pid==G else (_ for _ in ()).throw(ProcessLookupError(3,'exited workload'))),patch.object(replay.os,'getsid',return_value=G),patch.object(replay.os,'killpg') as sig:
   self.assertFalse(replay.owned(guardian,G,W));sig.assert_not_called()
 def test_fresh_live_guardian_gate_only_no_stale_pid_authority(self):
  guard=types.SimpleNamespace(pid=G)
  with patch.object(v2,'supported',return_value=True),patch.object(v2.os,'waitid',return_value=None) as wait,patch.object(v2.os,'getpgid',return_value=G) as pg,patch.object(v2.os,'getsid',return_value=G) as sid,patch.object(v2.os,'killpg') as sig:
   # Illustrates ONLY signal gate after separate pre-TERM membership/status
   # evidence; no inference that historical workload PID is live or owned.
   self.assertTrue(v2.send_owned(guard,G,signal.SIGKILL));sig.assert_called_once_with(G,signal.SIGKILL)
   self.assertEqual(wait.call_args.args[1],G);pg.assert_called_once_with(G);sid.assert_called_once_with(G)
   sig.reset_mock()
   for status,group,session in ((object(),G,G),(None,G+1,G),(None,G,G+1)):
    wait.return_value=status;pg.return_value=group;sid.return_value=session
    self.assertFalse(v2.send_owned(guard,G,signal.SIGKILL))
   wait.side_effect=ChildProcessError(10,'no longer direct');self.assertFalse(v2.send_owned(guard,G,signal.SIGKILL))
   wait.side_effect=None;wait.return_value=None;pg.side_effect=ProcessLookupError(3,'guardian gone')
   self.assertFalse(v2.send_owned(guard,G,signal.SIGKILL))
   self.assertFalse(v2.send_owned(guard,W,signal.SIGKILL));sig.assert_not_called()
 @unittest.skipUnless(v2.supported(),'host lacks exact ownership observation')
 def test_actual_disposable_live_guardian_read_only_no_signal(self):
  with sp.Popen([sys.executable,'-I','-c','import sys;sys.stdin.buffer.read()'],stdin=sp.PIPE,start_new_session=True) as c:
   self.assertTrue(v2.live_owned(c,c.pid));self.assertFalse(v2.live_owned(c,c.pid+1))
   c.communicate(timeout=2);self.assertEqual(c.returncode,0);self.assertFalse(v2.live_owned(c,c.pid))
 def test_original_absolute_reserve_is_not_local_fixture_timer(self):
  tl=deadline.Plan(20,1,1,1,1,1).timeline(100.)
  self.assertEqual((tl.active_end,tl.cleanup_end,tl.seal_end,tl.upload_end),(113.,115.,117.,119.))
  with self.assertRaises(deadline.BudgetError):tl.admit('active',tl.active_end-.2,.35)
  with self.assertRaises(deadline.BudgetError):tl.admit('cleanup',tl.cleanup_end-.2,1.)
  self.assertEqual(tl.admit('cleanup',114.,1.),(115.,116.))
  self.assertIn(b'when=start+allowance',R);self.assertIn(b'end=when+1.',R)
  self.assertNotIn(b'.admit(',R);self.assertNotIn(b'Timeline',R)
if __name__=='__main__':unittest.main()
