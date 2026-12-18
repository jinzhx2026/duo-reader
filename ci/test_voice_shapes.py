import unittest
from voice_shapes import parse, change


class Shapes(unittest.TestCase):
    def fixture(self):
        rows=[]
        for i in range(14):
            lang={12:"ja",13:"es"}.get(i,"en")
            rows.extend(["SHAPE latent 30 30 20 40","PROFILE 0 .02 .01 .01 .35 0 .01 0",
                         f"NATIVE {i} {lang} COMPUTE 0.41 TIME 1 LENGTH 2 LEAD 0.1 Example."])
        return rows

    def test_profile(self):
        self.assertEqual(parse(self.fixture(),"latent")[1]["dominant"],"denoise")

    def test_reject_incomplete(self):
        for index, value in [(0,"SHAPE latent 30 30 20 20"),(1,"PROFILE 0 0 0 0 4 0 0 0"),
                             (1,"PROFILE 0 0 0 0 nan 0 0 0"),(35,self.fixture()[35]+" More.")]:
            lines=self.fixture()
            lines[index]=value
            with self.assertRaises(ValueError):
                parse(lines,"latent")
        with self.assertRaises(ValueError):
            parse(self.fixture()[:-1],"latent")

    def test_compare(self):
        self.assertTrue(change([1],[1])["identical"])
        self.assertAlmostEqual(change([1],[.9])["signal_to_error_db"],20)
        self.assertEqual(change([1,2],[1])["sample_count_delta"],-1)
