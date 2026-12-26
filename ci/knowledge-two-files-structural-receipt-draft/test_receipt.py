"""Synthetic metadata-only transport tests; all actual native APIs remain unused."""
import io,json,os,subprocess as sp,tempfile,unittest,time
from pathlib import Path
from unittest.mock import patch
import receipt as r
REPO=Path.cwd().resolve();RUN='987654321';COMMIT=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
class Receipt(unittest.TestCase):
    def fixture(self):
        rev=r.modules(REPO,COMMIT);state,comp,_=rev.bound(REPO);g=rev.generated
        old=REPO/'ci/knowledge-two-files-state-evidence-draft/test_state_evidence.py';raw=old.read_bytes()
        self.assertEqual(r.sha(raw),'0d452cfcafe592deff8a0cb5dcff26a2dedf823d3a981a486346afa9d1b494ac')
        text=raw.decode();start='REPO=Path(sys.argv.pop(1)).resolve()';end='\nclass Offline('
        intro=text.index(start);finish=text.index(end,intro);text=text[:intro]+text[finish:]
        text=text.replace('import compose\nimport state_evidence as e\n','')
        tail='        res=compose.evaluate_with_state(REPO,self.out,commit=commit,expected_udid=phone["udid"],original_gate_path=ORIGINAL)'
        self.assertEqual(text.count(tail),1);text=text[:text.index(tail)]+'        return commit,phone,events\n'
        ns=dict(__name__='k2_receipt_synthetic_fixture',REPO=REPO,ORIGINAL=REPO/comp.ORIGINAL,compose=comp,e=state)
        exec(compile(text,str(old),'exec'),ns)
        fixture=ns['Offline']('test_original_wrapper_synthetic_metadata_only');self.addCleanup(fixture.doCleanups);fixture.setUp();commit,phone,events=fixture.test_original_wrapper_synthetic_metadata_only();self.assertEqual(commit,COMMIT)
        primitives=g.load(REPO);audit=primitives.load_audit(REPO);created=events[0]
        plists={p:primitives.blob(audit.canonical(v)) for p,v in audit.EXPECTED.items()};pbx=primitives.blob(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;')
        source_sha=r.sha((fixture.out/'source-manifest.json').read_bytes())
        for i,name in enumerate((g.PRE,g.POST),1):
            value=dict(version=g.FORMAT,stage=g.STAGES[name],sourceManifestSHA256=source_sha,projectSpecSHA256=primitives.SPEC,created=created,stageEpoch=created['epoch']+i*.1,plists=plists,pbx=pbx)
            p=fixture.out/name;p.write_bytes(g.canonical(value));p.chmod(0o600)
        # Existing synthetic helper creates ledger/movie under caller's umask.
        for p in fixture.out.iterdir():
            if p.is_file():p.chmod(0o600)
        return fixture.out,phone['udid']
    def receive(self,raw,udid,run=RUN):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t).resolve();os.chmod(out,0o700)
            return r.receive(REPO,io.BytesIO(raw),out,run=run,commit=COMMIT,udid=udid)
    def test_exact_private_round_trip_and_negative_transport(self):
        out,udid=self.fixture();stream=io.BytesIO();m=r.pack(REPO,out,stream,run=RUN,commit=COMMIT,udid=udid);raw=stream.getvalue()
        self.assertEqual(m['version'],r.VERSION);self.assertEqual(m['result'],'structural-only');self.assertEqual(m['scope'],r.SCOPE);self.assertEqual(m['visualReview'],'not-evaluated');self.assertNotIn('native-pass',str(m))
        result=self.receive(raw,udid);self.assertEqual(result['semanticReplay'],'verified');self.assertEqual(result['visualReview'],'not-evaluated');self.assertEqual(result['manifest'],m)
        with self.assertRaisesRegex(ValueError,'trailing'):self.receive(raw+b'X',udid)
        with self.assertRaisesRegex(ValueError,'manifest identity'):self.receive(raw,udid,run='123')
        wrong=bytearray(raw);wrong[0]=ord('X')
        with self.assertRaises((ValueError,r.tarfile.HeaderError)):self.receive(bytes(wrong),udid)
        # Valid header with a different exact path cannot reach extraction.
        size=r.tarfile.TarInfo.frombuf(raw[:r.BLOCK],encoding='ascii',errors='strict').size
        with self.assertRaisesRegex(ValueError,'unexpected or unsafe'):self.receive(r.header('../escape',size)+raw[r.BLOCK:],udid)
        with self.assertRaisesRegex(ValueError,'truncated'):self.receive(raw[:-1],udid)
        # Metadata identity is checked after the full canonical stream, before replay.
        tampered=bytearray(raw);needle=b'"run":"'+RUN.encode()+b'"';idx=raw.rfind(needle);self.assertGreater(idx,0);tampered[idx+len(b'"run":"')]=ord('8')
        with self.assertRaisesRegex(ValueError,'manifest identity'):self.receive(bytes(tampered),udid)
    def test_missing_or_changed_private_state_refuses_pack(self):
        out,udid=self.fixture();p=out/'state-evidence/13-txt_reader/ack.bin';p.unlink();stream=io.BytesIO()
        with self.assertRaises(FileNotFoundError):r.pack(REPO,out,stream,run=RUN,commit=COMMIT,udid=udid)
        self.assertEqual(stream.getvalue(),b'')
    def test_failure_only_marker_refuses_positive(self):
        out,udid=self.fixture();(out/'failure.json').write_text('{}');stream=io.BytesIO()
        with self.assertRaisesRegex(ValueError,'unexpected or missing structural proof inventory'):r.pack(REPO,out,stream,run=RUN,commit=COMMIT,udid=udid)
        self.assertEqual(stream.getvalue(),b'')
    def test_bad_permissions_and_symlink_refuse(self):
        out,udid=self.fixture();p=out/'decoder.json';p.chmod(0o644)
        with self.assertRaisesRegex(ValueError,'unsafe private evidence'):r.pack(REPO,out,io.BytesIO(),run=RUN,commit=COMMIT,udid=udid)
        p.chmod(0o600);raw=p.read_bytes();p.unlink();target=out/'build.log';target.write_bytes(raw);p.symlink_to(target)
        with self.assertRaisesRegex(ValueError,'unsafe private evidence path'):r.pack(REPO,out,io.BytesIO(),run=RUN,commit=COMMIT,udid=udid)
if __name__=='__main__':unittest.main()
