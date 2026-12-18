from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from voice_pair import native, fixture


class PairChecks(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.marker=self.root/"timing.txt"
        self.marker.write_text("MEMORY_VALIDATED 2908\n")
        self.log=self.root/"native.txt"
        self.rows=[]
        for i in range(16):
            language={7:"ja",8:"es"}.get(i,"en")
            phrase=(i if i<10 else [0,6,9][(i-10)%3])
            suffix=" 2908" if phrase in (2,9) else ""
            self.rows.append(f"NATIVE {i} {language} COMPUTE 0.4 TIME {1+i} LENGTH 0.2 LEAD 0.1 Test {phrase}{suffix}")

    def check(self,rows):
        self.log.write_text("\n".join(rows))
        with patch("voice_pair.read_clip",return_value=[0.0]*4410+[.1]*4410):
            return native(self.root)

    def test_matched(self):
        result=self.check(self.rows)
        self.assertEqual(len(result["mac_cpu"]["seek"]),3)
        self.assertAlmostEqual(result["first_seven_compute"],2.8)

    def test_invalid_replay(self):
        for row in [self.rows[-1].replace("2908","1101"), self.rows[-1].replace("0.4","nan"),
                    self.rows[-1].replace("0.2","0.3")]:
            with self.assertRaises(ValueError):
                self.check(self.rows[:-1]+[row])
        with self.assertRaises(ValueError):
            self.check(self.rows[:-1])
        self.marker.write_text("MEMORY_VALIDATED 2908\nMEMORY_VALIDATED 2908")
        with self.assertRaises(ValueError):
            fixture(self.root)
