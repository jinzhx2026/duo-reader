import errno, os, signal, subprocess, sys, unittest
from types import SimpleNamespace
from unittest.mock import patch
import supervisor as s

class Supervisor(unittest.TestCase):
    def test_exact_natural_status_and_pipe(self):
        self.assertEqual(s.run("natural"), ("natural",17,True))

    def test_term_then_owned_kill_with_inherited_pipe_proof(self):
        self.assertEqual(s.run("term-hold"), ("killed",-signal.SIGKILL,True))

    def test_leader_exit_fail_closed(self):
        with patch.object(s.os,"killpg",wraps=os.killpg) as calls:
            self.assertEqual(s.run("leader-exit"), ("term-unconfirmed",20,True))
            self.assertEqual([c.args[1] for c in calls.call_args_list],[signal.SIGTERM])

    def test_no_ack_or_wrong_nonce_never_signal(self):
        with patch.object(s.os,"killpg") as calls:
            self.assertEqual(s.run("bad-token"), ("unconfirmed",22,True))
            self.assertEqual(s.run("silent",1), ("unconfirmed",21,True))
            calls.assert_not_called()

    def test_unsupported_early_no_spawn(self):
        with patch.object(s,"supported",return_value=False), patch.object(s.subprocess,"Popen") as spawn:
            self.assertEqual(s.run("term-hold"),("unsupported",None,False))
            spawn.assert_not_called()

    def test_wrong_pid_group_session_unknown_ownership_all_reject(self):
        child=SimpleNamespace(pid=23456)
        with patch.object(s.os,"killpg") as sig, patch.object(s.os,"waitid") as w, patch.object(s.os,"getpgid") as g, patch.object(s.os,"getsid") as sid:
            self.assertFalse(s.send_owned(child,23455,signal.SIGKILL))
            w.assert_not_called()
            for result, group, session in ((object(),23456,23456),(None,23455,23456),(None,23456,23455)):
                w.return_value, g.return_value, sid.return_value = result, group, session
                self.assertFalse(s.send_owned(child,23456,signal.SIGKILL))
            w.side_effect = ChildProcessError(errno.ECHILD,"no longer a direct child")
            self.assertFalse(s.send_owned(child,23456,signal.SIGKILL))
            w.side_effect = None
            g.side_effect = ProcessLookupError(errno.ESRCH,"no live group owner")
            self.assertFalse(s.send_owned(child,23456,signal.SIGKILL))
            sig.assert_not_called()

    def test_unrelated_controlled_python_child_untouched(self):
        with subprocess.Popen([sys.executable,"-I","-c","import sys; sys.stdin.buffer.read()"],stdin=subprocess.PIPE) as marker:
            self.assertEqual(s.run("term-hold"),("killed",-signal.SIGKILL,True))
            self.assertIsNone(marker.poll())
            self.assertEqual(marker.communicate(timeout=2),(None,None))
            self.assertEqual(marker.returncode,0)

    def test_no_dynamic_workload_and_budget_is_bounded(self):
        for mode,budget in (("/bin/false",3),("term-hold",0.1),("term-hold",30),("term-hold",float("nan"))):
            with self.assertRaises(ValueError): s.run(mode,budget)

if __name__ == "__main__":
    unittest.main()
