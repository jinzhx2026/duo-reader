"""Exact actual V7 wrapper plus no-native platform guard regression."""
import os,platform,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import entrypoint as v
REPO=Path(sys.argv.pop(1)).resolve();SCRIPT=Path(v.__file__).resolve()
class Tests(unittest.TestCase):
 def test_exact_prior_entry_unchanged_and_receipt_identity(self):
  commit=sp.check_output(['git','-C',str(REPO),'rev-parse','HEAD']).decode().strip()
  f,raw,changed=v.prepare(REPO,commit)
  self.assertEqual(raw,changed.replace('from pathlib import Path\n','from pathlib import Path\nimport support as s,preflight as p\n',1))
  self.assertEqual(f.__globals__['V6_VERSION'],'F02-F03-RUNNER-FAILURE-ORIGIN-V6')
  self.assertEqual(f.__globals__['localize'].install.__name__,'install')
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);args=[str(REPO),str(root/'build'),str(root/'proof'),'52137439515',commit]
   env=dict(HOME=os.environ['HOME'],PATH=os.environ['PATH'],TMPDIR=str(root),LANG='en_US.UTF-8',USER='offline',DEVELOPER_DIR='/Applications/Xcode_27.3.app/Contents/Developer',GIT_TERMINAL_PROMPT='0',GIT_NO_REPLACE_OBJECTS='1',GITHUB_RUN_ID='52137439515',GITHUB_SHA=commit)
   check=sp.run([sys.executable,'-I','-B',str(SCRIPT),*args,'--check-entry'],cwd=REPO,env=env,capture_output=True,text=True,timeout=60)
   self.assertEqual(check.returncode,0,check.stderr);self.assertEqual(check.stdout.strip(),'F02_V8_RUNNER_ADMISSION_SOURCE_ONLY_OK')
   if platform.system()!='Darwin':
    check=sp.run([sys.executable,'-I','-B',str(SCRIPT),*args],cwd=REPO,env=env,capture_output=True,text=True,timeout=60)
    self.assertEqual(check.returncode,1);self.assertIn('ValueError: native Apple Silicon only',check.stderr)
   self.assertFalse((root/'build').exists());self.assertFalse((root/'proof').exists())
if __name__=='__main__':unittest.main()
