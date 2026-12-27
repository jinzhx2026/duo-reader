"""Exact ordered E01 imported annotation admission source-only, after validated combined36."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp
from pathlib import Path
DRAFT='ci/e01-imported-admission-draft';PATCH=DRAFT+'/imported-annotation-admission.patch';FIXTURE=DRAFT+'/AnnotationAdmissionTests.swift';PRODUCT='DuoReader/PersonalShelf.swift';BASE='ci/combined36-purge-filelist-draft/run.py';BASE_SHA='727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75';COMPILED='78e94919ff2500b96f36e271248faf99b0763621';COMPILED_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';PRE='088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059';POST='cc95beb50d4a8920b8b46ad1a87b35c787f139db599c168a6a00ced71c70cbcc';OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='937767ef92eda580b85a4d20223908a761a27b4fdca38a7bc12a1e752eff761b';PATCH_SHA='216f7b373ef4f7255f938b2d77244ccf9f61ecbec961995eee066c9a8f19209c';FIXTURE_SHA='3b9a0cb0c18c48c7f5ce2fcc26afad447a8ed5592d35278ccd439e40f2a67779';EXTRACT_SHA='e16baa2f2fe52c5ba9dcb9587483f1a2e4b521a1129894d4f847d9ac4395874f'
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml');SUPPORT={'DuoReader/SpreadReader.swift':'14046b24fbcd0c716b7aa4d2153794264bc651f52a9d88bce7163b3f40c33cde','DuoReader/ContinuousReader.swift':'b457289f3fe1c0f7e5afcbaac1e07c77eab3c0512ba16db127d4952dd72c6757','DuoReader/ReaderScreen.swift':'0a15a1036836b55a3dc5cb0a2e9c6a5e1bd3817b12302615e7de412ae2174b91'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=90)
def regular(root,path):
    p=root/path;s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and stat.S_IMODE(s.st_mode) in (0o600,0o644),'unsafe actual source '+path);return p.read_bytes()
def pin(root,ref,path,want):
    data=regular(root,path);need(git(root,'ls-tree',ref,'--',path).startswith(b'100644 blob ') and sha(data)==want and git(root,'show',ref+':'+path)==data,'exact committed source '+path);return data

def reconstruct(root,ref):
    root=Path(root).resolve();need(Path.cwd().resolve()==root and re.fullmatch('[0-9a-f]{40}',ref) and git(root,'rev-parse','HEAD').decode().strip()==ref and sp.run(['git','-C',str(root),'symbolic-ref','-q','HEAD'],capture_output=True).returncode==1,'exact detached candidate root/ref');need(git(root,'rev-parse',COMPILED+'^{tree}').decode().strip()==COMPILED_TREE,'exact actual prior compile ancestry');git(root,'merge-base','--is-ancestor',COMPILED,ref);pin(root,ref,BASE,BASE_SHA);spec=importlib.util.spec_from_file_location('e01_exact_combined36',root/BASE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);runner,c,third,prior,old,follow,manifest,finalmap,g,first,ff=m.load(root,ref);initial,final=follow.reconstruct(root,ref);hashes={n:sha(v) for n,v in final.items()};need(len(initial)==len(final)==36 and hashes==finalmap and mapsha(hashes)==OLD_MAP and hashes[PRODUCT]==PRE,'exact previous compiled36 map');expected={**hashes,PRODUCT:POST};need(mapsha(expected)==NEW_MAP,'exact E01 same36 map')
    for name,h in SUPPORT.items():need(sha(regular(root,name))==h,'unchanged fixed/continuous/A08 predecessor '+name)
    return root,old,follow,g,initial,final,expected

def extract_bytes(raw):
    need(sha(raw)==POST,'exact E01 postimage for pure host');a=b'// Begin visible reading\n';b=b'// End visible reading\n';need(raw.count(a)==raw.count(b)==1,'exact actual VisibleReading extraction');body=raw.split(a,1)[1].split(b,1)[0];return b'import Foundation\n\n'+body

def verify(root,ref):
    root,old,follow,g,initial,final,expected=reconstruct(root,ref);tracked={n for n,d in initial.items() if d is not None};untracked=set(initial)-tracked;names=lambda s:set(s.decode().rstrip('\0').split('\0'))-{''};need(names(git(root,'diff','--no-ext-diff','--name-only','-z',ref,'--',*SCOPE))==tracked and names(git(root,'ls-files','--others','-z','--',*SCOPE))==untracked,'exact same36 actual formal scope');need({n:sha(regular(root,n)) for n in final}==expected and all(stat.S_IMODE((root/n).lstat().st_mode)==0o644 for n in final),'complete exact 36 prepared product bytes/modes');need(sha(extract_bytes(regular(root,PRODUCT)))==EXTRACT_SHA,'exact extracted actual policy');git(root,'diff','--check');return dict(version='E01-IMPORTED-ADMISSION-1',commit=ref,previousCompile=COMPILED,sourcePaths=36,productMap=NEW_MAP,changed={PRODUCT:POST},actualExtractSHA256=EXTRACT_SHA,scope='imported-text-exact-tapped-row-source-only')

def prepare(root,ref):
    root,old,follow,g,initial,final,expected=reconstruct(root,ref);old.verify_prepared(root,ref,follow,g);pin(root,ref,PATCH,PATCH_SHA);pin(root,ref,FIXTURE,FIXTURE_SHA);names={x.split(b'\t',2)[2].decode() for x in git(root,'apply','--numstat','-z',PATCH).split(b'\0') if x};need(names=={PRODUCT},'only existing imported reader path');git(root,'apply','--check','--whitespace=error',PATCH);git(root,'apply','--whitespace=error',PATCH);(root/PRODUCT).chmod(0o644);return verify(root,ref)

def extract(root,ref,out):
    verify(root,ref);out=Path(out).resolve();need(not out.exists() and not out.is_symlink() and out!=root and root not in out.parents,'exclusive host extract outside candidate');raw=extract_bytes(regular(root,PRODUCT));out.mkdir(mode=0o700);with_file=out/'VisibleReading.swift';
    with with_file.open('xb') as f:f.write(raw)
    need(sha(with_file.read_bytes())==EXTRACT_SHA,'exact extracted bytes');print('E01 EXACT SOURCE EXTRACT',EXTRACT_SHA,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('prepare','verify','extract'));p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);a=p.parse_args()
    if a.mode=='extract':need(a.out is not None,'exact outside extract folder');extract(Path.cwd(),a.ref,a.out)
    else:need(a.out is None,'unexpected extract output');print(json.dumps((prepare if a.mode=='prepare' else verify)(Path.cwd(),a.ref),sort_keys=True))
