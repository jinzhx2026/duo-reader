"""Offline POSIX/artifact-shape negatives, no App build or Apple tool."""
from pathlib import Path
import os
import plistlib
import struct
from tempfile import TemporaryDirectory
import time
from unittest import TestCase, main
from unittest.mock import patch
import source_receipt as receipt

HERE=Path(__file__).resolve().parent
parts=((HERE/"source_receipt.py").read_bytes(),(HERE/"app_artifact_admission.py").read_bytes())
body=b"\n".join(parts)
receipt.capsule(parts,body)
ns={}
exec(compile(body,"<source-and-app-shape-only>","exec"),ns)

def deadline():return time.monotonic()+10
def image(platform=7,cpu=0x0100000c,sub=0,kind=2,*,extra=b"",signature=True,bad_range=False):
    build=struct.pack("<6I",0x32,24,platform,0x001b0300,0x001b0300,0)
    sig=struct.pack("<4I",0x1d,16,50000 if bad_range else 256,16) if signature else b""
    commands=build+sig+extra
    buf=bytearray(300)
    buf[:32+len(commands)]=struct.pack("<8I",0xfeedfacf,cpu,sub,kind,1+bool(sig)+bool(extra),len(commands),0,0)+commands
    return bytes(buf)
def info(**changes):
    return plistlib.dumps({"CFBundleIdentifier":"com.jin.duoreader","CFBundleExecutable":"DuoReader",
          "CFBundlePackageType":"APPL","CFBundleSupportedPlatforms":["iPhoneSimulator"]}|changes)
def files(root,where="DuoReader.app",exe="DuoReader"):
    work=root/"build";work.mkdir(mode=0o700)
    p=work/"Derived/Build/Products/Debug-iphonesimulator"/where
    p.mkdir(parents=True)
    (p/"Info.plist").write_bytes(info())
    f=p/exe;f.write_bytes(image());f.chmod(0o755)
    return p

class ArtifactInputs(TestCase):
    def test_exact_app_structural_fixture_is_not_producer_or_signing(self):
        with TemporaryDirectory() as td:
            l=Path(td).resolve();files(l)
            r=ns["app_shape_input"](l,deadline())
            self.assertEqual(r["scope"],"app-structural-input-only")
            self.assertFalse(r["generatedTargetBound"] or r["executedProducerBound"] or r["signatureVerified"])
            ns["require_same_app_shape"](l,r,deadline())
            self.assertEqual(r["shape"][-1],(0x001b0300,0x001b0300))
    def test_no_cross_role_or_alternative_executable(self):
        for role,exe in (("DuoReaderUITests-Runner.app","DuoReaderUITests-Runner"),("BookShare.appex","BookShare"),("DuoReader.app","Other")):
            with self.subTest(role=role,exe=exe),TemporaryDirectory() as td:
                p=Path(td).resolve();files(p,role,exe)
                with self.assertRaises(FileNotFoundError):ns["app_shape_input"](p,deadline())
    def test_wrong_id_role_platform_or_duplicate_plist(self):
        invalid=[info(CFBundleIdentifier="com.jin.duoreader.share"),info(CFBundleExecutable="Other"),
            info(CFBundlePackageType="XPC!"),info(CFBundleSupportedPlatforms=["iPhoneOS"]),
            b'<?xml version="1.0"?><plist version="1.0"><dict><key>CFBundleIdentifier</key><true/><key>CFBundleIdentifier</key><false/></dict></plist>']
        with TemporaryDirectory() as td:
            l=Path(td).resolve();p=files(l)
            for b in invalid:
                (p/"Info.plist").write_bytes(b)
                with self.assertRaisesRegex(ns["ReceiptError"],"app-info"):
                    ns["app_shape_input"](l,deadline())
    def test_wrong_arch_type_platform_duplicate_or_bad_signature_bounds(self):
        dup=struct.pack("<6I",0x32,24,7,0,0,0)
        sig=struct.pack("<4I",0x1d,16,256,16)
        legacy=struct.pack("<4I",0x25,16,0,0)
        invalid=[image(2),image(cpu=0x01000007),image(sub=2),image(kind=8),image(signature=False),
                 image(extra=dup),image(extra=sig),image(extra=legacy),image(bad_range=True),
                 image()[:31],b"\xca\xfe\xba\xbe"+image()[4:]]
        with TemporaryDirectory() as td:
            l=Path(td).resolve();p=files(l)
            for b in invalid:
                (p/"DuoReader").write_bytes(b)
                with self.assertRaisesRegex(ns["ReceiptError"],"app-"):
                    ns["app_shape_input"](l,deadline())
    def test_posix_hardlink_symlink_world_write_and_artifact_drift(self):
        with TemporaryDirectory() as td:
            l=Path(td).resolve();p=files(l);f=p/"DuoReader"
            prev=ns["app_shape_input"](l,deadline())
            f.chmod(0o777)
            with self.assertRaisesRegex(ns["ReceiptError"],"app-owned-artifact"):
                ns["app_shape_input"](l,deadline())
            f.chmod(0o755)
            os.link(f,p/"second")
            with self.assertRaisesRegex(ns["ReceiptError"],"app-owned-artifact"):
                ns["app_shape_input"](l,deadline())
            (p/"second").unlink()
            f.rename(p/"other");f.symlink_to(p/"other")
            with self.assertRaises(OSError):ns["app_shape_input"](l,deadline())
            f.unlink();(p/"other").rename(f)
            f.write_bytes(image()[:-1]+b"x")
            with self.assertRaisesRegex(ns["ReceiptError"],"app-shape-changed"):
                ns["require_same_app_shape"](l,prev,deadline())
    def test_real_same_fd_drift_rejected(self):
        with TemporaryDirectory() as td:
            l=Path(td).resolve();p=files(l);f=p/"DuoReader";target=f.stat();real=os.read
            def mutate_after_read(fd,size):
                raw=real(fd,size)
                s=os.fstat(fd)
                if raw and (s.st_dev,s.st_ino)==(target.st_dev,target.st_ino):
                    f.write_bytes(image()[:-1]+b"x")
                return raw
            with patch.object(os,"read",mutate_after_read),self.assertRaisesRegex(ns["ReceiptError"],"app-owned-artifact-drift"):
                ns["app_shape_input"](l,deadline())
    def test_caps_before_any_composition(self):
        self.assertEqual(len(body),sum(map(len,parts))+1)
        with self.assertRaisesRegex(receipt.ReceiptError,"capsule-limit"):
            receipt.capsule((*parts,b"x"*65536),body)
        print("two combined raw admitted modules:",sum(map(len,parts)),"bytes; exact synthetic exec transport:",len(body))

if __name__=="__main__":main()
