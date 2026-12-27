"""Offline EPUB-only gate added on the exact prior temporary recovery candidate."""
import hashlib,subprocess,sys,tempfile
from pathlib import Path
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
SOURCE='DuoReader/PersonalShelf.swift'
PATCH='ci/epub-resume/position.patch'
PRE='baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89'
PATCH_SHA='63864743ce853e0ef4be88b8a41ef6b3e9998dbd519952cd49f1354a2a7c58c2'
OLD_POST='77956f1afeb934220c76ddc456588bddcc3b2fcfa77fd110cc7b2d9ac34e0dc7'
OLD=b'                                if readingAnchor == target {\n'
NEW=(b'                                let onRequestedRow = readingAnchor == target\n'
     b'                                let startsAtRequestedRow = !volume.file.hasSuffix(".epub")\n'
     b'                                    || VisibleReading.anchor(rowBounds, readingBounds, nil, em: paragraphEm) == target\n'
     b'                                if onRequestedRow && startsAtRequestedRow {\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def need(p,msg):
 if not p:raise ValueError(msg)
def git(repo,*a):return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=30)
def historical(repo):
 base=git(repo,'show',BASE+':'+SOURCE)
 patch=git(repo,'show','8a5f058e7f1ba52bc93ae4adb9900b196dd35a60:'+PATCH)
 need(sha(base)==PRE and sha(patch)==PATCH_SHA,'exact reviewed baseline and patch')
 need(git(repo,'show','HEAD:'+SOURCE)==base and git(repo,'show','HEAD:'+PATCH)==patch,'current formal drift')
 with tempfile.TemporaryDirectory() as td:
  out=Path(td); original=out/SOURCE; original.parent.mkdir()
  original.write_bytes(base); pending=out/'previous.patch';pending.write_bytes(patch)
  subprocess.run(['git','-C',td,'apply','--check','--whitespace=error',str(pending)],check=True,timeout=30)
  subprocess.run(['git','-C',td,'apply','--whitespace=error',str(pending)],check=True,timeout=30)
  result=original.read_bytes()
 need(sha(result)==OLD_POST,'exact historical recovery candidate')
 return result
def derive(parent):
 need(sha(parent)==OLD_POST and parent.count(OLD)==1,'unique unchanged recovery branch')
 for anchor in (b'for _ in 0..<40 {',b'Task.sleep(for: .milliseconds(200))',b'proxy.scrollTo(target, anchor: .top)',b'if phase == .interacting',b'if let position { keep(position) }'):
  need(parent.count(anchor)==1,'historical timing/operation drift')
 out=parent.replace(OLD,NEW,1)
 need(out.replace(NEW,OLD,1)==parent,'held prior source scope')
 return out
if __name__=='__main__':
 repo=Path(sys.argv[1]).resolve(); dest=Path(sys.argv[2]).resolve()
 tracked=git(repo,'rev-parse','--show-toplevel').decode().strip()
 need(not dest.is_relative_to(Path(tracked)),'isolated output only')
 out=derive(historical(repo))
 with dest.open('xb') as f:f.write(out)
 print(sha(out))
