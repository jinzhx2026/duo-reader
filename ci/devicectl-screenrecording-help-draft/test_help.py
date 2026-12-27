"""Offline exact source and synthetic fail-only age transport; no native invocation."""
import io,os,subprocess as sp,sys,tarfile,tempfile,types,unittest,zipfile
from pathlib import Path
import help as h
REPO=Path.cwd().resolve();COMMIT=h.git(REPO,'rev-parse','HEAD').decode().strip()
def module(path):
    raw=(REPO/path).read_bytes();m=types.ModuleType('test_'+Path(path).stem);m.__file__=str(REPO/path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
seal=module(h.SEAL);verify=module(h.VERIFY)
class Tests(unittest.TestCase):
    def make(self,d,helptext,rc=0,*,system='Darwin',arch='arm64',abort=False):
        out=Path(d).resolve()/'citation-proof';seen=[]
        def fake(argv):
            seen.append(tuple(argv))
            if len(seen)==1:return 0,'Xcode 27.3\nBuild version 27C47\n',''
            if len(seen)==2:return 0,'27.3\n',''
            if abort:raise sp.TimeoutExpired(argv,20)
            return rc,helptext,''
        r=h.run(REPO,out,execute=fake,system=system,arch=arch)
        self.assertEqual(seen,([] if system!='Darwin' or arch!='arm64' else [argv for _,argv in h.COMMANDS]))
        self.assertFalse(r['deviceCreated']);self.assertFalse(r['bootAttempted']);self.assertFalse(r['recordingAttempted']);self.assertFalse(r['fullEvidencePass'])
        return out,r
    def pack(self,out):
        s=io.BytesIO();seal.pack(out,s,'fail','1',COMMIT);wire=s.getvalue();self.assertEqual(verify.check_bundle(io.BytesIO(wire),'1',COMMIT,h.D09),'fail')
        with tarfile.open(fileobj=io.BytesIO(wire),mode='r:') as t:
            (out/'manifest.json').write_bytes(t.extractfile('manifest.json').read())
        return wire
    def test_leaf_parent_nonzero_timeout_and_wrong_host(self):
        for payload,rc,abort,stage in (('USAGE: devicectl device capture screenrecording [options]\n--arbitrary-observed-flag',0,False,'leaf-help-observed-review-required'),('USAGE: devicectl device capture <subcommand>\n  screenrecording',0,False,'help-returned-leaf-unproven'),('USAGE: devicectl device capture screenrecording',1,False,'blocked-help-command-failed'),('',0,True,'blocked-incomplete-help')):
            with self.subTest(stage=stage),tempfile.TemporaryDirectory() as d:
                out,r=self.make(d,payload,rc,abort=abort);self.assertEqual(r['stage'],stage);self.pack(out);self.assertEqual(h.classify(out,'1',COMMIT),stage)
        with tempfile.TemporaryDirectory() as d:
            out,r=self.make(d,'never',system='Linux');self.assertEqual(r['stage'],'blocked-incomplete-help');self.pack(out);self.assertEqual(h.classify(out,'1',COMMIT),r['stage'])
    def test_scope_old_receipt_and_tampered_command_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            out,r=self.make(d,'USAGE: devicectl device capture screenrecording [options]');self.pack(out)
            report=h.obj((out/'checks.json').read_bytes());report['kind']='duo-devicectl-capability-readonly';(out/'checks.json').write_bytes(h.jsonb(report));self.pack(out)
            with self.assertRaises(ValueError):h.classify(out,'1',COMMIT)
        with tempfile.TemporaryDirectory() as d:
            out,r=self.make(d,'USAGE: devicectl device capture screenrecording [options]');rows=[h.obj(x) for x in (out/'run.log').read_bytes().splitlines()];rows[2]['argv'][-1]='--device';(out/'run.log').write_bytes(b''.join(h.jsonb(x)+b'\n' for x in rows));self.pack(out)
            with self.assertRaises(ValueError):h.classify(out,'1',COMMIT)
        with tempfile.TemporaryDirectory() as d:
            out,r=self.make(d,'USAGE: devicectl device capture screenrecording [options]');self.pack(out)
            with self.assertRaises(ValueError):h.classify(out,'2',COMMIT)
            with self.assertRaises(ValueError):h.classify(out,'1',h.ACT)
    def test_real_synthetic_age_fail_transfer(self):
        age=os.environ.get('HELP_TEST_AGE');keygen=os.environ.get('HELP_TEST_AGE_KEYGEN')
        if not age or not keygen:self.skipTest('local synthetic age unavailable')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve();out,r=self.make(d,'USAGE: devicectl device capture screenrecording [options]');wire=self.pack(out)
            k=p/'synthetic.key';sp.run([keygen,'-o',str(k)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);recipient=sp.check_output([keygen,'-y',str(k)],text=True).strip();cipher=p/'object.age'
            sp.run([age,'--encrypt','--recipient',recipient,'-o',str(cipher)],input=wire,check=True,stderr=sp.DEVNULL)
            archive=p/'archive.zip'
            with zipfile.ZipFile(archive,'w') as z:z.write(cipher,'object.age')
            self.assertEqual(verify.verify(archive,h.sha(archive.read_bytes()),h.sha(cipher.read_bytes()),'d09','1',COMMIT,k,age,'jinzhx2026/duo-reader'),'fail')
            self.assertEqual(h.classify(out,'1',COMMIT),'leaf-help-observed-review-required')
if __name__=='__main__':unittest.main()
