"""Replay measured per-sentence costs. Estimates only. No network, playback or synthesis."""
from math import isfinite
import unittest

# #243 Linux pass 1: (compute, raw duration), seconds. No device or model load.
F1 = [(1.210072,3.751701), (1.030916,2.927778), (1.103227,2.791587),
      (1.481152,4.017823), (1.610370,4.784467), (1.780908,4.781995), (.683716,2.075986)]
# #242 CPU. Speech-ready time includes the first parse and process startup.
SERENA = [(76.074036,7.84), (36.886413,3.84)]

def replay(rows, horizon=0, speed=1, cap=3):
    """One serial worker. Zero horizon starts just one successor on play.
    Positive horizon targets that much unplayed time, up to cap future sentences.
    Durations are known in this replay. A live queue would use player timestamps.
    """
    if not rows or not isfinite(speed) or speed <= 0 or horizon < 0 or cap < 1:
        raise ValueError("invalid plan")
    ready = 0.
    ends = []
    starts = []
    stalls = []
    for i, (cost, length) in enumerate(rows):
        if not (isfinite(cost) and isfinite(length) and cost > 0 and length > 0):
            raise ValueError("invalid measurement")
        if i:
            # While sentence i-1 plays, at least one successor can always start.
            # Before it plays, restrict look-ahead by time and sentence count.
            allow = min(starts[-1], ends[-1] - horizon)
            if i >= cap:
                allow = max(allow, starts[i-cap])
            ready = max(ready, allow)
        ready += cost
        if i and ready > ends[-1]:
            stalls.append(ready-ends[-1])
        starts.append(max(ready, ends[-1] if i else 0.))
        ends.append(starts[-1] + length/speed)
    return starts[0], len(stalls), sum(stalls)


class LookAhead(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(replay(F1), (1.210072,0,0))
        self.assertAlmostEqual(replay(SERENA, 6)[2], 29.046413)
    def test_short_then_slow(self):
        rows = [(1,4),(1,.5),(2,2)]
        self.assertEqual(replay(rows), (1,1,1.5))
        self.assertEqual(replay(rows, 4), (1,0,0))
        self.assertEqual(replay(rows, 4, cap=1), replay(rows))
    def test_invalid(self):
        for rows in [[], [(0.,1)], [(2.,float('nan'))]]:
            with self.assertRaises(ValueError):
                replay(rows)

if __name__ == "__main__":
    for name, rows in [("F1", F1), ("Serena", SERENA)]:
        for speed in [1,1.5,2,2.5]:
            for horizon in [0,6]:
                print(name, speed, horizon, replay(rows, horizon, speed))
    unittest.main()
