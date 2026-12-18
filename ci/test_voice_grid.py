import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from voice_grid import detected, read_rows, LANGS


class GridChecks(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.log=self.folder/"min32_42.txt"
        self.rows=["TRIAL min32 42 0213"]
        words=["Room 6127.","Room six one two seven.","Room 1301.","Room one three zero one.",
               "Room 0213.","Room zero two one three."]
        for i in range(23):
            lang=LANGS.get(i,"en")
            text="Example." if i<17 else words[i-17]
            self.rows.extend(["SHAPE min32 128 128 30 32","PROFILE .01 .01 .02 .02 .18 0 .01 0",
                              f"NATIVE {i} {lang} COMPUTE 0.3 TIME 1 LENGTH 2 LEAD .1 {text}"])

    def parse(self, lines):
        self.log.write_text("\n".join(lines))
        return read_rows(self.folder,"min32","42")

    def test_grid(self):
        self.assertEqual(self.parse(self.rows)[22]["room"],"0213")

    def test_invalid_pair(self):
        for i,a,b in [(0,"42","917"),(1,"30 32","30 31"),(33,"ja","en"),
                      (-1,"zero","oh"),(-1,"Room","Year")]:
            lines=self.rows.copy()
            lines[i]=lines[i].replace(a,b)
            with self.assertRaises(ValueError):
                self.parse(lines)

    def test_number_formats(self):
        self.assertEqual(detected("Room six one two seven."),"6127")
        self.assertEqual(detected("Room 13-oh-1."),"1301")
        self.assertNotEqual(detected("Room 13-1."),"1301")
        self.assertNotEqual(detected("Room 1627."),"6127")
