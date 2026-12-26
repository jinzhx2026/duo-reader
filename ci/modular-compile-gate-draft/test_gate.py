import copy,os,subprocess as sp,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import gate
ROOT=Path.cwd()
class Gate(unittest.TestCase):
    def test_frozen_reconstruct_and_exact_archive_overlap(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"repo"
            sp.run(["git","clone","--shared","--no-checkout",str(ROOT),str(root)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            sp.run(["git","-C",str(root),"checkout","--detach",gate.FROZEN],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            initial,final=gate.reconstruct(root,gate.FROZEN)
            self.assertEqual(len(final),16);self.assertEqual(sum(v is None for v in initial.values()),5)
            self.assertEqual(gate.sha(final["DuoReader/ArchiveRecoveryPlan.swift"]),"e7eb4bba593b66d440fd4dd7ea153756126852410b93e208d46eb638270cc43f")
            self.assertEqual(gate.sha(final["DuoReader/CollectionStore.swift"]),"da289e27d296b49c819cf2e617f30593a5001e723c9e00aa56db036751548ad4")
            before=os.umask(0o077)
            try:gate.prepare(root,gate.FROZEN);gate.assert_prepared(root,gate.FROZEN)
            finally:os.umask(before)
            with self.assertRaisesRegex(RuntimeError,"clean disposable"):gate.prepare(root,gate.FROZEN)
            (root/"DuoReader/ChapterSuggestions.swift").write_bytes(b"drift")
            with self.assertRaisesRegex(RuntimeError,"prepared postimage"):gate.assert_prepared(root,gate.FROZEN)
    def test_cross_module_overlap_rejected(self):
        data=copy.deepcopy(gate.manifest())
        data["modules"][1]["steps"].insert(0,data["modules"][0]["steps"][0])
        with patch.object(gate,"manifest",return_value=data):
            with self.assertRaisesRegex(RuntimeError,"cross-module path overlap"):gate.reconstruct(ROOT,gate.FROZEN)
    def test_archive_order_and_exact_post_rejected(self):
        data=copy.deepcopy(gate.manifest());data["modules"][-1]["steps"].reverse()
        with patch.object(gate,"manifest",return_value=data):
            with self.assertRaisesRegex(RuntimeError,"preimage drift"):gate.reconstruct(ROOT,gate.FROZEN)
        data=copy.deepcopy(gate.manifest());data["modules"][0]["steps"][0]["post"]["DuoReader/ChapterSuggestions.swift"]="0"*64
        with patch.object(gate,"manifest",return_value=data):
            with self.assertRaisesRegex(RuntimeError,"postimage/mode drift"):gate.reconstruct(ROOT,gate.FROZEN)
if __name__=="__main__":unittest.main()
