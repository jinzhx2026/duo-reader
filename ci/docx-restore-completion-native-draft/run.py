"""Exact old joint runner, inserting only private source correction and checks."""
import hashlib,os,types
from pathlib import Path
PRIOR='ci/docx-anchor-joint-restore-draft/run.py';PIN='c6446d1c9209fe343cf24af6f489ff76301cb9775075b3f914d4a65d1fc26ac6'
SCOPE='ci/docx-restore-completion-native-draft/scope.py';SCOPE_PIN='528e16278147dd16b5cc1e7aa72cb367128052e0e87134ea460641a50d86aefc'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def exact(root,p,h):
 f=root/p;b=f.read_bytes();need(f.resolve()==f and f.stat().st_nlink==1 and hashlib.sha256(b).hexdigest()==h,'exact source pin');return b
def transform(root):
 root=Path(root).resolve();exact(root,SCOPE,SCOPE_PIN);m=types.ModuleType('prior_joint_runner');m.__file__=str(root/PRIOR);exec(compile(exact(root,PRIOR,PIN),m.__file__,'exec'),m.__dict__)
 old=m.transform(root);out=old
 for anchor,phase in [('python3 -I -B ci/docx-anchor-joint-restore-draft/restore.py --disposable\n','prepared'),('  -derivedDataPath build "${args[@]}"\n','built'),('python3 -I -B ci/d09_original_gate.py --case DuoReaderUITests/DOCXRootTests/testExportDOCXAndReopen\n','strict-complete')]:
  need(out.count(anchor)==1,'exact prior runner anchor');out=out.replace(anchor,anchor+'python3 -I -B '+SCOPE+' '+phase+'\n')
 return out
if __name__=='__main__':os.execv('/bin/bash',['bash','-c',transform(Path.cwd()),PRIOR])
