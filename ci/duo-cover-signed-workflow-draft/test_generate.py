"""Real local shallow source-only activation preflight. No Apple or network."""
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
import generate as g

REPO=Path(sys.argv.pop(1)).resolve()
HERE=Path(__file__).resolve().parent
def git(repo,*args):
    return sp.check_output(["git","--no-replace-objects","-C",str(repo),*args],timeout=120,stderr=sp.DEVNULL)
def cmd(args,cwd):
    sp.run(args,cwd=cwd,check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=120)
def commit(repo,msg):
    git(repo,"add","--all");git(repo,"-c","user.name=Offline Test","-c","user.email=offline@example.invalid","commit","-q","-m",msg)
    return git(repo,"rev-parse","HEAD").decode().strip()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup);cls.root=Path(cls.temp.name)
        cls.repo=cls.root/"parent"
        cls.repo.mkdir();git(cls.repo,"init","-q")
        git(cls.repo,"fetch","-q","--no-tags","--depth=1024","file://"+str(REPO),g.FREEZE)
        git(cls.repo,"checkout","-q","--detach","FETCH_HEAD")
        folder=cls.repo/g.DIR;folder.mkdir()
        for n in g.FILES:shutil.copyfile(HERE/n,folder/n)
        cls.parent=commit(cls.repo,"Offline source candidate only")
        cls.text=g.render(cls.repo,cls.parent)
        p=cls.repo/g.NEW;p.write_text(cls.text)
        cls.child=commit(cls.repo,g.MESSAGE)
    def checkout(self,depth):
        dest=self.root/f"depth-{depth}"
        if dest.exists():shutil.rmtree(dest)
        dest.mkdir();git(dest,"init","-q")
        git(dest,"fetch","-q","--no-tags","--depth="+str(depth),"file://"+str(self.repo),self.child)
        git(dest,"checkout","-q","--detach","FETCH_HEAD")
        self.assertEqual(git(dest,"rev-parse","HEAD").decode().strip(),self.child)
        self.assertEqual(git(dest,"rev-parse","--is-shallow-repository").strip(),b"true")
        return dest
    def preflight(self,repo):
        # Exactly actual shell after checkout through source pin checks only.
        a=self.text.index("          base=");z=self.text.index("          phase=SOURCE_STATIC",a)
        shell="\n".join(x[10:] for x in self.text[a:z].splitlines())+"\nprintf 'SOURCE_PREFLIGHT_SENTINEL\\n'\n"
        return sp.run(["bash","-euo","pipefail","-c",shell],cwd=repo,env=dict(os.environ,GITHUB_SHA=self.child),capture_output=True,timeout=120)
    def test_exact_parent_and_workflow_only_child(self):
        g.verify(self.repo,self.parent,self.child)
        self.assertEqual(git(self.repo,"diff","--no-renames","--name-status",self.parent,self.child).decode().strip(),"A\t"+g.NEW)
        self.assertEqual(self.text.count("actions/upload-artifact@"),1)
        self.assertIn("  group: duo-d09-root-273\n",self.text)
        self.assertIn("timeout-minutes: 75",self.text)
        self.assertEqual(self.text.count('--origin "$origin"'),2)
        self.assertNotIn("workflow_dispatch",self.text)
        self.assertNotIn("simctl",self.text)
        self.assertIn("path: ${{ runner.temp }}/"+g.NS+"-transfer-${{ github.run_id }}/diagnostics.age",self.text)
        # Parse every shell block without invoking any command.
        parts=self.text.split("        run: |\n")[1:]
        self.assertEqual(len(parts),3)
        for part in parts:
            code=[]
            for line in part.splitlines():
                if not line.startswith("          "):break
                code.append(line[10:])
            sp.run(["bash","-n"],input=("\n".join(code)+"\n").encode(),check=True,timeout=10)
    def test_actual_depth1024_preflight_and_source_tests(self):
        repo=self.checkout(1024)
        self.assertEqual(int(git(repo,"rev-list","--first-parent","--count","HEAD")),1024)
        p=self.preflight(repo);self.assertEqual(p.returncode,0,p.stderr.decode(errors="replace")[-500:]);self.assertIn(b"SOURCE_PREFLIGHT_SENTINEL",p.stdout)
        for n in (g.BUILD+"/test_build.py",g.SOURCE+"/test_receipt.py"):
            sp.run([sys.executable,"-B",str(repo/n),str(repo),"-q"],cwd=repo,check=True,timeout=120,env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(git(repo,"status","--short","--untracked-files=all"),b"")
    def test_short_history_rejects_before_sentinel(self):
        for depth in (512,256):
            repo=self.checkout(depth);p=self.preflight(repo)
            self.assertNotEqual(p.returncode,0);self.assertNotIn(b"SOURCE_PREFLIGHT_SENTINEL",p.stdout)
            with self.assertRaises(sp.CalledProcessError):git(repo,"cat-file","-e",g.BASE+"^{commit}")
    def test_tampered_workflow_child_rejected(self):
        # Use immutable existing child then create a separate bad direct child.
        git(self.repo,"checkout","-q","--detach",self.parent)
        p=self.repo/g.NEW;p.write_text(self.text+"\n")
        bad=commit(self.repo,g.MESSAGE)
        try:
            with self.assertRaises(ValueError):g.verify(self.repo,self.parent,bad)
        finally:git(self.repo,"checkout","-q","--detach",self.child)
if __name__=="__main__":unittest.main()
