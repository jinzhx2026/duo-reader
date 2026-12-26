"""Actual local shallow F04 distinct pretoolchain and exact one-path scope only."""
import os,re,subprocess as sp,tempfile,unittest
from pathlib import Path
import yaml
import generate as g

def git(repo,*a):return sp.check_output(['git','-C',str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,*paths):
    git(repo,'add',*paths);git(repo,'-c','user.name=Offline F04','-c','user.email=offline@example.invalid','commit','-qm',g.MESSAGE);return git(repo,'rev-parse','HEAD')
class Tests(unittest.TestCase):
    def test_real_exact_shallow_preflight(self):
        src=Path.cwd();parent=git(src,'rev-parse','HEAD');text=g.render(src,parent);wf=yaml.safe_load(text);job=wf['jobs']['verify'];steps=job['steps'];script=steps[0]['run']
        self.assertEqual(wf['on']['push']['paths'],[g.NEW]);self.assertEqual(wf['concurrency']['group'],'duo-d09-root-273');self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120);self.assertIn('!cancelled()',job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
        self.assertIn('python3 -B '+g.SENDER+'/run.py',script);self.assertNotIn('python3 -B ci/f04-native-receipt-draft/run.py --repo',script);self.assertIn('umask 077',script);self.assertIn('--depth=256',script);self.assertIn('F04 CIPHERTEXT SHA256',script)
        self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/'+g.PREFIX+'-transfer-${{ github.run_id }}/object.age');self.assertEqual(steps[1]['timeout-minutes'],3);self.assertEqual(steps[1]['id'],'transfer_ciphertext');self.assertIn('steps.transfer_ciphertext.outputs',steps[2]['env']['TRANSFER_DIGEST']);self.assertIn(g.PREFIX+'-failed-',steps[2]['run'])
        sp.run(['bash','-n'],input=script.encode(),check=True)
        with tempfile.TemporaryDirectory() as t:
            top=Path(t).resolve();local=top/'local';sp.run(['git','clone','--shared','--no-checkout',str(src),str(local)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);git(local,'checkout','--detach',parent);(local/g.NEW).write_text(text);head=commit(local,g.NEW);g.verify(local,parent,head)
            with self.assertRaises(Exception):g.render(local,head)
            body=script.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',local.as_uri())
            real=top/'real';real.mkdir(mode=0o700);alias=top/'alias';alias.symlink_to(real,target_is_directory=True)
            for depth,ok in ((256,True),(64,False)):
                with tempfile.TemporaryDirectory(dir=real) as d:
                    env={**os.environ,'RUNNER_TEMP':d,'GITHUB_SHA':head,'GITHUB_RUN_ID':'123','TMPDIR':str(alias)};env.pop('RUNNER_DEBUG',None);p=sp.run(['bash','-c',body.replace('--depth=256','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=360)
                    self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr)
                    if ok:self.assertEqual(p.stdout.count(' PASS exit=0'),5+len(g.REGRESSIONS));self.assertIn('F04 SOURCE REGRESSIONS OK',p.stdout);self.assertEqual(p.stderr,'')
            git(local,'reset','--hard',parent);(local/g.NEW).write_text(text);pin=local/g.SENDER/g.RECEIPT_FILE;pin.write_bytes(pin.read_bytes()+b'\n');bad=commit(local,g.NEW,g.SENDER+'/'+g.RECEIPT_FILE)
            with self.assertRaises(Exception):g.verify(local,parent,bad)
            with self.assertRaises(Exception):g.render(local,bad)
    def test_public_diagnostic_does_not_leak_raw(self):
        root=Path.cwd();parent=git(root,'rev-parse','HEAD');script=yaml.safe_load(g.render(root,parent))['jobs']['verify']['steps'][0]['run'];prefix=script.split('phase=REGRESSIONS\n',1)[1].split('run_regression FAILCLOSED ',1)[0]
        with tempfile.TemporaryDirectory() as t:
            path=Path(t).resolve();p=sp.run(['bash','-s'],input=('set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\ntemp='+str(path)+'\n'+prefix+"run_regression PROBE test.py bash -c 'echo RAW_PRIVATE_SENTINEL; echo RAW_PRIVATE_SENTINEL >&2; exit 7'\n").encode(),capture_output=True)
            self.assertEqual(p.returncode,7);self.assertIn(b'FAIL exit=7',p.stdout);self.assertNotIn(b'RAW_PRIVATE_SENTINEL',p.stdout+p.stderr)
if __name__=='__main__':unittest.main()
