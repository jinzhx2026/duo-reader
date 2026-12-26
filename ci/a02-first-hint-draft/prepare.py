"""Dormant exact formal A02 passive hint source prep only."""
import argparse,hashlib,json,re,stat,subprocess as sp
from pathlib import Path
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
ANCHOR='c4457d00caa737abf75395a2509873b5dafec55c'
TREE='fbe1b245bf57e3ad6b9fce4f860ccd1c51fa1395'
DRAFT='ci/a02-first-hint-draft'
PATCH=DRAFT+'/first-hint-observer.patch'
UI=DRAFT+'/A02FirstHintUITests.swift'
PAPER='DuoReader/PaperTools.swift'
DEST='DuoReaderUITests/A02FirstHintUITests.swift'
CASE='DuoReaderUITests/A02FirstHintUITests/testPhoneFirstHintNoWarmOrColdRecurrence'
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
PINS={
 PATCH:'f32bbffe1c55f9564ac133098fe44fb2950c980bd79228b1e6cdb7a598d2db03',
 UI:'af1030e2bf3a3f96a1ed1b75a49a8e7f004f0711f3a7956efd8f23f78c6cbab0',
 PAPER:'79737c3d5dfd7ddfd2a55df60b03a623c92065846308f0e914cb571fd66e258b',
 'DuoReader/ReaderScreen.swift':'da49f53e2b7853895560c5be9689604429e483f4a939a83550a28b30a8d0cd76',
 'DuoReader/LibraryView.swift':'34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1',
 'DuoReaderUITests/PhoneLayoutTests.swift':'b137fcbc59ee9d5d4669eecf1b90726876ab25a2ff6a0e1639c3a659f2efd670'}
POST={PAPER:'6424d0e91fba0f6b0b2f5f010e498c1dc7de8ea9f81e15a54e71389f6624789e',DEST:PINS[UI]}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=90)
def regular(root,path):
    p=root/path;s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,'unsafe source '+path);return p.read_bytes()
def prepare(root,ref,case):
    root=Path(root).resolve();need(case==CASE and re.fullmatch('[0-9a-f]{40}',ref) is not None,'exact A02 source case/ref')
    need(git(root,'rev-parse','HEAD').decode().strip()==ref and sp.run(['git','-C',str(root),'symbolic-ref','-q','HEAD'],capture_output=True).returncode==1,'exact detached checkout')
    need(not git(root,'status','--porcelain','--untracked-files=all'),'pristine checkout required')
    need(git(root,'rev-parse',ANCHOR+'^{tree}').decode().strip()==TREE,'exact A02 source anchor')
    git(root,'merge-base','--is-ancestor',ANCHOR,ref);git(root,'merge-base','--is-ancestor',FORMAL,ref)
    need(git(root,'ls-tree',ref,'--',*SCOPE)==git(root,'ls-tree',FORMAL,'--',*SCOPE),'formal product tree drift')
    for path,h in PINS.items():need(sha(git(root,'show',ref+':'+path))==sha(regular(root,path))==h,'exact source '+path)
    need(not (root/DEST).exists() and not (root/DEST).is_symlink(),'extra fixture already exists')
    names={x.split(b'\t',2)[2].decode() for x in git(root,'apply','--numstat','-z',PATCH).split(b'\0') if x}
    need(names=={PAPER},'only passive PaperTools path')
    git(root,'apply','--check','--whitespace=error',PATCH);git(root,'apply','--whitespace=error',PATCH)
    with (root/DEST).open('xb') as f:f.write(regular(root,UI))
    (root/DEST).chmod(0o644)
    changed=set(git(root,'diff','--name-only',ref).decode().splitlines())|set(git(root,'ls-files','--others','--exclude-standard').decode().splitlines())
    need(changed==set(POST),'exact two source paths')
    need(all(sha(regular(root,p))==h for p,h in POST.items()),'actual passive source postimages')
    git(root,'diff','--check')
    return dict(version='A02-UI-1',case=CASE,ref=ref,scope='ordinary-phone-first-hint-lifecycle-passive-only',sourcePaths=2,paths=POST)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--repo',type=Path,required=True);a.add_argument('--ref',required=True);a.add_argument('--case',required=True);p=a.parse_args();print(json.dumps(prepare(p.repo,p.ref,p.case),sort_keys=True))
