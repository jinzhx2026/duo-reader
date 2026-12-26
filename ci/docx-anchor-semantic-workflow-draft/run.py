"""Exact frozen DOCX runner with one extra semantic test-only preparation."""
from pathlib import Path
import hashlib,os,stat,sys
RUN='ci/docx-anchor-native-draft/run.sh'
RUN_SHA='0433bc6adc6843c9944d0feeda478d8a6a80e839190ac0be3b53909d3770eeb4'
PICKER='ci/docx-anchor-picker-draft/picker.py'
PICKER_SHA='991102cca26825df7aafafcb7b17d2a72c50a3b3c825ddb121596c9263bdb13e'
def need(ok,why):
    if not ok:raise RuntimeError(why)
def exact(root,path,digest):
    p=root/path;info=p.lstat();need(stat.S_ISREG(info.st_mode) and not p.parent.is_symlink() and 0<info.st_size<=1<<20,'unsafe source '+path)
    raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==digest,'source pin '+path);return raw

def transform(root):
    exact(root,PICKER,PICKER_SHA);old=exact(root,RUN,RUN_SHA).decode()
    anchor='python3 -I -B "$helper" prepare\n'
    need(old.count(anchor)==1,'prepare anchor drift')
    new=old.replace(anchor,anchor+'python3 -I -B '+PICKER+' --disposable\n')
    need(new.count('ci/d09_original_gate.py --case DuoReaderUITests/DOCXRootTests/testExportDOCXAndReopen')==1,'strict gate drift')
    return new
if __name__=='__main__':
    need(len(sys.argv)==1,'no arguments')
    # exec rather than nested wrapper/process groups. No generated file or
    # altered product. Bash still owns every original trap and wait.
    os.execv('/bin/bash',['bash','-c',transform(Path.cwd()),RUN])
