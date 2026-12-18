import unittest
from stream_probe import assess, RATE


class BufferTests(unittest.TestCase):
    def test_fast(self):
        report = assess([(0.2, RATE), (0.4, RATE)], .25)
        self.assertEqual(report["duration"], 1)
        self.assertEqual(report["gaps"], 0)
        self.assertEqual(report["buffer_ready"], .2)

    def test_starved(self):
        events = [(.1, RATE), (.8, RATE), (1.6, RATE)]
        report = assess(events, .25)
        self.assertEqual(report["gaps"], 2)
        self.assertAlmostEqual(report["stalled_seconds"], .5)
        self.assertEqual(assess(events, 1.5)["gaps"], 0)

    def test_partial_frames(self):
        self.assertEqual(assess([(0, 1), (.02, 1)], .2)["buffer_ready"], .02)
        for bad in [[], [(1, 1)], [(1, 2), (.1, 2)]]:
            with self.assertRaises(ValueError):
                assess(bad, .1)


if __name__ == "__main__":
    unittest.main()
