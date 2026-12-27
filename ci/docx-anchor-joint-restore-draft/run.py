"""Dormant exact actual long DOCX runner plus one test-only restore preparation."""
import hashlib,os,stat,types
from pathlib import Path
PRIOR='ci/docx-anchor-semantic-workflow-draft/run.py'
PRIOR_SHA='f3741c7c52e9e142876c8f3bbbc7b9d8cd6a6140aef6e1003b993beb1a23434a'
RESTORE='ci/docx-anchor-joint-restore-draft/restore.py'
RESTORE_SHA='060995865fd1f8bb93825aeef830c70aa648706a6ce957321f9b3bd779a09e64'
PICKER='ci/docx-anchor-picker-draft/picker.py'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def exact(root,name,h):
 p=root/name;st=p.lstat()
 need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=1<<20,'exact source leaf')
 raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==h,'exact source SHA '+name);return raw
def transform(root):
 root=Path(root).resolve();exact(root,RESTORE,RESTORE_SHA)
 m=types.ModuleType('actual_docx_long_wrapper');m.__file__=str(root/PRIOR)
 exec(compile(exact(root,PRIOR,PRIOR_SHA),m.__file__,'exec'),m.__dict__)
 old=m.transform(root)
 anchor='python3 -I -B '+PICKER+' --disposable\n'
 need(old.count(anchor)==1,'exact prepared actual picker anchor')
 new=old.replace(anchor,anchor+'python3 -I -B '+RESTORE+' --disposable\n')
 need(new.count('ci/d09_original_gate.py --case DuoReaderUITests/DOCXRootTests/testExportDOCXAndReopen')==1,'strict original gate unchanged')
 return new
if __name__=='__main__':
 import sys
 need(len(sys.argv)==1,'no arguments')
 os.execv('/bin/bash',['bash','-c',transform(Path.cwd()),PRIOR])
