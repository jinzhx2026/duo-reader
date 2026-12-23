import unittest

from voice_stages import report, warm_pair


def row(ns, stage, speaker=0, generation=0, quality=-1):
    return dict(ns=ns * 1_000_000, stage=stage, speaker=speaker, generation=generation,
                quality=quality, span=0, edge="mark")


def entry(t, s, g, submit_delay):
    return [
        row(t, "tap"), row(t + 5, "entry", s), row(t + 10, "request", s, g),
        row(t + submit_delay, "submitted", s, g, 0),
        row(t + submit_delay + 20, "didStart", s, g),
        row(t + submit_delay + 40, "range", s, g), row(t + 1000, "close"),
    ]


class Pair(unittest.TestCase):
    def setUp(self):
        self.events = entry(100, 1, 2, 300) + entry(1600, 3, 4, 80)

    def test_reports_separate_entry_timings_not_acoustic(self):
        self.assertIn("ACOUSTIC_FIRST_SOUND=UNMEASURED", report(self.events))
        text = warm_pair(self.events)
        self.assertIn("entry=1 generation=2 quality=standard tap_to_submit_ms=300.000", text)
        self.assertIn("entry=2 generation=4 quality=standard tap_to_submit_ms=80.000", text)

    def test_reused_generation(self):
        with self.assertRaises(ValueError):
            warm_pair(self.events[:7] + entry(1600, 3, 2, 80))

    def test_stale_callback_cannot_fill_second_range(self):
        self.events[-2] = dict(self.events[-2], speaker=1, generation=2)
        with self.assertRaises(ValueError):
            warm_pair(self.events)

    def test_missing_second_close(self):
        with self.assertRaises(ValueError):
            warm_pair(self.events[:-1])

    def test_submit_after_close(self):
        self.events.insert(7, row(1200, "submitted", 1, 2, 0))
        with self.assertRaises(ValueError):
            warm_pair(self.events)

    def test_start_must_follow_submit(self):
        self.events[3], self.events[4] = self.events[4], self.events[3]
        with self.assertRaises(ValueError):
            warm_pair(self.events)
