"""Dormant exact formal A01 standard viewport geometry observer + actual UI fixture."""
import argparse,hashlib,json,re,stat,subprocess as sp
from pathlib import Path
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
ANCHOR='07b1b32f821f7617f26c8b3838a6f0d2cfb10da6'
TREE='f4aff50f178dcf511b278244257260db70023484'
DRAFT='ci/a01-standard-paper-draft'
PATCH=DRAFT+'/geometry-observer.patch'
CASE='DuoReaderUITests/A01StandardPaperUITests/testPhoneStandardViewportThreePaperModes'
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
COPIES={'DuoReader/A01GeometryAudit.swift':DRAFT+'/A01GeometryAudit.swift','DuoReaderUITests/A01StandardPaperUITests.swift':DRAFT+'/A01StandardPaperUITests.swift'}
PINS={'DuoReader/SpreadReader.swift': '2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0', 'DuoReader/PersonalShelf.swift': 'baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89', 'DuoReader/HingeBookWindow.swift': '8770c001807f378f4c3aa0506c2f7a612a46d8e9a63dde2e637dbda2ea7d301b', 'DuoReader/ReaderScreen.swift': 'da49f53e2b7853895560c5be9689604429e483f4a939a83550a28b30a8d0cd76', 'DuoReader/ContinuousReader.swift': '1207f69f9c35a9315ce18b2ac5bac790c4c8a2b360624455f5bd1e7a85fcde49', 'DuoReader/ShelfView.swift': '1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8', 'DuoReader/PaperTools.swift': '79737c3d5dfd7ddfd2a55df60b03a623c92065846308f0e914cb571fd66e258b', 'DuoReader/ReaderLayout.swift': 'bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54', 'DuoReaderUITests/PhoneLayoutTests.swift': 'b137fcbc59ee9d5d4669eecf1b90726876ab25a2ff6a0e1639c3a659f2efd670', 'DuoReaderUITests/ReadingModeVideoTests.swift': '2ec960a4643b771509ba59ea98d12178024b1a39cb0a8491006010993ac06ace', 'ci/import_fixture.py': 'c554cb57043c598d29d4ef362da6a8e165dd4357b3f9881bdd152d62499fc0ff', 'ci/a01-standard-paper-draft/geometry-observer.patch': '3999b25fce5652d5e0b72085c66df4f5641a3a39001dfaf0cc9f1e61a74d992a', 'ci/a01-standard-paper-draft/A01GeometryAudit.swift': '8b0d2c1223e0d0ec81f756d7b37e26ed94d57187491fc1f7c0decb1faf719c15', 'ci/a01-standard-paper-draft/A01StandardPaperUITests.swift': '80882326530960d72a88fae3025cfd5b0c69bfeb9dc5c545e01737c82b3520d0', 'ci/a01-standard-paper-draft/replay.py': '97aea048d21a8c7569c1969a1709d6747e79d4520bd1fd9e9360dce8736e23b5'}
POST={'DuoReader/SpreadReader.swift': 'cd9c81c3260298174b7a77e055be9b4f86225affe484ccbeb8b5f3eec35a7ec6', 'DuoReader/PersonalShelf.swift': 'e4cabccad68dffd01ae6b7c8765c914177020637a8ec43dde25696361b90f9dc', 'DuoReader/A01GeometryAudit.swift': '8b0d2c1223e0d0ec81f756d7b37e26ed94d57187491fc1f7c0decb1faf719c15', 'DuoReaderUITests/A01StandardPaperUITests.swift': '80882326530960d72a88fae3025cfd5b0c69bfeb9dc5c545e01737c82b3520d0'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=90)
def regular(root,path):
    p=root/path;s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,'unsafe source '+path);return p.read_bytes()
def prepare(root,ref,case):
    root=Path(root).resolve();need(case==CASE and re.fullmatch('[0-9a-f]{40}',ref) is not None,'exact A01 source case/ref')
    need(git(root,'rev-parse','HEAD').decode().strip()==ref and sp.run(['git','-C',str(root),'symbolic-ref','-q','HEAD'],capture_output=True).returncode==1,'exact detached checkout')
    need(not git(root,'status','--porcelain','--untracked-files=all'),'pristine checkout required')
    need(git(root,'rev-parse',ANCHOR+'^{tree}').decode().strip()==TREE,'exact A01 source anchor')
    git(root,'merge-base','--is-ancestor',ANCHOR,ref);git(root,'merge-base','--is-ancestor',FORMAL,ref)
    need(git(root,'ls-tree',ref,'--',*SCOPE)==git(root,'ls-tree',FORMAL,'--',*SCOPE),'formal product tree drift')
    for path,h in PINS.items():need(sha(git(root,'show',ref+':'+path))==sha(regular(root,path))==h,'exact source '+path)
    for path in COPIES:need(not (root/path).exists() and not (root/path).is_symlink(),'extra fixture exists')
    names={x.split(b'\t',2)[2].decode() for x in git(root,'apply','--numstat','-z',PATCH).split(b'\0') if x}
    need(names==set(POST)-set(COPIES),'only actual passive geometry paths')
    git(root,'apply','--check','--whitespace=error',PATCH);git(root,'apply','--whitespace=error',PATCH)
    for dst,src in COPIES.items():
        with (root/dst).open('xb') as f:f.write(regular(root,src))
        (root/dst).chmod(0o644)
    changed=set(git(root,'diff','--name-only',ref).decode().splitlines())|set(git(root,'ls-files','--others','--exclude-standard').decode().splitlines())
    need(changed==set(POST) and all(sha(regular(root,p))==h for p,h in POST.items()),'exact four source paths/postimages')
    git(root,'diff','--check')
    return dict(version='A01-UI-1',case=CASE,ref=ref,scope='standard-ordinary-phone-native-geometry-only',sourcePaths=4,paths=POST)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--repo',type=Path,required=True);a.add_argument('--ref',required=True);a.add_argument('--case',required=True);p=a.parse_args();print(json.dumps(prepare(p.repo,p.ref,p.case),sort_keys=True))
