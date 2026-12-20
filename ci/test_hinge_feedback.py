import unittest
from PIL import Image, ImageDraw

from hinge_feedback import read_feedback, paper_check


class HingeFeedbackTests(unittest.TestCase):
    def test_anchor_must_be_visible(self):
        line = "source=api status=open deg=180 size=951x669 axis=vertical seam=475.5 inset=0 mode=book "
        self.assertEqual(read_feedback(line+"anchor=2 pages=1,2")["anchor"], "2")
        with self.assertRaises(ValueError):
            read_feedback(line+"anchor=3 pages=1,2")
        with self.assertRaises(ValueError):
            read_feedback("anchor=1 pages=1")

    def test_binding_with_paper_on_both_sides(self):
        paper = Image.new("L", (1000, 670), 244)
        paper_check(paper, "none", "book")
        with self.assertRaises(ValueError):
            paper_check(paper, "vertical", "book")
        ImageDraw.Draw(paper).rectangle((496, 0, 504, 669), fill=180)
        paper_check(paper, "vertical", "book")
        paper_check(paper.transpose(Image.Transpose.TRANSPOSE), "horizontal", "book")
        with self.assertRaises(ValueError):
            paper_check(paper, "none", "book")
        ImageDraw.Draw(paper).rectangle((0, 0, 499, 669), fill=22)
        # Old companion-first fixtures must now fail in both orientations.
        with self.assertRaises(ValueError):
            paper_check(paper, "vertical", "notes")
        with self.assertRaises(ValueError):
            paper_check(paper.transpose(Image.Transpose.TRANSPOSE), "horizontal", "atlas")
        with self.assertRaises(ValueError):
            paper_check(paper.transpose(Image.Transpose.FLIP_LEFT_RIGHT), "vertical", "notes")
        with self.assertRaises(ValueError):
            paper_check(paper, "vertical", "book")

