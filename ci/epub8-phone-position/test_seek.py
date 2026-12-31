"""Offline controls, not a Swift runtime or UIKit simulator."""
import math
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import prepare


def model(gap, gain=1., side=None, height=110., previous=False, drift=False):
    """Fixture in points, constant response per drag. Positive delta moves ink down."""
    history = []
    last = None
    stalls = reversals = 0
    for _ in range(25):
        if not math.isfinite(gap):
            return False, history
        if side is not None:
            if side not in (-1, 1):
                return False, history
            delta = side * 800 * .16
            side = None
        else:
            if 0 <= gap <= 16 and abs(height - 110) <= 2 and not previous:
                if drift:
                    continue
                return True, history
            stalls = stalls + 1 if last is not None and abs(gap - last) < 1 else 0
            if stalls >= 3:
                break
            last = gap
            amount = min(800 * .20, max(12 + stalls * 4, abs(gap - 8)))
            delta = -amount if gap >= 8 else amount
        if history and delta * history[-1] < 0:
            reversals += 1
        if reversals > 5 or len(history) >= 24:
            break
        history.append(delta)
        gap += delta * gain
    return False, history


class GeometryTests(unittest.TestCase):
    def test_both_directions(self):
        for gap in (-390, -30, -1, 0, 8, 16, 17, 290, 904):
            ok, moves = model(gap)
            self.assertTrue(ok, gap)
            self.assertLessEqual(len(moves), 24)
            self.assertTrue(all(abs(m) <= 160 for m in moves))
            if 0 <= gap <= 16:
                self.assertEqual(moves, [])

    def test_overshoot(self):
        ok, moves = model(175, gain=1.20)
        self.assertTrue(ok)
        self.assertLess(moves[0], 0)
        self.assertGreater(moves[1], 0)

    def test_lazy_stack(self):
        for side in (-1, 1):
            ok, moves = model(-side * 150, side=side)
            self.assertTrue(ok)
            self.assertEqual(moves[0], side * 128)
        self.assertEqual(model(100, side=0), (False, []))

    def test_unsafe_geometry(self):
        for opts in (dict(height=20), dict(previous=True), dict(drift=True)):
            self.assertFalse(model(8, **opts)[0])
        for invalid in (math.inf, -math.inf, math.nan):
            self.assertEqual(model(invalid), (False, []))

    def test_hard_limits(self):
        self.assertEqual(len(model(81, gain=0.)[1]), 3)
        self.assertEqual(len(model(29, gain=2.)[1]), 6)
        self.assertEqual(len(model(5000)[1]), 24)
        for gap, gain in ((81, 0.), (29, 2.), (5000, 1.)):
            self.assertFalse(model(gap, gain)[0])


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Path(os.environ['EPUB8_BASE']).read_bytes()
        cls.output = prepare.prepare(cls.base)

    def test_wrong_base(self):
        with self.assertRaises(ValueError):
            prepare.prepare(self.base + b' ')

    def test_modified_fragment(self):
        with patch.object(Path, 'read_text', return_value=''):
            with self.assertRaisesRegex(ValueError, 'candidate drift'):
                prepare.prepare(self.base)

    def test_unchanged_close_and_reopen(self):
        anchor = b'        ready(reader.staticTexts["owned-ink-7"], "epub8-target")'
        self.assertEqual(self.base.count(anchor), 1)
        self.assertEqual(self.output.count(anchor), 1)
        suffix = self.output.split(anchor)[1]
        self.assertEqual(suffix, self.base.split(anchor)[1])
        self.assertNotIn(b'thenDragTo:', suffix)
        self.assertEqual(suffix.count(b'XCTAssertTrue(firstReadable8()'), 4)
        self.assertEqual(suffix.count(b'try signal("01-epub8-return"'), 2)

    def test_source_guards(self):
        self.assertEqual(self.output.count(b'thenDragTo:'), 1)
        for token in ('view.contains(inkFrame)', 'abs(inkFrame.height - referenceHeight) <= 2',
                      'attempt < 24', 'reversals <= 5', 'stalled < 3',
                      'ProcessInfo.processInfo.systemUptime + 55', 'guard seekParagraph8()',
                      'row.frame == rect && firstReadable8()', 'guard side != 0',
                      'ink.label == expected(7)', 'for i in 0..<7'):
            self.assertIn(token, self.output.decode())


if __name__ == '__main__':
    unittest.main()
