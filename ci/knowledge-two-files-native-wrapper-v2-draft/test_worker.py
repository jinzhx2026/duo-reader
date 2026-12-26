"""Actual synthetic corrected K2 pack-worker→age; no native/content/key."""
import io,json,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import outer as o
import pack_worker as w
ROOT=Path.cwd().resolve();WORKER=Path(__file__).resolve().with_name('pack_worker.py')
class Worker(unittest.TestCase):
    def fixture(self):
        commit=sp.check_output(['git','rev-parse','HEAD'],text=True).strip();adapter=w.load(ROOT,commit);r,v=adapter.load(ROOT,commit)
        path=ROOT/'ci/knowledge-two-files-structural-receipt-draft/test_receipt.py';raw=path.read_bytes();self.assertEqual(o.sha(raw),'b45b87d347934b44a2954f4b3dfc7feb22678f6895ecdd1ea513de8aa9295031')
        text=raw.decode().replace('import receipt as r\n','');line="REPO=Path.cwd().resolve();RUN='987654321';COMMIT=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()";self.assertEqual(text.count(line),1);text=text.replace(line,'')
        ns=dict(__name__='k2_wrapper_v2_synthetic_fixture',REPO=ROOT,RUN='1234567',COMMIT=commit,r=r);exec(compile(text,str(path),'exec'),ns)
        fixture=ns['Receipt']('test_exact_private_round_trip_and_negative_transport');self.addCleanup(fixture.doCleanups);out,udid=fixture.fixture()
        self.assertEqual(json.loads((out/'state-evidence/integration.json').read_bytes())['schema'],'K2-STATE-3')
        return adapter,out,udid,commit
    def test_corrected_receiver_and_actual_age_reject_changed_prefix(self):
        adapter,out,udid,commit=self.fixture();run='1234567'
        # Synthetic canonical stream is used only in-memory, with exact v2
        # receiver; real native workflow would use private authenticated age.
        stream=io.BytesIO();manifest=adapter.pack(ROOT,out,stream,run=run,commit=commit,udid=udid);self.assertEqual(manifest['version'],'K2-STRUCTURAL-2')
        with tempfile.TemporaryDirectory() as t:
            result=adapter.receive(ROOT,io.BytesIO(stream.getvalue()),Path(t).resolve(),run=run,commit=commit,udid=udid);self.assertEqual(result['semanticReplay'],'verified');self.assertEqual(result['visualReview'],'not-evaluated')
        age=ROOT.parent/'tools-local/age/age'
        if not age.is_file():self.skipTest('authorized local age unavailable; v2 synthetic replay passed')
        self.assertEqual(sp.check_output([str(age),'--version'],text=True).strip(),'v1.3.1')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();root.chmod(0o700);folder=root/'boundary';transfer=root/'transfer';transfer.mkdir(mode=0o700);cancel=o.Cancel()
            import time
            o.init(ROOT,folder,time.monotonic(),run,commit,cancel)
            left=[sys.executable,'-I','-B',str(WORKER),'--repo',str(ROOT),'--out',str(out),'--run',run,'--commit',commit,'--udid',udid]
            digest=o.seal(folder,transfer,run,commit,udid,left,age,cancel)
            self.assertEqual(o.guard(folder,transfer,run,commit,cancel),digest)
            state=o.read(folder/'transfer.json');self.assertEqual((state['receiptVersion'],state['stateSchema'],state['result']),('K2-STRUCTURAL-2','K2-STATE-3','structural-only'))
            self.assertTrue((transfer/'object.age').is_file())
            # Coherently rehash modified prior callback timestamp exactly as
            # the former checker accepted. No actual age artifact survives.
            stage=out/'state-evidence/02-epub-export-confirmed';p=stage/'state.json';original=p.read_bytes();ack=stage/'ack.json';old_ack=ack.read_bytes();meta=json.loads(original);row=meta['callbacks'][0];row['time']=(meta['since']+row['time'])/2
            raw=o.canonical(meta);p.write_bytes(raw);a=json.loads(old_ack);a['stateSHA256']=o.sha(raw);ack.write_bytes(o.canonical(a))
            with self.assertRaisesRegex(ValueError,'previous ACKed callback rows changed'):adapter.pack(ROOT,out,io.BytesIO(),run=run,commit=commit,udid=udid)
            folder2=root/'boundary2';transfer2=root/'transfer2';transfer2.mkdir(mode=0o700);o.init(ROOT,folder2,time.monotonic(),run,commit,cancel)
            with self.assertRaises(RuntimeError):o.seal(folder2,transfer2,run,commit,udid,left,age,cancel)
            self.assertEqual(list(transfer2.iterdir()),[]);self.assertFalse((folder2/'transfer.json').exists())
            # Restore exact bytes, then independently reject missing ACK.
            p.write_bytes(original);ack.write_bytes(old_ack);(out/'state-evidence/13-txt_reader/ack.bin').unlink()
            folder3=root/'boundary3';transfer3=root/'transfer3';transfer3.mkdir(mode=0o700);o.init(ROOT,folder3,time.monotonic(),run,commit,cancel)
            with self.assertRaises(RuntimeError):o.seal(folder3,transfer3,run,commit,udid,left,age,cancel)
            self.assertEqual(list(transfer3.iterdir()),[])
if __name__=='__main__':unittest.main()
