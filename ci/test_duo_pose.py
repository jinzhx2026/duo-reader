"""Run with python3 -B ci/test_duo_pose.py."""
import unittest
from duo_pose import Pose, Sample


def sample(ms, **fields):
    return Sample(**dict(dict(ms=ms, angle=80, down=.84, roll=.4, speed=.02,
                              session="book", frame="inner", playing=True, available=True), **fields))


def feed(p, times, **fields):
    return [p.update(sample(t, **fields)) for t in times]


class Tests(unittest.TestCase):
    def test_elapsed(self):
        for sign in (-1, 1):
            p = Pose()
            times = [0, 8, 25, 171, 351, 510, 599, 600]
            self.assertEqual(feed(p, times, angle=90, roll=.4*sign), [0]*7+[sign])

    def test_hysteresis(self):
        p = Pose()
        self.assertFalse(any(feed(p, range(0, 800, 100), angle=91)))
        self.assertEqual(feed(p, range(800, 1500, 100))[-1], 1)
        self.assertEqual(feed(p, [1500, 1600], angle=94, down=.7, roll=.2), [1, 1])
        self.assertEqual(feed(p, [1700, 1800], angle=96), [0, 0])
        self.assertFalse(any(feed(p, range(1900, 2700, 100), roll=.2)))

    def test_interruptions(self):
        for fields in [dict(playing=False), dict(session=None), dict(frame=None),
                       dict(session="new"), dict(frame="cover"), dict(available=False),
                       dict(speed=2), dict(down=0), dict(down=-1, roll=0),
                       dict(down=1, roll=0), dict(roll=float("nan")),
                       dict(angle=180), dict(angle=None), dict(angle=-1), dict(angle=float("inf"))]:
            with self.subTest(fields=fields):
                p = Pose()
                self.assertEqual(feed(p, range(0, 700, 100))[-1], 1)
                self.assertEqual(p.update(sample(700, **fields)), 0)
                self.assertFalse(any(feed(p, range(800, 1400, 100))))

    def test_flip(self):
        p = Pose()
        self.assertEqual(feed(p, range(0, 700, 100))[-1], 1)
        self.assertEqual(feed(p, range(700, 1400, 100), roll=-.4), [0]*6+[-1])
        self.assertEqual(p.update(None), 0)

    def test_clock_and_motion(self):
        p = Pose()
        self.assertFalse(any(feed(p, [0, 200, 400, 601, 700, 700, 699, 800])))
        self.assertFalse(any(p.update(sample(t, angle=89 if t%200 else 91))
                             for t in range(900, 2100, 100)))
        self.assertFalse(any(p.update(sample(t, angle=80 if t%200 else 60))
                             for t in range(2100, 3100, 100)))


if __name__ == "__main__":
    unittest.main()
