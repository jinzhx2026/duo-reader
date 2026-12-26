"""Exact offline current-parent and depth256 provenance preflight; no Mac."""
import os,re,shutil,subprocess as sp,tempfile,unittest
from pathlib import Path
import yaml
import build_wiring as b

def git(repo,*args):return sp.check_output(['git','-C',str(repo),*args],stderr=sp.DEVNULL).decode().strip()
def commit(repo,*paths):
    git(repo,'add',*paths);git(repo,'-c','user.name=Offline DOCX','-c','user.email=offline@example.invalid','commit','--no-verify','-m',b.MESSAGE);return git(repo,'rev-parse','HEAD')
class Wiring(unittest.TestCase):
    def test_exact_current_parent_and_actual_shallow_preflight(self):
        root=Path.cwd();parent=git(root,'rev-parse','HEAD');text=b.render(parent);w=yaml.safe_load(text);job=w['jobs']['verify'];steps=job['steps'];script=steps[0]['run']
        self.assertEqual(w['on']['push']['paths'],[b.NEW]);self.assertEqual(w['concurrency']['group'],'duo-d09-root-273');self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],180);self.assertIn('!cancelled()',job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
        self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/d09-transfer/object.age');self.assertEqual(steps[1]['timeout-minutes'],3);self.assertIn('steps.transfer_ciphertext.outputs',steps[2]['env']['TRANSFER_DIGEST']);self.assertIn('test ! -e "$RUNNER_TEMP/d09-failed"',steps[2]['run'])
        self.assertEqual(script.count('ci/docx-provenance-native/private-run.sh'),3) # input pin + recipient grep + exact native call
        self.assertEqual(script.count('bash ci/docx-provenance-native/private-run.sh'),1);self.assertIn('ci/original_sample_table.py',script);self.assertIn('umask 077',script);self.assertIn('--depth=256',script)
        sp.run(['bash','-n'],input=script.encode(),check=True)
        body='set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\ntemp="$(cd .. && pwd -P)"\nbase='+parent+'\n'+script.split('base='+parent+'\n',1)[1].split('export DEVELOPER_DIR=',1)[0]
        with tempfile.TemporaryDirectory() as t:
            top=Path(t).resolve();local=top/'local';sp.run(['git','clone','--shared','--no-checkout',str(root),str(local)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);git(local,'checkout','--detach',parent);p=local/b.NEW;p.write_text(text);head=commit(local,b.NEW)
            try:
                os.chdir(local);b.verify(parent,head)
                with self.assertRaises(Exception):b.render(head)
                with self.assertRaises(Exception):b.render('HEAD')
            finally:os.chdir(root)
            for depth,ok in ((256,True),(128,False)):
                dest=top/('d'+str(depth));dest.mkdir();repo=dest/'repo';repo.mkdir();git(repo,'init','-q');git(repo,'-c','protocol.file.allow=always','fetch','-q','--no-tags','--depth='+str(depth),local.as_uri(),head);git(repo,'checkout','--detach','FETCH_HEAD')
                temp=dest/'real-tmp';temp.mkdir();alias=dest/'alias';alias.symlink_to(temp,target_is_directory=True)
                env={**os.environ,'TMPDIR':str(alias),'GITHUB_SHA':head};p=sp.run(['bash','-s'],cwd=repo,input=body.encode(),env=env,capture_output=True,timeout=300)
                self.assertEqual(p.returncode==0,ok,p.stdout.decode()[-4000:]+p.stderr.decode()[-1000:])
                if ok:self.assertEqual(p.stdout.decode().count(' PASS exit=0'),4);self.assertIn('CANDIDATE OK',p.stdout.decode());self.assertEqual(git(repo,'status','--short'),'')
            git(local,'reset','--hard',parent);p=local/b.NEW;p.write_text(text);pin=local/'ci/docx-provenance-native/private-run.sh';pin.write_bytes(pin.read_bytes()+b'\n');bad=commit(local,b.NEW,'ci/docx-provenance-native/private-run.sh')
            try:
                os.chdir(local)
                with self.assertRaises(Exception):b.verify(parent,bad)
                with self.assertRaises(Exception):b.render(bad)
            finally:os.chdir(root)
    def test_public_diagnostics_and_exact_cipher_marker(self):
        parent=git(Path.cwd(),'rev-parse','HEAD');text=b.render(parent);script=yaml.safe_load(text)['jobs']['verify']['steps'][0]['run']
        body=script.split('phase=REGRESSIONS\n',1)[1].split('run_regression NATIVE ',1)[0]
        with tempfile.TemporaryDirectory() as t:
            top=Path(t).resolve();top.chmod(0o700);base='set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\ntemp='+str(top)+'\n'+body
            p=sp.run(['bash','-s'],input=(base+"run_regression PROBE safe.py bash -c 'echo RAW_PRIVATE_SENTINEL; echo RAW_PRIVATE_SENTINEL >&2; exit 7'\n").encode(),capture_output=True);self.assertEqual(p.returncode,7);self.assertIn(b'FAIL exit=7',p.stdout);self.assertNotIn(b'RAW_PRIVATE_SENTINEL',p.stdout+p.stderr)
            transfer=top/'d09-transfer';transfer.mkdir();cipher=transfer/'object.age';cipher.write_bytes(b'age-encryption.org/v1\n-> X25519 synthetic');cipher.chmod(0o600)
            tail=script.split('phase=SEALED\n',1)[1]
            import hashlib
            digest=hashlib.sha256(cipher.read_bytes()).hexdigest()
            for result,marker,ok in (('pass','DOCX_PROVENANCE_NATIVE_pass',True),('fail','DOCX_PROVENANCE_NATIVE_fail',True),('pass','DOCX_PROVENANCE_NATIVE_fail',False)):
                prefix='set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\nrunner_temp='+str(top)+'\nresult='+result+'\nsealed=$(printf "SEALED %s\\n%s" '+digest+' '+marker+')\n'
                proc=sp.run(['bash','-s'],input=(prefix+tail).encode(),capture_output=True);self.assertEqual(proc.returncode==0,ok,proc.stdout.decode()+proc.stderr.decode())
                if result=='fail':self.assertTrue((top/'d09-failed').exists());(top/'d09-failed').unlink()
if __name__=='__main__':unittest.main()
