"""Actual local shallow F05 boot-policy outer preflight only."""
import os,subprocess as sp,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
def git(repo,*a):return sp.check_output(['git','-C',str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,*paths):git(repo,'add',*paths);git(repo,'-c','user.name=Offline F05','-c','user.email=offline@example.invalid','commit','-qm',g.MESSAGE);return git(repo,'rev-parse','HEAD')
class Tests(unittest.TestCase):
    def test_exact_actual_shallow_and_one_case_private_path(self):
        src=Path.cwd();parent=git(src,'rev-parse','HEAD');raw,pins,counts=g.render(src,parent);wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];script=steps[0]['run']
        self.assertEqual(wf['on']['push']['paths'],[g.NEW]);self.assertEqual(wf['concurrency']['group'],'duo-d09-root-273');self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120)
        self.assertIn('!cancelled()',job['if']);self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn('python3 -B '+g.RECEIPT+'/run.py',script)
        self.assertNotIn('test_actual_pure_swift_route_fixture',script);self.assertIn('test_read_only_semantic_selection_and_fresh_check',script);self.assertIn('umask 077',script);self.assertIn('--depth=512',script)
        self.assertIn('F05 DIRECT BOOT POLICY CIPHERTEXT SHA256',script);self.assertIn('F05_TEST_AGE_KEYGEN',script);self.assertIn('BOOT-POLICY',script);self.assertIn('BOOT-RECEIPT ' + g.RECEIPT,script);self.assertNotIn(g.OLD_RECEIPT+'/run.py --repo',script)
        self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/f05boot-transfer-${{ github.run_id }}/object.age');self.assertEqual(steps[1]['timeout-minutes'],3);self.assertEqual(steps[1]['id'],'transfer_ciphertext');self.assertIn('steps.transfer_ciphertext.outputs',steps[2]['env']['TRANSFER_DIGEST'])
        self.assertEqual(len(pins),179);self.assertEqual(pins[g.TEMPLATE],g.TEMPLATE_SHA);self.assertEqual(pins[g.EPUB_HELPER],g.EPUB_SHA);self.assertTrue({g.FAILED,g.BOOT_FREEZE,g.RECEIPT_FREEZE,g.EPUB_FREEZE}<=set(counts));self.assertLess(max(counts.values()),512);self.assertEqual(wf['permissions'],{});self.assertEqual(steps[1]['with']['name'],'f05-direct-topic-boot-policy-v1-${{ github.run_id }}');self.assertIn('f05boot-failed-',steps[2]['run']);self.assertIn('f05boot-transfer-',steps[3]['run'])
        sp.run(['bash','-n'],input=script.encode(),check=True)
        with tempfile.TemporaryDirectory() as d:
            top=Path(d).resolve();repo=top/'repo';sp.run(['git','clone','--shared','--no-checkout',str(src),str(repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);git(repo,'checkout','--detach',parent)
            (repo/g.NEW).write_text(raw);head=commit(repo,g.NEW);g.verify(repo,parent,head)
            with self.assertRaises(ValueError):g.render(repo,head)
            body=script.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',repo.as_uri())
            real=top/'real';real.mkdir(mode=0o700);alias=top/'alias';alias.symlink_to(real,target_is_directory=True)
            fake=top/'fake-bin';fake.mkdir();sentinel=top/'SWIFT_WAS_RUN';swift=fake/'swiftc';swift.write_text("#!/bin/sh\ntouch '"+str(sentinel)+"'\nexit 97\n");swift.chmod(0o700)
            for depth,ok in ((512,True),(64,False)):
                with tempfile.TemporaryDirectory(dir=real) as t:
                    env={**os.environ,'RUNNER_TEMP':t,'GITHUB_SHA':head,'GITHUB_RUN_ID':'123','TMPDIR':str(alias),'PATH':str(fake)+':'+os.environ['PATH']};env.pop('RUNNER_DEBUG',None)
                    p=sp.run(['bash','-c',body.replace('--depth=512','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=360)
                    self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr);self.assertFalse(sentinel.exists(),'no native/Swift host execution before toolchain')
                    if ok:self.assertEqual(p.stdout.count(' PASS exit=0'),4);self.assertIn('F05 DIRECT SOURCE REGRESSIONS OK',p.stdout);self.assertEqual(p.stderr,'')
                    else:self.assertNotIn('F05 DIRECT SOURCE REGRESSIONS OK',p.stdout)
            git(repo,'reset','--hard',parent);(repo/g.NEW).write_text(raw);pin=repo/g.RECEIPT/'receipt.py';pin.write_bytes(pin.read_bytes()+b'\n');mixed=commit(repo,g.NEW,g.RECEIPT+'/receipt.py')
            with self.assertRaises(ValueError):g.verify(repo,parent,mixed)
            with self.assertRaises(ValueError):g.render(repo,mixed)
            git(repo,'reset','--hard',parent);p=repo/g.NEW;p.write_text(raw);p.chmod(0o755);wrong=commit(repo,g.NEW)
            with self.assertRaises(ValueError):g.verify(repo,parent,wrong)
            git(repo,'reset','--hard',parent);p=repo/g.NEW;p.write_text(raw);git(repo,'add',g.NEW);git(repo,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','wrong trigger');wrong=git(repo,'rev-parse','HEAD')
            with self.assertRaises(ValueError):g.verify(repo,parent,wrong)
            git(repo,'reset','--hard',parent);p=repo/g.BOOT/'extra';p.write_text('unexpected');drift=commit(repo,g.BOOT+'/extra')
            with self.assertRaises(ValueError):g.render(repo,drift)
    def test_public_regression_diagnostics_no_raw(self):
        src=Path.cwd();raw,_,_=g.render(src,git(src,'rev-parse','HEAD'));script=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];prefix=script.split('phase=SOURCE_STATIC\n',1)[1].split('run_regression STATIC',1)[0]
        with tempfile.TemporaryDirectory() as d:
            p=sp.run(['bash','-s'],input=('set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\ntemp='+str(Path(d).resolve())+'\n'+prefix+"run_regression PROBE test.py bash -c 'echo RAW_PRIVATE_SENTINEL; echo RAW_PRIVATE_SENTINEL >&2; exit 7'\n").encode(),capture_output=True)
            self.assertEqual(p.returncode,7);self.assertIn(b'FAIL exit=7',p.stdout);self.assertNotIn(b'RAW_PRIVATE_SENTINEL',p.stdout+p.stderr)
if __name__=='__main__':unittest.main()
