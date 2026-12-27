"""Actual local shallow prequit workflow regressions; no external runner."""
import os,subprocess as sp,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
def git(repo,*a):return sp.check_output(['git','-C',str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,*paths,message=g.MESSAGE):
 git(repo,'add',*paths);git(repo,'-c','user.name=Offline EPUB prequit','-c','user.email=offline@example.invalid','commit','-qm',message);return git(repo,'rev-parse','HEAD')
class Tests(unittest.TestCase):
 def test_exact_one_original_and_terminal_scope(self):
  src=Path.cwd();parent=git(src,'rev-parse','HEAD');raw,pins,counts=g.render(src,parent);wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];script=steps[0]['run']
  self.assertEqual(wf['on']['push']['paths'],[g.NEW]);self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120);self.assertIn('!cancelled()',job['if']);self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(parent,job['if'])
  self.assertEqual(len(pins),106);self.assertEqual(pins[g.TEMPLATE],g.TEMPLATE_SHA);self.assertTrue({g.FAILED,g.BOUNDARY_FREEZE,g.WITNESS_FREEZE,g.RECEIPT_FREEZE}<=set(counts));self.assertLessEqual(max(counts.values())+1,512)
  self.assertIn('--depth=512',script);self.assertIn('umask 077',script);self.assertIn('BOOT-POLICY',script);self.assertIn('BOOT-RECEIPT',script);self.assertIn('PREQUIT-WITNESS',script);self.assertIn('PREQUIT-RECEIPT',script);self.assertIn('AGE-ROUNDTRIP '+g.RECEIPT,script)
  self.assertIn('python3 -B '+g.RECEIPT+'/run.py --repo',script);self.assertNotIn(g.OLD_RECEIPT+'/run.py --repo',script);self.assertIn('EPUB16 PREQUIT CIPHERTEXT SHA256',script)
  self.assertEqual(steps[1]['with']['name'],'epub16-prequit-original-v1-${{ github.run_id }}');self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/epub16-prequit-transfer-${{ github.run_id }}/object.age');self.assertEqual(steps[1]['timeout-minutes'],3);self.assertEqual(steps[1]['with']['compression-level'],0)
  self.assertIn('steps.transfer_ciphertext.outputs',steps[2]['env']['TRANSFER_DIGEST']);self.assertIn('epub16-prequit-transfer-$GITHUB_RUN_ID/failed',steps[2]['run'])
  sp.run(['bash','-n'],input=script.encode(),check=True)
 def test_actual_shallow_and_scope_negative(self):
  src=Path.cwd();parent=git(src,'rev-parse','HEAD');raw,_,_=g.render(src,parent);script=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run']
  with tempfile.TemporaryDirectory() as d:
   top=Path(d).resolve();repo=top/'repo';sp.run(['git','clone','--shared','--no-checkout',str(src),str(repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);git(repo,'checkout','--detach',parent)
   (repo/g.NEW).write_text(raw);head=commit(repo,g.NEW);g.verify(repo,parent,head)
   with self.assertRaises(ValueError):g.render(repo,head)
   body=script.split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',repo.as_uri())
   real=top/'real';real.mkdir(mode=0o700);alias=top/'alias';alias.symlink_to(real,target_is_directory=True)
   for dep,ok in ((512,True),(64,False)):
    with tempfile.TemporaryDirectory(dir=real) as t:
     env={**os.environ,'RUNNER_TEMP':t,'GITHUB_SHA':head,'GITHUB_RUN_ID':'123','TMPDIR':str(alias),'RECIPIENT':'age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'}
     for name in ('RUNNER_DEBUG','EPUB16_TEST_AGE','EPUB16_TEST_AGE_KEYGEN'):env.pop(name,None)
     p=sp.run(['bash','-c',body.replace('--depth=512','--depth='+str(dep))],env=env,text=True,capture_output=True,timeout=360)
     self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr)
     if ok:self.assertEqual(p.stdout.count(' PASS exit=0'),14);self.assertIn('EPUB16 SOURCE REGRESSIONS OK',p.stdout);self.assertIn('CANDIDATE OK',p.stdout);self.assertEqual(p.stderr,'')
     else:self.assertNotIn('EPUB16 SOURCE REGRESSIONS OK',p.stdout)
   git(repo,'reset','--hard',parent);(repo/g.NEW).write_text(raw);pin=repo/g.RECEIPT/'receipt.py';pin.write_bytes(pin.read_bytes()+b'\n');mixed=commit(repo,g.NEW,g.RECEIPT+'/receipt.py')
   with self.assertRaises(ValueError):g.verify(repo,parent,mixed)
   with self.assertRaises(ValueError):g.render(repo,mixed)
   git(repo,'reset','--hard',parent);(repo/g.NEW).write_text(raw);wrong=commit(repo,g.NEW,message='wrong trigger')
   with self.assertRaises(ValueError):g.verify(repo,parent,wrong)
   git(repo,'reset','--hard',parent);p=repo/g.NEW;p.write_text(raw);p.chmod(0o755);wrongmode=commit(repo,g.NEW)
   with self.assertRaises(ValueError):g.verify(repo,parent,wrongmode)
   git(repo,'reset','--hard',parent);extra=repo/g.WITNESS/'additional';extra.write_text('unexpected');drift=commit(repo,g.WITNESS+'/additional')
   with self.assertRaises(ValueError):g.render(repo,drift)
 def test_public_diagnostics_hide_raw(self):
  root=Path.cwd();raw,_,_=g.render(root,git(root,'rev-parse','HEAD'));script=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];prefix=script.split('phase=REGRESSIONS\n',1)[1].split('run_regression D09 ',1)[0]
  with tempfile.TemporaryDirectory() as d:
   p=sp.run(['bash','-s'],input=('set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\ntemp='+str(Path(d).resolve())+'\n'+prefix+"run_regression PROBE test.py bash -c 'echo RAW_PRIVATE_SENTINEL; echo RAW_PRIVATE_SENTINEL >&2; exit 7'\n").encode(),capture_output=True)
   self.assertEqual(p.returncode,7);self.assertIn(b'FAIL exit=7',p.stdout);self.assertNotIn(b'RAW_PRIVATE_SENTINEL',p.stdout+p.stderr)
if __name__=='__main__':unittest.main()
