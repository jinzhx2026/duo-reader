"""Exact frozen B08 + one passive observer + actual UI source; no native dispatch."""
import argparse,hashlib,json,re,stat,subprocess as sp
from pathlib import Path
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
BASE='c63cbc9770fdc88a9368a775a24d232af0b70304'
TREE='2fb0270ab7d14b7706d8a419a0922486b0b107e7'
CANDIDATE='ci/paper-haptic-draft'
DRAFT='ci/b08-native-ui-draft'
PATCH=CANDIDATE+'/b08-paper-impact.patch'
OBSERVER=DRAFT+'/impact-observer.patch'
UI=DRAFT+'/B08LandingImpactUITests.swift'
SPREAD='DuoReader/SpreadReader.swift';WINDOW='DuoReader/ReadingWindow.swift'
DEST='DuoReaderUITests/B08LandingImpactUITests.swift'
CASE='DuoReaderUITests/B08LandingImpactUITests/testPhonePaperLandingRequestIntentAndQuiet'
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
PINS={
 PATCH:'012f1dc73f39c714562c3764c2cec691a9f9e1eb32195b92109c0ad446fa4c5a',
 OBSERVER:'54c15b494d555b04f62300959de75e9ffd6671ccd70b0c1301efd9aa3a0ba337',
 UI:'73d92352094a5702183411cacd55942df2a83cd5deebac60716e4e803b0a223f',
 SPREAD:'2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0',
 WINDOW:'283af67148adc1935d3647b3dd2e8d05cf2cd2c711884a03e42c03f7d421a462',
 'DuoReader/ReaderScreen.swift':'da49f53e2b7853895560c5be9689604429e483f4a939a83550a28b30a8d0cd76',
 'DuoReader/LampSettings.swift':'40d65c4b16f638d66918c8cabcc26ad08195d2ab432cf8f7340187334ae742ab',
 'DuoReader/LibraryView.swift':'34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1',
 'DuoReader/ReaderLayout.swift':'bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54',
}
MIDDLE={SPREAD:'14046b24fbcd0c716b7aa4d2153794264bc651f52a9d88bce7163b3f40c33cde',WINDOW:'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff'}
POST={SPREAD:'6ab1f1795f5f6f9142285c9e9d2646dd7c57ff503811a890b5aec6c41657a6f0',WINDOW:MIDDLE[WINDOW],DEST:PINS[UI]}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=90)
def regular(root,path):
    p=root/path;s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,'unsafe source '+path);return p.read_bytes()
def prepare(root,ref,case):
    root=Path(root).resolve()
    need(case==CASE and re.fullmatch('[0-9a-f]{40}',ref) is not None,'exact B08 case/ref')
    need(git(root,'rev-parse','HEAD').decode().strip()==ref and sp.run(['git','-C',str(root),'symbolic-ref','-q','HEAD'],capture_output=True).returncode==1,'exact detached checkout')
    need(not git(root,'status','--porcelain','--untracked-files=all'),'pristine checkout required')
    need(git(root,'rev-parse',BASE+'^{tree}').decode().strip()==TREE,'B08 freeze tree')
    git(root,'merge-base','--is-ancestor',BASE,ref);git(root,'merge-base','--is-ancestor',FORMAL,ref)
    need(git(root,'ls-tree',ref,'--',*SCOPE)==git(root,'ls-tree',FORMAL,'--',*SCOPE),'formal product tree drift')
    need(git(root,'ls-tree',ref,'--',CANDIDATE)==git(root,'ls-tree',BASE,'--',CANDIDATE),'frozen B08 source folder drift')
    for path,h in PINS.items():need(sha(git(root,'show',ref+':'+path))==sha(regular(root,path))==h,'exact source '+path)
    need(not (root/DEST).exists() and not (root/DEST).is_symlink(),'extra fixture already exists')
    def apply(patch,scope,post):
        names={x.split(b'\t',2)[2].decode() for x in git(root,'apply','--numstat','-z',patch).split(b'\0') if x}
        need(names==scope,'exact patch scope')
        git(root,'apply','--check','--whitespace=error',patch);git(root,'apply','--whitespace=error',patch)
        for path,h in post.items():need(sha(regular(root,path))==h,'exact postimage '+path)
    apply(PATCH,{SPREAD,WINDOW},MIDDLE);apply(OBSERVER,{SPREAD},{SPREAD:POST[SPREAD]})
    with (root/DEST).open('xb') as f:f.write(regular(root,UI))
    (root/DEST).chmod(0o644)
    changed=set(git(root,'diff','--name-only',ref).decode().splitlines())|set(git(root,'ls-files','--others','--exclude-standard').decode().splitlines())
    need(changed==set(POST),'exact three B08 prepared source paths')
    need(all(sha(regular(root,p))==h for p,h in POST.items()),'B08 exact final source')
    git(root,'diff','--check')
    return dict(version='B08-UI-1',case=CASE,ref=ref,scope='ordinary-phone-actual-gesture-request-intent-only',sourcePaths=3,paths=POST)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--repo',type=Path,required=True);a.add_argument('--ref',required=True);a.add_argument('--case',required=True);x=a.parse_args();print(json.dumps(prepare(x.repo,x.ref,x.case),sort_keys=True))
