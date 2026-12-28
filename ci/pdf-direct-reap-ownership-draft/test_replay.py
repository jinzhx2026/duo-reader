from replay import RED, LIVE, replay
import unittest

class Fixed(unittest.TestCase):
    def test_two_red(self):
        for case in ("cancellation", "leader-exit"):
            self.assertEqual(replay(case, RED, True, "owned-bounded-reap"), ("red", "reaped", "unknown", True))
    def test_control(self):
        self.assertEqual(replay("term-ignore", LIVE, True, None), ("historical-deadline", "reaped", "unknown", False))
    def test_wrong_owner(self):
        self.assertFalse(replay("leader-exit", RED, False, None)[3])
    def test_missing_exit(self):
        self.assertFalse(replay("cancellation", RED[:3], True, None)[3])
    def test_reordered(self):
        self.assertFalse(replay("cancellation", RED[::-1], True, None)[3])
    def test_unknown_receipt(self):
        self.assertEqual(replay("leader-exit", RED, True, "timeout")[:3], ("red", "unproved", "unknown"))
if __name__ == "__main__":
    unittest.main()
