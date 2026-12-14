import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw
from verify_poses import POSES, verify


class PoseChecks(unittest.TestCase):
    def test_active_display(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            files = []
            for i, pose in enumerate(POSES):
                size = (400, 620) if "closed" in pose else (840, 640)
                image = Image.new("L", size, 255)
                ImageDraw.Draw(image).rectangle((100, 120, 140, 350), fill=40)
                image.save(directory / f"{i}.png")
                files.append(dict(suggestedHumanReadableName=f"pose-{pose}.png",
                                  exportedFileName=f"{i}.png"))
            manifest = directory / "manifest.json"
            manifest.write_text(json.dumps([dict(attachments=files)]))
            verify(directory)
            files[2]["exportedFileName"] = "0.png"
            manifest.write_text(json.dumps([dict(attachments=files)]))
            with self.assertRaises(ValueError):
                verify(directory)
            manifest.write_text("[]")
            with self.assertRaises(ValueError):
                verify(directory)
