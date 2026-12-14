from hashlib import sha256
import json
from pathlib import Path
import unittest

from PIL import Image


class IconChecks(unittest.TestCase):
    def asset(self, folder):
        directory = Path("DuoReader/Assets.xcassets") / folder
        entry, = json.loads((directory / "Contents.json").read_text())["images"]
        return directory / entry["filename"]

    def test_installed_icon(self):
        path = self.asset("AppIcon.appiconset")
        with Image.open(path) as image:
            self.assertEqual(image.size, (1024, 1024))
            self.assertEqual(image.mode, "RGB")
        self.assertEqual(sha256(path.read_bytes()).hexdigest(),
                         "1f4ebe1d1e1a5def026108a92f723142ea3b387f6e5f132a6417b63a0c758537")
        self.assertIn("ASSETCATALOG_COMPILER_APPICON_NAME: AppIcon",
                      Path("project.yml").read_text())

    def test_title_art_is_independent(self):
        plate = self.asset("OrbitalBook.imageset")
        self.assertNotEqual(plate.read_bytes(), self.asset("AppIcon.appiconset").read_bytes())
        with Image.open(plate) as image:
            self.assertEqual(image.width * 3, image.height * 2)
