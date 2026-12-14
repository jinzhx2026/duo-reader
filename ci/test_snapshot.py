from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import json
import snapshot

from PIL import Image, ImageDraw
from snapshot import BASELINES, SCENES, image_info, verify_sequence


class CaptureChecks(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def frame(self, x, width=400):
        path = self.directory / f"{x}-{width}.png"
        image = Image.new("L", (width, 640), 0)
        if x:
            ImageDraw.Draw(image).rectangle((x, 180, x+70, 400), fill=240)
        image.save(path)
        return path

    def test_native_outer(self):
        for flags in [*BASELINES.values(), SCENES["flip"][0]]:
            self.assertNotIn("-spread", flags)
        self.assertEqual(BASELINES["reader-outer"], ["-nosplash", "-reader"])

    def test_reject_bad_capture(self):
        with self.assertRaises(ValueError):
            image_info(self.frame(0))
        icon = Image.new("L", (400, 640), 0)
        ImageDraw.Draw(icon).ellipse((350, 40, 376, 66), fill=240)
        icon.save(self.directory / "boot.png")
        with self.assertRaises(ValueError):
            image_info(self.directory / "boot.png")
        path = self.frame(10)
        path.write_bytes(path.read_bytes()[:50])
        with self.assertRaises(OSError):
            image_info(path)

    def test_scripted_samples(self):
        tmp = self.directory / "tmp"
        tmp.mkdir()
        def sim(command, *args, **kwargs):
            if command == "get_app_container":
                return str(self.directory)
            if command == "io":
                n = len(list(self.directory.glob("entrance-*.png")))
                Path(args[-1]).write_bytes(self.frame(40 + n*30).read_bytes())
        def render(_):
            if (tmp / "sample-time").exists():
                (tmp / "sample-ready").write_text((tmp / "sample-time").read_text())

        with patch.object(snapshot, "SHOTS", self.directory), patch.object(
                snapshot, "sim", sim), patch.object(snapshot.time, "sleep", render):
            snapshot.capture("dummy", "entrance", *SCENES["entrance"])
        log = (self.directory / "entrance.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(line)["seconds"] for line in log], SCENES["entrance"][1])

    def test_motion(self):
        a, b, c = map(self.frame, [50, 150, 250])
        self.assertEqual(verify_sequence([a, b, c, b, a]), 3)
        with self.assertRaises(ValueError):
            verify_sequence([a, a, a])
        with self.assertRaises(ValueError):
            verify_sequence([a, b, self.frame(250, 480)])


if __name__ == "__main__":
    unittest.main()
