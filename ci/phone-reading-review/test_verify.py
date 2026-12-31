import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

import verify


def page(n):
    mask = np.zeros((750, 1100), dtype=bool)
    step = 90 if n == 5 else 100
    for y in range(30, 30 + n * step, step):
        mask[y:y + 45, :900] = True
    return mask


def line_sample():
    ink = np.zeros((321, 1100), dtype=bool)
    for y in (0, 89, 180, 269):
        ink[y:y + 52, 8:980:2] = True
    return ink


def place(ink, top=180):
    mask = np.zeros((900, 1100), dtype=bool)
    mask[top:top + len(ink)] = ink
    return mask


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.ref = line_sample()
        self.good = place(self.ref)

    def test_reflow_and_reopens(self):
        samples = [(i, i, page(n)) for i, n in enumerate([5, 6, 6, 6])]
        self.assertEqual(verify.check_reflow(samples)['body_lines'], [4, 5, 5, 5])
        with self.assertRaises(ValueError):
            verify.check_reflow(samples[:-1])
        with self.assertRaises(ValueError):
            verify.check_reflow(samples[:2] + [(1, 1.5, page(0))] + samples[2:])
        with self.assertRaises(ValueError):
            verify.check_reflow(samples[:3] + [(3, 3, np.roll(page(6), 5, axis=0))])

    def test_clipped_or_late(self):
        for y in (130, 159, 270):
            self.assertFalse(verify.at_top(place(self.ref, y), self.ref))
        self.good[153:157, 20:30] = True
        self.assertFalse(verify.at_top(self.good, self.ref))

    def test_changed_number_despite_same_body(self):
        self.good[180:230, 20:60] = False
        self.assertFalse(verify.at_top(self.good, self.ref))

    def test_missing_last_line(self):
        self.good[449:] = False
        self.assertFalse(verify.at_top(self.good, self.ref))

    def test_hold_and_breaks(self):
        ok = [(0, i / 2, self.good) for i in range(7)]
        self.assertEqual(verify.check_hold(ok, self.ref)['frames'], 7)
        for bad in ([], ok[:-1], ok[:3] + ok[4:], ok[:3] + ok[2:],
                    ok[:3] + [(0, 1.5, place(self.ref, 110))] + ok[4:]):
            with self.assertRaises(ValueError):
                verify.check_hold(bad, self.ref)

    def test_reused_window(self):
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            verify.review_pair(('a', 'same', '2', '6'), ('b', 'same', '5', '10'), self.ref)

    def test_independent_clips_check_both(self):
        good = [(0, i / 2, self.good) for i in range(7)]
        bad = [(0, 0., place(self.ref, 140))]
        pair = [('a', 'sha1', '0', '4'), ('b', 'sha2', '0', '4')]
        with patch.object(verify, 'frames', side_effect=[good, good]):
            self.assertEqual(len(verify.review_pair(*pair, self.ref)), 2)
        with patch.object(verify, 'frames', side_effect=[good, bad]):
            with self.assertRaisesRegex(ValueError, 'not fully matched'):
                verify.review_pair(*pair, self.ref)

    def test_reject_wrong_hash_before_decode(self):
        with self.assertRaisesRegex(ValueError, 'wrong source'):
            next(verify.frames(Path(__file__), verify.K, 1, [(0, 1)], 0, 1))


if __name__ == '__main__':
    unittest.main()
