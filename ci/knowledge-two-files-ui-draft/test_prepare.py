import hashlib
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch
import prepare

REPO=Path(sys.argv.pop(1)).resolve()
EXPECTED="e7e9a49c949baf77399da054a3c08fab681c95af5b758e140268000d1f97a4c8"
class SourceOnly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=prepare.generate(REPO)
        cls.swift=cls.rows["KnowledgeTwoFilesTests.swift"].decode()
    def test_exact_postimage(self):
        self.assertEqual(prepare.sha(self.rows["KnowledgeTwoFilesTests.swift"]),EXPECTED)
    def test_donors_independent_unmodified(self):
        for key,path in (("txt","ci/d09/Donor"),("epub","ci/epub-d09")):
            self.assertEqual(self.rows[key+"/Courier.swift"],(REPO/path/"Courier.swift").read_bytes())
            self.assertIn(("com.jin.knowledge."+key+"courier").encode(),self.rows[key+"/project.yml"])
            self.assertNotIn(b"com.jin.orbitcourier",self.rows[key+"/project.yml"])
    def test_real_epub_payload(self):
        self.assertEqual(prepare.sha(self.rows["epub/PocketOrbit.epub"]),"c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a")
    def test_seven_checkpoints(self):
        stages=("before_atlas","epub_focus","child_focus","restored_focus","epub_reader","txt_focus","txt_reader")
        self.assertEqual([s for s in re.findall(r'try checkpoint\("([^"]+)"\)',self.swift) if s in stages],list(stages))
    def test_no_seed_or_coordinate(self):
        for token in ("launchArguments","UserDefaults","-nosplash","-passageUI","coordinate(withNormalizedOffset","store.index","simctl"):
            self.assertNotIn(token,self.swift)
    def test_actual_source_checks_and_host_nonce(self):
        for token in ('verifyOriginalSource(donor)','collection-local','passage-read','owned-ink-','tree-entry-','atlas-focus-back','source-9','source-2','KnowledgeNativeHostRequired','nonce'):
            self.assertIn(token,self.swift)
    def test_product_tree_fail_closed(self):
        with patch("prepare.subprocess.check_output",return_value="wrong"):
            with self.assertRaises(ValueError): prepare.generate(REPO)
    def test_input_drift_fail_closed(self):
        with patch.dict(prepare.PINS,{"ci/d09/Donor/Courier.swift":"0"*64}):
            with self.assertRaises(ValueError): prepare.generate(REPO)

if __name__=="__main__": unittest.main()
