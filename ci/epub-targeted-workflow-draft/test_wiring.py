"""Actual local shallow exact outer regression, no native or external service."""
import os,subprocess as sp,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
def git(repo,*a):return sp.check_output(['git','-C',str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,*paths):
    git(repo,'add',*paths);git(repo,'-c','user.name=Offline target','-c','user.email=offline@example.invalid','commit','-qm',g.MESSAGE);return git(repo,'rev-parse','HEAD')
class Tests(unittest.TestCase):
    def test_actual_exact_shallow_pretoolchain(self):
        src=Path.cwd();parent=git(src,'rev-parse','HEAD');raw,depth=g.render(src,parent);wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];script=steps[0]['run']
        self.assertEqual(wf['on']['push']['paths'],[g.NEW]);self.assertEqual(wf['concurrency']['group'],'duo-d09-root-273');self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120);self.assertIn('!cancelled()',job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
        self.assertIn('python3 -B '+g.RECEIPT+'/run.py',script);self.assertNotIn('ci/d09/seal.py "$result"',script);self.assertIn('umask 077',script);self.assertIn('--depth='+str(depth),script);self.assertIn('EPUB16 CIPHERTEXT SHA256',script);self.assertIn('AGE-ROUNDTRIP',script)
        self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/epub16-transfer-${{ github.run_id }}/object.age');self.assertEqual(steps[1]['timeout-minutes'],3);self.assertEqual(steps[1]['id'],'transfer_ciphertext');self.assertIn('steps.transfer_ciphertext.outputs',steps[2]['env']['TRANSFER_DIGEST']);self.assertIn('/failed',steps[2]['run'])
        sp.run(['bash','-n'],input=script.encode(),check=True)
        with tempfile.TemporaryDirectory() as d:
            top=Path(d).resolve();repo=top/'repo';sp.run(['git','clone','--shared','--no-checkout',str(src),str(repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);git(repo,'checkout','--detach',parent)
            (repo/g.NEW).write_text(raw);head=commit(repo,g.NEW);g.verify(repo,parent,head)
            with self.assertRaises(ValueError):g.render(repo,head)
            body=script.split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',repo.as_uri())
            real=top/'real';real.mkdir(mode=0o700);alias=top/'alias';alias.symlink_to(real,target_is_directory=True)
            for dep,ok in ((depth,True),(64,False)):
                with tempfile.TemporaryDirectory(dir=real) as t:
                    env={**os.environ,'RUNNER_TEMP':t,'GITHUB_SHA':head,'GITHUB_RUN_ID':'123','TMPDIR':str(alias),'RECIPIENT':'age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'};env.pop('RUNNER_DEBUG',None)
                    # Local official age test can be run explicitly separately.
                    env.pop('EPUB16_TEST_AGE',None);env.pop('EPUB16_TEST_AGE_KEYGEN',None)
                    p=sp.run(['bash','-c',body.replace('--depth='+str(depth),'--depth='+str(dep))],env=env,text=True,capture_output=True,timeout=360)
                    self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr)
                    if ok:self.assertEqual(p.stdout.count(' PASS exit=0'),len(g.TESTS));self.assertIn('EPUB16 SOURCE REGRESSIONS OK',p.stdout);self.assertIn('CANDIDATE OK',p.stdout);self.assertEqual(p.stderr,'')
                    else:self.assertNotIn('EPUB16 SOURCE REGRESSIONS OK',p.stdout)
            git(repo,'reset','--hard',parent);(repo/g.NEW).write_text(raw);pin=repo/g.TARGET/'target.py';pin.write_bytes(pin.read_bytes()+b'\n');mixed=commit(repo,g.NEW,g.TARGET+'/target.py')
            with self.assertRaises(ValueError):g.verify(repo,parent,mixed)
            with self.assertRaises(ValueError):g.render(repo,mixed)
    def test_public_diagnostics_hide_raw(self):
        root=Path.cwd();raw,_=g.render(root,git(root,'rev-parse','HEAD'));script=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];prefix=script.split('phase=REGRESSIONS\n',1)[1].split('run_regression D09 ',1)[0]
        with tempfile.TemporaryDirectory() as d:
            p=sp.run(['bash','-s'],input=('set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\ntemp='+str(Path(d).resolve())+'\n'+prefix+"run_regression PROBE test.py bash -c 'echo RAW_PRIVATE_SENTINEL; echo RAW_PRIVATE_SENTINEL >&2; exit 7'\n").encode(),capture_output=True)
            self.assertEqual(p.returncode,7);self.assertIn(b'FAIL exit=7',p.stdout);self.assertNotIn(b'RAW_PRIVATE_SENTINEL',p.stdout+p.stderr)
if __name__=='__main__':unittest.main()
