"""Exact source preparation and synthetic negative evidence; no native."""
import io,json,os,subprocess as sp,sys,tempfile,time,types,unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
import prepare as p,evidence as e,adapter
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
REF=p.REF
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=180,umask=0o022)
def ledger(tags,t0=10,pid=123):
    return '\n'.join(f"{pid}\t{t0+i*.1:.2f}\t{100+t0+i*.1:.2f}\t{tag}" for i,tag in enumerate(tags)).encode()
def screenshot(asset,top=480):
    native=Image.new("RGB",e.PIXELS,(2,6,15));art=Image.open(io.BytesIO(asset)).convert("RGB").resize((1206,1407),Image.Resampling.LANCZOS);native.paste(art,(0,top));f=io.BytesIO();native.save(f,format="PNG");return f.getvalue()
class Tests(unittest.TestCase):
    def test_actual_source_only_exact_preparation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/"repo";git(REPO,"clone","-q","--shared","--no-checkout",str(REPO),str(root));git(root,"checkout","-q","--detach",REF)
            result=sp.check_output([sys.executable,"-I","-B",str(HERE/"prepare.py"),"check","--ref",REF],cwd=root,timeout=240)
            self.assertIn(b"B02_REAL_CANOPY_FAILURE_SOURCE_ONLY_OK "+p.NATIVE_MAP.encode(),result);self.assertFalse(git(root,"status","--porcelain"))
            ready=sp.check_output([sys.executable,"-I","-B",str(HERE/"prepare.py"),"prepare","--ref",REF],cwd=root,timeout=240)
            self.assertIn(b"B02_REAL_CANOPY_FAILURE_PREPARED_OK",ready)
            self.assertEqual((root/p.ASSET).read_bytes(),p.BAD);self.assertNotEqual(p.sha(p.BAD),p.ASSET_SHA)
            self.assertEqual(p.sha((root/"DuoReader/LibraryThreshold.swift").read_bytes()),p.B02_POST)
            self.assertEqual(p.sha((root/p.FIXTURE).read_bytes()),p.FIXTURE_SHA)
            self.assertEqual(len(p.BAD),32);self.assertEqual(p.BAD[:8],b"\x00\x00\x00\x18ftyp");self.assertEqual(p.BAD[-8:],b"\x00\x00\x00\x80moov")
    def test_fixture_only_normal_launch(self):
        text=(HERE/Path(p.FIXTURE).name).read_text()
        self.assertEqual(text.count("app.launchArguments"),1)
        self.assertIn('app.launchArguments = ["-shelfAudit"]',text)
        self.assertNotIn("-earlyEntryProbe",text);self.assertNotIn("UserDefaults",text)
        self.assertLess(text.index('let ack ='),text.index("entry.tap()"))
        self.assertIn('entry.isHittable',text)
        self.assertEqual(text.count("entry.tap()"),1)
    def test_exact_actual_callback_chronology(self):
        good=ledger(["threshold-shown","canopy-decoder-failed","canopy-complete"])
        result=e.gate(good,110,111,112,113);self.assertEqual(result["pid"],123)
        for tags in (["threshold-shown","canopy-complete"],["threshold-shown","canopy-complete","canopy-decoder-failed"],["threshold-shown","canopy-decoder-failed","canopy-skipped","canopy-complete"],["threshold-shown","canopy-decoder-failed","canopy-complete","threshold-tap"],["threshold-shown","canopy-decoder-failed","canopy-complete","canopy-complete"],["threshold-shown","canopy-decoder-failed","canopy-complete","entry-source-programmatic"]):
            with self.assertRaises(ValueError):e.gate(ledger(tags),110,111,112,113)
        with self.assertRaises(ValueError):e.gate(good,110,111,110.1,113)
        with self.assertRaises(ValueError):e.gate(good.replace(b"123\t10.10",b"124\t10.10"),110,111,112,113)
        final=good+b"\n"+ledger(["threshold-tap","threshold-ready","controls-enabled"],t0=15)
        self.assertEqual(e.final(good,final,110,114,114.5,116)["tapEpoch"],115)
        with self.assertRaises(ValueError):e.final(good,final,110,115.5,115.6,116)
        with self.assertRaises(ValueError):e.final(good,final.replace(b"canopy-decoder-failed",b"other"),110,114,114.5,116)
    def test_reference_separation_synthetic_not_native(self):
        rest=(REPO/p.REST).read_bytes();book=(REPO/p.BOOK).read_bytes()
        # Actual reference bytes, fabricated screenshot ONLY for classifier test.
        result=e.poster(screenshot(rest),rest,book)
        self.assertLessEqual(result["restMAE"],10);self.assertGreaterEqual(result["bookMAE"]-result["restMAE"],10)
        with self.assertRaises(ValueError):e.poster(screenshot(book),rest,book)
        for color in ((0,0,0),(255,255,255)):
            f=io.BytesIO();Image.new("RGB",e.PIXELS,color).save(f,format="PNG")
            with self.assertRaises(ValueError):e.poster(f.getvalue(),rest,book)
        with self.assertRaises(ValueError):e.poster(screenshot(rest),book,rest)
    def test_mock_host_ack_only_after_real_gate_contract(self):
        rest=(REPO/p.REST).read_bytes();book=(REPO/p.BOOK).read_bytes()
        for accepted,art in ((True,rest),(False,book)):
            with self.subTest(accepted=accepted),tempfile.TemporaryDirectory() as t:
                root=Path(t).resolve();uid="12345678-9abc-4def-8012-3456789abcde"
                appcid="12345678-9abc-4def-8012-3456789abcdf";runnercid="12345678-9abc-4def-8012-3456789abcd0"
                bundlecid="12345678-9abc-4def-8012-3456789abcd1";testcid="12345678-9abc-4def-8012-3456789abcd2"
                data=root/uid/"data";app=data/"Containers/Data/Application"/appcid;runner=data/"Containers/Data/Application"/runnercid
                folder=runner/"Documents"/("b02-canopy-"+testcid);folder.mkdir(parents=True);(app/"tmp").mkdir(parents=True)
                out=root/"out";out.mkdir();now=time.time();launch=now-2;request=now-.5
                (folder/"launch.json").write_text(json.dumps({"epoch":launch}))
                (folder/"gate.json").write_text(json.dumps({"epoch":request,"width":402,"height":874}))
                before="\n".join(f"123\t{i}\t{launch+i*.1}\t{tag}" for i,tag in enumerate(("threshold-shown","canopy-decoder-failed","canopy-complete"))).encode()
                source=app/"tmp/shelf-events.tsv";source.write_bytes(before)
                host=adapter.Host(REPO,uid,data,"1",launch-.1,out)
                def container(bundle):return (app,appcid) if bundle=="com.jin.duoreader" else (runner,runnercid)
                host.container=container;host.resource=lambda:bundlecid
                def shot(args,**kw):
                    self.assertEqual(args[:-1],["xcrun","simctl","io",uid,"screenshot","--display=1"])
                    Path(args[-1]).write_bytes(screenshot(art))
                    return sp.CompletedProcess(args,0)
                with patch.object(adapter.sp,"run",side_effect=shot):
                    if accepted:
                        result=host.accept(folder/"gate.json",types.SimpleNamespace(poll=lambda:None));self.assertEqual(result["pid"],123)
                        self.assertEqual(json.loads((folder/"gate.ack.json").read_text())["snapshotSHA256"],result["snapshotSHA256"])
                    else:
                        with self.assertRaises(ValueError):host.accept(folder/"gate.json",types.SimpleNamespace(poll=lambda:None))
                        self.assertFalse((folder/"gate.ack.json").exists())
if __name__=="__main__":unittest.main()
