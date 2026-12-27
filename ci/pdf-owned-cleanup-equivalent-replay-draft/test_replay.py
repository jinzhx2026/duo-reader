import errno,os,signal,unittest
from unittest.mock import patch
import replay as r
class Test(unittest.TestCase):
 def test_cancel_and_reserved_cleanup(self):
  self.assertEqual(r.run('cancel'),('cancelled',-9,('TERM','KILL'),True,None))
  with patch.object(r.subprocess,'Popen') as p:
   self.assertEqual(r.run('cancel',True),('cancelled',None,(),True,None));p.assert_not_called()
  self.assertEqual(r.run('cleanup',True,'cleanup'),('completed',0,(),True,0))
 def test_workload_leader_exit_retains_owned_watchdog(self):
  self.assertEqual(r.run('leader-exit'),('deadline',-9,('TERM','KILL'),True,-15))
 def test_term_ignore(self):
  import subprocess,sys,time
  with subprocess.Popen([sys.executable,'-I','-c','import sys;sys.stdin.buffer.read()'],stdin=subprocess.PIPE,start_new_session=True) as unrelated:
   then=time.monotonic()
   self.assertEqual(r.run('term-ignore'),('deadline',-9,('TERM','KILL'),True,None))
   self.assertLess(time.monotonic()-then,1.5)
   self.assertIsNone(unrelated.poll());unrelated.communicate(timeout=1)
 def test_unsupported_and_no_signal_when_ownership_lost(self):
  with patch.object(r,'supported',return_value=False),patch.object(r.subprocess,'Popen') as p:
   self.assertEqual(r.run('cancel'),('unsupported',None,(),False,None));p.assert_not_called()
  with patch.object(r,'owned',return_value=False),patch.object(r.os,'killpg') as k:
   self.assertEqual(r.run('term-ignore')[0],'unknown');k.assert_not_called()
  with patch.object(r.os,'waitid',side_effect=ChildProcessError(errno.ECHILD,'not direct')):
   self.assertFalse(r.live(os.getpid()))
 def test_bad_fixture_or_phase_rejected(self):
  for case in [('unknown',False,'active'),('cancel',False,'cleanup')]:
   with self.assertRaises(ValueError):r.run(*case)
