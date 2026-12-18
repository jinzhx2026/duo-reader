import unittest
from voice_onset import RATE, inspect_start


class OnsetTests(unittest.TestCase):
    def test_guard_and_limit(self):
        voice = [.05]*RATE
        self.assertEqual(inspect_start(voice)["offset_frames"],0)
        self.assertEqual(inspect_start([0.]*RATE+voice)["offset_frames"],RATE//2)
        soft = [0.]*(RATE//4)+[.0003]*RATE+voice
        pos = inspect_start(soft)["offset_frames"]
        self.assertGreater(pos,0)
        self.assertLessEqual(pos,RATE//4-RATE//10)
        soft[2] = .002
        self.assertEqual(inspect_start(soft)["offset_frames"],0)

    def test_bad_input(self):
        for samples in ([],[0.]*RATE,[float("nan")]*RATE):
            with self.assertRaises(ValueError):
                inspect_start(samples)
