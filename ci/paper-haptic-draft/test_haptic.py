"""Exact source/patch and synthetic B08 contract checks; not Swift execution."""
import hashlib
import math
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
ROOT=Path.cwd()
PINS={"DuoReader/SpreadReader.swift":"2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0",
      "DuoReader/ReadingWindow.swift":"283af67148adc1935d3647b3dd2e8d05cf2cd2c711884a03e42c03f7d421a462"}
POST={"DuoReader/SpreadReader.swift":"14046b24fbcd0c716b7aa4d2153794264bc651f52a9d88bce7163b3f40c33cde",
      "DuoReader/ReadingWindow.swift":"a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff"}
def sha(b):return hashlib.sha256(b).hexdigest()
def normalize(g):return min(1,max(0,g)) if math.isfinite(g) else .5
def old_flick(drag,speed):
    dist=abs(1-drag);duration=max(.12,(.12+.24*dist)/(1+.12*min(max(0.,speed),5)))
    slope=min(3,max(0.,speed)*duration/dist) if dist else 0.
    return min(1,slope*dist/max(duration*4,.001))
def model(target,direction,speed,grip):
    if not target:return 0.
    along=max(0,direction*speed) if math.isfinite(speed) else 0.
    return .24+.15*(1-abs(2*normalize(grip)-1))+.14*min(1,along/4)
def impact(prior,target,direction,speed,grip,reduced=False,quiet=False):
    return prior if not target or reduced or quiet else ((prior[0]+1)%(2**64),model(target,direction,speed,grip))
def feedback(old,new,reduced=False,quiet=False):
    return None if reduced or quiet or old[0]==new[0] or not math.isfinite(new[1]) or new[1]<=0 else new[1]

class HapticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t=tempfile.TemporaryDirectory();cls.addClassCleanup(t.cleanup);root=Path(t.name)
        cls.old={}
        for name,h in PINS.items():
            raw=sp.check_output(["git","show","HEAD:"+name],cwd=ROOT)
            assert sha(raw)==h,name
            target=root/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            cls.old[name]=raw.decode()
        sp.run(["git","apply","--check",str(HERE/"b08-paper-impact.patch")],cwd=root,check=True)
        sp.run(["git","apply",str(HERE/"b08-paper-impact.patch")],cwd=root,check=True)
        cls.new={name:(root/name).read_text() for name in PINS}
        assert {name:sha((root/name).read_bytes()) for name in PINS}==POST
        # Exact path scope and reviewed postimage; no shared product write.
        assert {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}==set(PINS)

    def test_concrete_old_velocity_defect(self):
        self.assertGreater(old_flick(.42,5),.99)
        self.assertLess(old_flick(.99,5),.07)
        self.assertEqual(old_flick(1,5),0)
        # exact directed release speed rather than capped animation slope
        for drag in (.2,.42,.85,.99,1):
            self.assertAlmostEqual(model(True,1,5,.5),.53)
        self.assertIn("Double(initialSlope * abs(to - from))",self.old["DuoReader/ReadingWindow.swift"])
        self.assertNotIn("Double(initialSlope * abs(to - from))",self.new["DuoReader/ReadingWindow.swift"])

    def test_intensity_matrix_and_invalid_inputs(self):
        for direction in (-1,1):
            for speed in (0,.2,1,2,4,5,10):
                center=model(True,direction,direction*speed,.5)
                top=model(True,direction,direction*speed,0)
                bottom=model(True,direction,direction*speed,1)
                self.assertAlmostEqual(top,bottom)
                self.assertGreater(center,top)
                self.assertGreaterEqual(top,.24)
                self.assertLessEqual(center,.54)
                self.assertAlmostEqual(model(True,direction,-direction*speed,.5),.39)
                self.assertEqual(model(False,direction,direction*speed,.5),0)
            for grip in (-1,0,1,2,float("nan"),float("inf"),float("-inf")):
                self.assertTrue(math.isfinite(model(True,direction,float("nan"),grip)))
                self.assertAlmostEqual(model(True,direction,float("nan"),grip),model(True,direction,0,grip))
        for x,y in zip((0,.25,.5,1,2,4),( .25,.5,1,2,4,5)):
            self.assertLessEqual(model(True,1,x,.5),model(True,1,y,.5))

    def test_trigger_repeated_strength_and_suppression(self):
        idle=(0,0.)
        first=impact(idle,True,1,5,.5)
        second=impact(first,True,1,5,.5)
        self.assertEqual(first[1],second[1]);self.assertNotEqual(first[0],second[0])
        self.assertEqual(feedback(idle,first),first[1]);self.assertEqual(feedback(first,second),second[1])
        for reduced,quiet in ((True,False),(False,True),(True,True)):
            self.assertEqual(impact(first,True,1,5,.5,reduced,quiet),first)
            self.assertIsNone(feedback(idle,first,reduced,quiet))
        self.assertEqual(impact(first,False,1,5,.5),first)
        self.assertIsNone(feedback(first,first))

    def test_release_binding_and_no_animation_change(self):
        old=self.old["DuoReader/ReadingWindow.swift"];new=self.new["DuoReader/ReadingWindow.swift"]
        for exact in ("let projectedScreenTravel = (from > 0 ? projected : -projected) * (window.spread || from < 0 ? 1 : 2)",
                      "let advance = projectedScreenTravel > 0.35","target = advance ? window.target(for: from) : nil",
                      "to = target == nil ? 0 : (from > 0 ? 1 : -1)","let distance = abs(to - from)",
                      "let along = speed.isFinite ? max(0, to > from ? speed : -speed) : 0",
                      "let resting = 0.12 + 0.24 * Double(distance)","duration = max(0.12, resting / (1 + 0.12 * Double(min(along, 5))))",
                      "initialSlope = distance > 0 ? min(3, along * CGFloat(duration) / distance) : 0",
                      "return from + (to - from) * min(1, max(0, u))"):
            self.assertEqual(old.count(exact),1);self.assertEqual(new.count(exact),1)
        self.assertIn("let id = UUID()",new)
        for exact in ("releaseGrip = Self.normalizedGrip(grip)","target != nil && speed.isFinite",
                     "max(0, from > 0 ? speed : -speed)","min(1, Double(releaseSpeedAlong) / 4)",
                     "guard !reduced, !quiet, landing.target != nil else { return self }",
                     "sequence: sequence &+ 1","guard !reduced, !quiet, sequence != previous.sequence"):
            self.assertIn(exact,new)
        body=self.new["DuoReader/SpreadReader.swift"]
        self.assertIn(".task(id: landing?.id)",body)
        self.assertLess(body.index("guard !Task.isCancelled, landing?.id == current.id"),body.index("pageImpact = pageImpact.committing"))
        self.assertLess(body.index("let releasedGrip = PageLanding.grip"),body.index("pickup = nil",body.index("let releasedGrip = PageLanding.grip")))
        self.assertIn("speed: format.turnSpeed(value.velocity, at: end), grip: releasedGrip",body)
        self.assertIn(".sensoryFeedback(trigger: pageImpact) { old, new in",body)
        self.assertIn("quiet: silentDesk)",body)
        self.assertIn('arguments.contains("-stillLab")',body)
        self.assertNotIn("landingStrength",body)
        self.assertEqual(body.count(".sensoryFeedback("),1)

    def test_no_gesture_acceptance_or_page_target_bypass(self):
        old=self.old["DuoReader/SpreadReader.swift"];new=self.new["DuoReader/SpreadReader.swift"]
        for exact in ("DragGesture(minimumDistance: 6)","guard canStartTurn(value) else { drag = 0; return }",
                      "guard window.target(for: end) != nil else { drag = 0; return }",
                      "let end = min(1, max(-1, turnAmount(value.translation)))",
                      "let projected = turnAmount(value.predictedEndTranslation)",
                      "if let target = current.target","page = target",
                      "pickup = current.pickup(at: value.time, translation: value.translation, corner: grabYNorm)",
                      ".onChange(of: layout, initial: true)"):
            self.assertGreater(old.count(exact),0)
            self.assertEqual(old.count(exact),new.count(exact))
        self.assertEqual(old.count(".coordinate("),new.count(".coordinate("))

if __name__=="__main__":unittest.main()
