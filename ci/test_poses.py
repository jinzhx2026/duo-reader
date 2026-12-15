import json
import math
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw
from verify_poses import POSES, verify


class PoseChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        files = []
        for i, pose in enumerate(POSES):
            degrees = [0, 90, 180, 90, 0][i]
            size = (840, 640) if degrees else (400, 620)
            image = Image.new("L", size, 245)
            draw = ImageDraw.Draw(image)
            draw.rectangle((100, 120, 140, 350), fill=40)
            if degrees:
                # Non-centred seam catches checks that simply split in half.
                draw.rectangle((437, 0, 443, 639), fill=150)
            image.save(self.directory / f"{i}.png")
            status = {0: "closed", 90: "partial", 180: "open"}[degrees]
            geometry = "axis=vertical seam=440" if degrees else "axis=none seam=0"
            angle = math.radians(degrees)
            report = (f"source=api status={status} deg={degrees} size={size[0]}x{size[1]} "
                      f"{geometry} inset=0 mode=book anchor=1 pages={'1,2' if degrees else '1'} "
                      f"requested={angle} measured={angle}")
            (self.directory / f"{i}.txt").write_text(report)
            for prefix, extension in (("pose", "png"), ("sensor", "txt")):
                files.append(dict(suggestedHumanReadableName=f"{prefix}-{pose}_0_X.{extension}",
                                  exportedFileName=f"{i}.{extension}"))
        self.manifest = self.directory / "manifest.json"
        self.manifest.write_text(json.dumps([dict(attachments=files)]))

    def test_active_display(self):
        report = verify(self.directory)
        self.assertEqual(len(report["samples"]), 5)
        self.assertGreater(report["samples"]["03-open"]["seamContrast"], 14)
        self.manifest.write_text("[]")
        with self.assertRaises(ValueError):
            verify(self.directory)

    def test_reject_stale_or_fake_evidence(self):
        sensor = self.directory / "2.txt"
        initial = sensor.read_text()
        for key, bad in [("source", "fixture"), ("source", "nil"), ("measured", "nan"),
                         ("requested", "1.57"), ("deg", "90"), ("status", "closed"),
                         ("size", "840x610"), ("pages", "1"), ("seam", "420")]:
            with self.subTest(key=key, bad=bad):
                sensor.write_text(" ".join(f"{key}={bad}" if item.startswith(key+"=") else item
                                           for item in initial.split()))
                with self.assertRaises(ValueError):
                    verify(self.directory)
                errors = json.loads((self.directory / "poses.json").read_text())["errors"]
                self.assertIn("03-open", errors)
        sensor.unlink()
        with self.assertRaises(ValueError):
            verify(self.directory)

    def test_horizontal_division(self):
        path = self.directory / "1.png"
        with Image.open(path) as image:
            image.transpose(Image.Transpose.TRANSPOSE).save(path)
        sensor = self.directory / "1.txt"
        sensor.write_text(sensor.read_text().replace("840x640", "640x840")
                          .replace("axis=vertical", "axis=horizontal"))
        self.assertEqual(verify(self.directory)["samples"]["02-half"]["axis"], "horizontal")

    def test_reject_repeated_cover_capture(self):
        path = self.directory / "2.png"
        path.write_bytes((self.directory / "0.png").read_bytes())
        with self.assertRaisesRegex(ValueError, "does not fill"):
            verify(self.directory)

    def test_reject_thin_letterbox(self):
        path = self.directory / "2.png"
        with Image.open(path) as image:
            ImageDraw.Draw(image).line((0, 0, image.width-1, 0), fill=0)
            image.save(path)
        with self.assertRaisesRegex(ValueError, "dark border"):
            verify(self.directory)
