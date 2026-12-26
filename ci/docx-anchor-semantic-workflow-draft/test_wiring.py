"""Real local activation and depth-bounded pretoolchain tests; no native."""
from pathlib import Path
import os,re,shutil,subprocess as sp,tempfile,unittest
import yaml
import build_wiring as b

def git(repo,*args):return sp.check_output(['git','-C',str(repo),*args],stderr=sp.DEVNULL).decode().strip()
def commit(repo):
    git(repo,'add',b.NEW);git(repo,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','--no-verify','-m',b.MESSAGE);return git(repo,'rev-parse','HEAD')
class Wiring(unittest.TestCase):
    def test_real_parent_render_and_shallow_full_pretoolchain(self):
        src=Path.cwd();parent=git(src,'rev-parse','HEAD');text=b.render(parent);wf=yaml.safe_load(text);job=wf['jobs']['verify'];self.assertEqual(job['timeout-minutes'],180);self.assertEqual(wf['on']['push']['paths'],[b.NEW]);self.assertIn('!cancelled()',job['if']);self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(b.MESSAGE,job['if'])
        steps=job['steps'];self.assertEqual(steps[1]['id'],'transfer');self.assertEqual(steps[1]['timeout-minutes'],3);self.assertEqual(steps[1]['if'],'${{ success() && !cancelled() }}');self.assertEqual(steps[2]['timeout-minutes'],1);self.assertIn('steps.transfer.outputs.artifact-digest',steps[2]['env']['TRANSFER_DIGEST'])
        script=steps[0]['run'];self.assertIn('python3 -I -B '+b.DIR+'/run.py',script);self.assertNotIn('bash ci/docx-anchor-native-draft/run.sh',script);self.assertEqual(script.count('ORIGINAL SAMPLE GATE OK '),1);self.assertIn('ci/d09/seal.py "$result"',script);self.assertIn('age --encrypt --recipient "$RECIPIENT"',script)
        depth=int(re.search(r'--depth=(\d+)',script)[1]);self.assertLessEqual(depth,256)
        body='set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\ntemp="$(cd .. && pwd -P)"\nbase='+parent+'\n'+script.split('base='+parent+'\n',1)[1].split('phase=TOOLCHAIN',1)[0]
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);local=root/'local';sp.run(['git','clone','--shared','--no-checkout',str(src),str(local)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);git(local,'checkout','--detach',parent)
            p=local/b.NEW;p.write_text(text);head=commit(local);self.assertEqual(git(local,'diff','--name-only',parent,head),b.NEW)
            prev=Path.cwd()
            try:
                os.chdir(local);b.verify(parent,head)
                with self.assertRaises(Exception):b.render(head)
            finally:os.chdir(prev)
            for depth_now,expect in ((depth,True),(64,False)):
                dest=root/('d'+str(depth_now));dest.mkdir();repo=dest/'repo';repo.mkdir();git(repo,'init','-q');git(repo,'-c','protocol.file.allow=always','fetch','-q','--no-tags','--depth='+str(depth_now),local.as_uri(),head);git(repo,'checkout','--detach','FETCH_HEAD')
                tmp=dest/'actual-tmp';tmp.mkdir();alias=dest/'alias-tmp';alias.symlink_to(tmp,target_is_directory=True)
                env={**os.environ,'TMPDIR':str(alias),'GITHUB_SHA':head};proc=sp.run(['bash','-s'],cwd=repo,input=body.encode(),env=env,capture_output=True,timeout=300)
                self.assertEqual(proc.returncode==0,expect,proc.stdout.decode()[-5000:]+proc.stderr.decode()[-1000:])
                if expect:
                    observed=proc.stdout.decode();self.assertEqual(observed.count(' PASS exit=0'),14);self.assertIn('CANDIDATE OK',observed);self.assertEqual(git(repo,'status','--short'),'')
            # Alter a tracked pinned source in a synthetic child, reject exact render.
            git(local,'reset','--hard',parent);pin=local/b.PDF;pin.write_bytes(pin.read_bytes()+b'\n');git(local,'add',b.PDF);git(local,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','--no-verify','-m','Synthetic source tamper');bad=git(local,'rev-parse','HEAD')
            try:
                os.chdir(local)
                with self.assertRaises(Exception):b.render(bad)
            finally:os.chdir(prev)
if __name__=='__main__':unittest.main()
