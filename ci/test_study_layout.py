import unittest
from PIL import Image
from hinge_feedback import paper_check


class StudyLayoutTests(unittest.TestCase):
    def setUp(self):
        self.im = Image.new("L", (1000, 600), 240)
        for y in (80, 116, 152, 188):
            self.im.paste(50, (40, y, 400, y+6))
        self.im.paste(50, (550, 35, 700, 43))
        self.im.paste(50, (550, 120, 820, 136))

    def test_study(self):
        paper_check(self.im, "vertical", "notes")
        paper_check(self.im.transpose(Image.Transpose.FLIP_LEFT_RIGHT), "vertical", "atlas")

    def test_wrong_side(self):
        with self.assertRaises(ValueError):
            paper_check(self.im, "vertical", "atlas")
        with self.assertRaises(ValueError):
            paper_check(self.im.transpose(Image.Transpose.FLIP_LEFT_RIGHT), "vertical", "notes")

    def test_occlusions(self):
        for box in [(0, 108, 500, 144), (500, 0, 1000, 70), (500, 100, 1000, 330),
                    (0, 0, 500, 600), (500, 0, 1000, 600)]:
            for color in (40, 245):
                with self.subTest(box=box, color=color), self.assertRaises(ValueError):
                    im = self.im.copy()
                    im.paste(color, box)
                    paper_check(im.transpose(Image.Transpose.FLIP_LEFT_RIGHT), "vertical", "atlas")
