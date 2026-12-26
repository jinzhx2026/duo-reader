"""Actual offline bounded depth workflow input and all source suites; no Mac/remote."""
import os,re,shutil,subprocess as sp,tempfile,unittest
from pathlib import Path
import yaml
import build_wiring as b

def git(repo,*args):return sp.check_output(['git','-C',str(repo),*args],stderr=sp.DEVNULL).decode().strip()
def commit(repo,*paths):
    git(repo,'add',*paths);git(repo,'-c','user.name=Offline K2','-c','user.email=offline@example.invalid','commit','--no-verify','-m',b.MESSAGE);return git(repo,'rev-parse','HEAD')
class Wiring(unittest.TestCase):
    def test_render_exact_activation_and_real_shallow_source_preflight(self):
        src=Path.cwd();parent=git(src,'rev-parse','HEAD');text=b.render(parent);wf=yaml.safe_load(text);job=wf['jobs']['verify'];steps=job['steps']
        self.assertEqual(wf['on']['push']['paths'],[b.NEW]);self.assertEqual(wf['concurrency']['group'],'duo-d09-root-273');self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],180);self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn('!cancelled()',job['if'])
        self.assertEqual(steps[1]['id'],'transfer_admit');self.assertEqual(steps[2]['timeout-minutes'],3);self.assertIn('steps.transfer_admit.outputs.allowed',steps[2]['if']);self.assertEqual(steps[2]['with']['path'],'${{ runner.temp }}/k2-v3-private/transfer/object.age');self.assertIn('steps.transfer_ciphertext.outputs',steps[3]['env']['TRANSFER_DIGEST']);self.assertIn(b.OUTER_SHA,steps[1]['run']);self.assertIn(b.OUTER_SHA,steps[3]['run'])
        script=steps[0]['run'];self.assertIn('umask 077',script);self.assertIn('K2 V3 STRUCTURAL ONLY; VISUAL NOT EVALUATED',script);self.assertIn(b.WRAP+'/run.py',script);self.assertNotIn('d09_original_gate.py --case',script);self.assertNotIn('coordinator.py run-disposable',script);depth=256 if max(b.exact_parent(parent)[0].values())+1<=256 else 512;self.assertIn('--depth='+str(depth),script);self.assertIn('STRUCTURAL\\ COVERAGE\\ SEALED',script);self.assertIn('LOGNAME="$account"',script);self.assertIn('age-v1.3.1-darwin-arm64.tar.gz',script)
        body='set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\ntemp="$(cd .. && pwd -P)"\nbase='+parent+'\n'+script.split('base='+parent+'\n',1)[1].split('export DEVELOPER_DIR=',1)[0]
        age_block='run_regression AGE-PIPE '+script.split('run_regression AGE-PIPE ',1)[1].split('phase=NATIVE',1)[0]
        age=src.parent/'tools-local/age/age';actual_age=age.is_file()
        if actual_age:self.assertEqual(sp.check_output([str(age),'--version'],text=True).strip(),'v1.3.1')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();local=root/'local';sp.run(['git','clone','--shared','--no-checkout',str(src),str(local)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);git(local,'checkout','--detach',parent);p=local/b.NEW;p.write_text(text);head=commit(local,b.NEW)
            self.assertEqual(git(local,'diff','--name-only',parent,head),b.NEW)
            try:
                os.chdir(local);b.verify(parent,head)
                with self.assertRaises(Exception):b.render(head)
                with self.assertRaises(Exception):b.render('HEAD')
            finally:os.chdir(src)
            for depth,ok in ((depth,True),(128,False),(64,False)):
                dest=root/('depth'+str(depth));dest.mkdir(mode=0o700);repo=dest/'repo';repo.mkdir();git(repo,'init','-q');git(repo,'-c','protocol.file.allow=always','fetch','-q','--no-tags','--depth='+str(depth),local.as_uri(),head);git(repo,'checkout','--detach','FETCH_HEAD')
                if actual_age and ok:
                    target=dest/'tools-local/age/age';target.parent.mkdir(parents=True,mode=0o700);shutil.copyfile(age,target);target.chmod(0o700)
                tmp=dest/'actual-tmp';tmp.mkdir();alias=dest/'alias-tmp';alias.symlink_to(tmp,target_is_directory=True)
                env={**os.environ,'TMPDIR':str(alias),'GITHUB_SHA':head};proc=sp.run(['bash','-s'],cwd=repo,input=(body+(age_block if ok and actual_age else '')).encode(),env=env,capture_output=True,timeout=300)
                self.assertEqual(proc.returncode==0,ok,proc.stdout.decode()[-4500:]+proc.stderr.decode()[-1000:])
                if ok:
                    observed=proc.stdout.decode();self.assertEqual(observed.count(' PASS exit=0'),15 if actual_age else 13);self.assertIn('K2 V3 SOURCE REGRESSIONS OK',observed);self.assertEqual(git(repo,'status','--short'),'')
                    if actual_age:self.assertIn('K2 V3 AGE REGRESSIONS OK',observed)
            # Existing source tamper or mixed activation cannot render or verify.
            git(local,'reset','--hard',parent);p=local/b.NEW;p.write_text(text);pin=local/b.EXTRAS[-1];pin.write_bytes(pin.read_bytes()+b'\n');bad=commit(local,b.NEW,b.EXTRAS[-1]);
            try:
                os.chdir(local)
                with self.assertRaises(Exception):b.verify(parent,bad)
                with self.assertRaises(Exception):b.render(bad)
            finally:os.chdir(src)
    def test_adaptive_bounded_history_and_old_workflow_rejection(self):
        src=Path.cwd();parent=git(src,'rev-parse','HEAD')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();local=root/'local';sp.run(['git','clone','--shared','--no-checkout',str(src),str(local)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            git(local,'checkout','--detach',parent);git(local,'config','user.name','Offline K2');git(local,'config','user.email','offline@example.invalid')
            try:
                os.chdir(local)
                counts=b.exact_parent(parent)[0];distance=max(counts.values())-1;tree=git(local,'rev-parse',parent+'^{tree}')
                def advance(ref,n):
                    for i in range(n):ref=git(local,'commit-tree',tree,'-p',ref,'-m','Synthetic bounded ancestry '+str(i))
                    return ref
                # Just cross 256 boundary without any source changes.
                later=advance(parent,max(0,255-distance));git(local,'checkout','--detach',later)
                raw=b.render(later);self.assertIn('--depth=512',raw)
                child=advance(later,1)
                for depth,ok in ((512,True),(256,False)):
                    shallow=root/('bound'+str(depth));shallow.mkdir();git(shallow,'init','-q')
                    git(shallow,'-c','protocol.file.allow=always','fetch','-q','--no-tags','--depth='+str(depth),local.as_uri(),child)
                    target=b.BASELINES[0];has=sp.run(['git','-C',str(shallow),'cat-file','-e',target+'^{commit}'],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==0
                    self.assertEqual(has,ok)
                over=advance(later,256);git(local,'checkout','--detach',over)
                with self.assertRaisesRegex(ValueError,'bounded depth512 insufficient'):b.render(over)
                git(local,'checkout','--detach',parent)
                p=local/b.OLD_WORKFLOW;p.write_text('synthetic prior activation')
                old=commit(local,b.OLD_WORKFLOW)
                with self.assertRaisesRegex(ValueError,'prior K2 activation'):b.render(old)
            finally:os.chdir(src)
    def test_fixed_public_diagnostic_does_not_leak_raw(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();root.chmod(0o700);body='set -euo pipefail\nexec 3>&1\nexec >/dev/null 2>&1\ntemp='+str(root)+'\n'+b.regression_prefix()+"run_regression PROBE safe.py bash -c 'echo RAW_PRIVATE_SENTINEL; echo RAW_PRIVATE_SENTINEL >&2; exit 7'\n"
            p=sp.run(['bash','-s'],input=body.encode(),capture_output=True);self.assertEqual(p.returncode,7);self.assertIn(b'PROBE script=safe.py END',p.stdout);self.assertIn(b'FAIL exit=7',p.stdout);self.assertNotIn(b'RAW_PRIVATE_SENTINEL',p.stdout+p.stderr)
if __name__=='__main__':unittest.main()
