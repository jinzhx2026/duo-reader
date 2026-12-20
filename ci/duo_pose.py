"""C06 reference model. Provisional thresholds, no playback or display side effects."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Sample:
    ms: int  # monotonic acquisition time, not callback count
    angle: float  # degrees from closed
    down: float  # gravity dot calibrated active face normal, in g
    roll: float  # signed gravity projection onto calibrated transverse axis
    speed: float  # magnitude of angular velocity in radians/sec
    session: str | None
    playing: bool
    frame: str | None  # change on display/body handoff
    available: bool  # fresh synchronized motion and known hinge status


class Pose:
    """Return a stable orientation sign or 0. Never select a physical display."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.last = None
        self.start = None
        self.side = 0

    def update(self, s: Sample | None) -> int:
        prev = self.last
        if (not s or not s.session or not s.playing or not s.available or not s.frame
                or not all(isinstance(v, (int, float)) and isfinite(v)
                           for v in (s.ms, s.angle, s.down, s.roll, s.speed))
                or s.ms < 0 or not 0 <= s.angle <= 180 or not 0 <= s.speed <= .20
                or s.down ** 2 + s.roll ** 2 > 1.01
                or (prev and s.ms <= prev.ms)):
            self.reset()
            return 0
        if prev and (s.ms - prev.ms > 200 or s.frame != prev.frame
                     or s.session != prev.session):
            self.reset()
        self.last = s
        if self.side and (s.angle <= 95 and s.down >= .65 and s.roll * self.side >= .16):
            return self.side
        self.side = 0
        if s.angle > 90 or s.down < .75 or abs(s.roll) < .25:
            self.start = None
            return 0
        a = self.start
        if (not a or abs(s.angle - a.angle) > 4 or abs(s.down - a.down) > .06
                or abs(s.roll - a.roll) > .06):
            self.start = s
        elif s.ms - a.ms >= 600:
            self.side = 1 if s.roll > 0 else -1
        return self.side
