from pathlib import Path
import subprocess as sp,tempfile,unittest
from unittest.mock import patch
import prepare as p
import host
class Preparation(unittest.TestCase):
    def test_exact_pure_patch_and_passive_mapping(self):
        root=Path.cwd()
        self.assertEqual(p.f.sha(p.patch_shelf(root)),p.s.POST)
        data=p.outputs(root)
        self.assertEqual({k:p.f.sha(v) for k,v in data.items()},p.OUT)
        text=data[p.SHELF].decode()
        self.assertIn("pendingPositionRestore",text)
        self.assertIn("d09-docx-restored-anchor",text)
        self.assertNotIn("d09-epub-restored-anchor",text)
        self.assertIn("HarborAnchor.docx",data[p.LIB].decode())
        self.assertEqual(data["ci/d09/Donor/HarborAnchor.docx"],p.f.build(p.f.original(root)))
        self.assertNotIn("swipeUp",data["DuoReaderUITests/DOCXRootTests.swift"].decode().split('tap(owned, "docx-reopen")')[1])
    def test_actual_detached_preparation_scope_and_reentry(self):
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t)/"repo"
            sp.run(["git","clone","--shared","--no-checkout",str(Path.cwd()),str(dest)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            ref=sp.check_output(["git","rev-parse","HEAD"],text=True).strip()
            sp.run(["git","-C",str(dest),"checkout","--detach",ref],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            p.prepare(dest)
            self.assertEqual({name:p.f.sha((dest/name).read_bytes()) for name in p.OUT},p.OUT)
            modified=set(sp.check_output(["git","-C",str(dest),"diff","--name-only"],text=True).splitlines())
            new=set(sp.check_output(["git","-C",str(dest),"ls-files","--others","--exclude-standard"],text=True).splitlines())
            self.assertEqual(modified|new,set(p.OUT))
            with self.assertRaisesRegex(RuntimeError,"clean disposable"):
                p.prepare(dest)
    def test_host_rejects_linux_before_any_native_command(self):
        with patch.object(host.platform,"system",return_value="Linux"),patch.object(host.sp,"run") as command:
            with self.assertRaisesRegex(RuntimeError,"real macOS required"):
                host.host(Path.cwd(),Path("/tmp/never-docx-anchor-host.json"))
            command.assert_not_called()
if __name__=="__main__":unittest.main()
