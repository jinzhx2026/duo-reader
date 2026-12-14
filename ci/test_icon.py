from hashlib import sha256
import json
from pathlib import Path
import unittest

from PIL import Image


class IconChecks(unittest.TestCase):
    def test_original_asset(self):
        root = Path("DuoReader/Assets.xcassets")
        assets = []
        for folder in ["AppIcon.appiconset", "KnowledgeMark.imageset"]:
            directory = root / folder
            entry, = json.loads((directory / "Contents.json").read_text())["images"]
            path = directory / entry["filename"]
            with Image.open(path) as image:
                self.assertEqual(image.size, (1024, 1024))
                self.assertEqual(image.mode, "RGB")
            assets.append(path.read_bytes())
        self.assertEqual(assets[0], assets[1])
        self.assertEqual(sha256(assets[0]).hexdigest(),
                         "1f4ebe1d1e1a5def026108a92f723142ea3b387f6e5f132a6417b63a0c758537")
