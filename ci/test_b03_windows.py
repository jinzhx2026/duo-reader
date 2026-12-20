import unittest

from b03_windows import classify, plan


# #338 PID 12986 event uptimes. All ticks and stack names below are synthetic.
SPANS = {"subscription": (687.8441591666667, 687.9318628750001),
         "main_resume": (687.9318628750001, 687.9923919166667)}


def tick(t, **overrides):
    return dict({"pid": 12986, "thread": "main", "uptime": t,
                 "error": 0.002, "frames": ["fixture"]}, **overrides)


class Windows(unittest.TestCase):
    def test_phase_sweep(self):
        for period in (10, 20, 1000):
            predicted = plan(SPANS, period, 2)
            minima = {k: 999 for k in SPANS}
            for phase in range(period * 10):
                ticks = [tick(687.84 + i/10000) for i in range(phase, 1600, period*10)]
                grouped = classify(12986, SPANS, ticks)
                for k in SPANS:
                    minima[k] = min(minima[k], len(grouped[k]))
                self.assertEqual(sum(map(len, grouped.values())), len(ticks))
            self.assertEqual(minima, {k: v["min_synthetic_ticks"] for k,v in predicted.items()})

    def test_shared_boundary(self):
        t = SPANS["main_resume"][0]
        ticks = [tick(t-.001), tick(t, error=0), tick(t+.001)]
        self.assertEqual(classify(12986, SPANS, ticks)["unassigned"], ticks)

    def test_endpoints(self):
        ticks = [tick(687.80), tick(SPANS["main_resume"][1], error=0)]
        self.assertEqual(classify(12986, SPANS, ticks)["unassigned"], ticks)

    def test_reject_bad_input(self):
        for kw in (dict(pid=7), dict(thread="worker"), dict(frames=[]), dict(frames=[" "]),
                   dict(error=-1), dict(error=float("nan")), dict(uptime=float("inf"))):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                classify(12986, SPANS, [tick(687.9, **kw)])

    def test_no_reordered_or_duplicate_ticks(self):
        for t in (687.89, 687.9):
            with self.assertRaises(ValueError):
                classify(12986, SPANS, [tick(687.9), tick(t)])

    def test_exact_grid(self):
        self.assertEqual(plan({"a": (1, 1.02)}, 10, 0)["a"]["min_synthetic_ticks"], 1)


if __name__ == "__main__":
    unittest.main()
