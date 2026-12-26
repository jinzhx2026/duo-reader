"""Exact dormant D05-only native UI source preparation; no build/run/dispatch."""
import argparse,hashlib,json,re,stat,subprocess as sp
from pathlib import Path
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
BASE='c63cbc9770fdc88a9368a775a24d232af0b70304'
TREE='2fb0270ab7d14b7706d8a419a0922486b0b107e7'
CANDIDATE='ci/group-draft-d05'
DRAFT='ci/d05-native-ui-draft'
PATCH=CANDIDATE+'/group-draft.patch'
UI=DRAFT+'/D05CategoryDraftUITests.swift'
EDITOR='DuoReader/GroupEditor.swift'
POLICY='DuoReader/GroupDraftPolicy.swift'
DEST='DuoReaderUITests/D05CategoryDraftUITests.swift'
CASE='DuoReaderUITests/D05CategoryDraftUITests/testPhoneCategoryDraftValidationAndConfirmation'
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
PINS={
 PATCH:'77e14d44af9df7aa92f0ba8bec5a621d1687769e6f6ce6fdb1712eca95b3e1a5',
 EDITOR:'531fa7d9e9bcdb0e57bf6f8fbbb2142394ab7f620ac44ce4e4166771a1a44114',
 'DuoReader/CollectionStore.swift':'3368b3723bf4f36ef0dcd02fd61a8a432a416d15af45a6b253ed202bdbd1586d',
 'DuoReader/PersonalShelf.swift':'baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89',
 'DuoReaderUITests/DrawerTests.swift':'1b631fd6f42791f0f0c7bd839c59307bd0ba9220099696466707eba3b9f82c6d',
 'project.yml':'2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82',
}
POST={
 EDITOR:'b8f701615d7428cfab6754f8ef4e0bb3aa3bc37119fb865c6204254719a8cf8c',
 POLICY:'475a8d2c521472de1473fa00dd32318c2a93e9f68288e12a6755d2218822aad2',
 DEST:'bb92a9d8df00eee8fae21e81d707d1724aaddafed2ada6361c8be94bbdadebb2'
}
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=90)
def realfile(root,path):
    p=root/path;s=p.lstat()
    need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,'unsafe regular file '+path)
    return p.read_bytes()
def prepare(root,ref,case):
    root=Path(root).resolve()
    need(case==CASE and re.fullmatch('[0-9a-f]{40}',ref) is not None,'exact D05 case/ref')
    need(git(root,'rev-parse','HEAD').decode().strip()==ref and sp.run(['git','-C',str(root),'symbolic-ref','-q','HEAD'],capture_output=True).returncode==1,'exact detached checkout')
    need(not git(root,'status','--porcelain','--untracked-files=all'),'pristine checkout required')
    need(git(root,'rev-parse',BASE+'^{tree}').decode().strip()==TREE,'D05 freeze drift')
    git(root,'merge-base','--is-ancestor',BASE,ref);git(root,'merge-base','--is-ancestor',FORMAL,ref)
    need(git(root,'ls-tree',ref,'--',*SCOPE)==git(root,'ls-tree',FORMAL,'--',*SCOPE),'formal product tree drift')
    need(git(root,'ls-tree',ref,'--',CANDIDATE)==git(root,'ls-tree',BASE,'--',CANDIDATE),'frozen D05 source folder drift')
    for path,h in PINS.items():
        need(sha(git(root,'show',ref+':'+path))==sha(realfile(root,path))==h,'source pin '+path)
    need(sha(git(root,'show',ref+':'+UI))==sha(realfile(root,UI))==POST[DEST],'exact native fixture')
    for path in (POLICY,DEST):
        need(not (root/path).exists() and not (root/path).is_symlink(),'unexpected prepared path '+path)
    names={x.split(b'\t',2)[2].decode() for x in git(root,'apply','--numstat','-z',PATCH).split(b'\0') if x}
    need(names=={EDITOR,POLICY},'two source path patch required')
    git(root,'apply','--check','--whitespace=error',PATCH)
    git(root,'apply','--whitespace=error',PATCH)
    with (root/DEST).open('xb') as out:out.write(realfile(root,UI))
    (root/DEST).chmod(0o644)
    all_changes=set(git(root,'diff','--name-only',ref).decode().splitlines())|set(git(root,'ls-files','--others','--exclude-standard').decode().splitlines())
    need(all_changes==set(POST),'exact three prepared paths')
    for path,h in POST.items():need(sha(realfile(root,path))==h,'postimage '+path)
    git(root,'diff','--check')
    return dict(version='D05-UI-1',case=CASE,ref=ref,scope='ordinary-phone-single-scene-real-ui-synthetic-twins',sourcePaths=3,paths=POST)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--case',required=True);a=p.parse_args()
    print(json.dumps(prepare(a.repo,a.ref,a.case),sort_keys=True,separators=(',',':')))
