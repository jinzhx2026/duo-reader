"""Exact E04 quiet/reduced decorative motion consistency, isolated 38 product paths."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp
from pathlib import Path
DRAFT='ci/e04-reduced-motion-draft';PATCH=DRAFT+'/e04-quiet-motion.patch';FIXTURE=DRAFT+'/StudyMotionChecks.swift'
BASE='ci/combined36-purge-filelist-draft/run.py';BASE_SHA='727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75';COMPILED='78e94919ff2500b96f36e271248faf99b0763621';COMPILED_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='cfae3da1014bc53ec9998dc15e4388db6b9aa698c90ff78fd65899b883f79ddf'
PATCH_SHA='8cfd807a1943643c85a3df6d4b77fd0c124a7aa726ee0180e84fba539396c044'
NOTE='DuoReader/ReadingNote.swift';SKY='DuoReader/Constellation.swift'
PRE={NOTE:'bc8a7fe3eb4caa108e9a8f0dc2818859003b50e5828af8f2fec06bb8324a633a',SKY:'82de31894d8485ed5a3233729e8e9b06df1595b25513901e26a24ff94ab06b71'}
POST={NOTE:'1e09ad63c9bde7b28c5544e0ba9beb859ccfa22a2038226128bcefb034fb6727',SKY:'51921aba203258d55654a348e300331ed36e49f8d420c8e41b42e86b45e00c77'}
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
SUPPORT={'DuoReader/LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8'}
FIXTURE_SHA='b528302e4361707928eb4bbe8efa975db042f470a05ba16ba410fe9ef3699c38'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=90)
def regular(root,path):
    p=root/path;s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and stat.S_IMODE(s.st_mode) in (0o600,0o644),'unsafe actual source '+path);return p.read_bytes()
def exact_input(root,ref,path,want):
    data=regular(root,path);need(git(root,'ls-tree',ref,'--',path).startswith(b'100644 blob ') and sha(data)==want and git(root,'show',ref+':'+path)==data,'exact committed input '+path);return data

def reconstruct(root,ref):
    root=Path(root).resolve();need(Path.cwd().resolve()==root and re.fullmatch('[0-9a-f]{40}',ref) and git(root,'rev-parse','HEAD').decode().strip()==ref and sp.run(['git','-C',str(root),'symbolic-ref','-q','HEAD'],capture_output=True).returncode==1,'exact detached candidate root/ref')
    need(git(root,'rev-parse',COMPILED+'^{tree}').decode().strip()==COMPILED_TREE,'exact historical actual compile tree');git(root,'merge-base','--is-ancestor',COMPILED,ref);exact_input(root,ref,BASE,BASE_SHA)
    spec=importlib.util.spec_from_file_location('e04_exact_combined36',root/BASE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    runner,c,third,prior,old,follow,manifest,finalmap,g,first,filelist=m.load(root,ref);initial,final=follow.reconstruct(root,ref)
    hashes={n:sha(v) for n,v in final.items()};need(len(initial)==len(final)==36 and hashes==finalmap and mapsha(hashes)==OLD_MAP and not set(hashes)&set(POST),'exact prior combined36 and disjoint E04')
    expected={**hashes,**POST};need(len(expected)==38 and mapsha(expected)==NEW_MAP,'exact new complete product map')
    for n,h in PRE.items():need(sha(git(root,'show',ref+':'+n))==h,'exact old E04 product source '+n)
    for n,h in SUPPORT.items():exact_input(root,ref,n,h)
    return root,old,follow,g,initial,final,expected

def verify_after(root,ref):
    root,old,follow,g,initial,final,expected=reconstruct(root,ref)
    tracked={n for n,v in initial.items() if v is not None}|set(POST);untracked=set(initial)-tracked
    names=lambda raw:set(raw.decode().rstrip(chr(0)).split(chr(0)))-{''}
    need(names(git(root,'diff','--no-ext-diff','--name-only','-z',ref,'--',*SCOPE))==tracked and names(git(root,'ls-files','--others','-z','--',*SCOPE))==untracked,'only exact 38 product source scope')
    need({n:sha(regular(root,n)) for n in expected}==expected and all(stat.S_IMODE((root/n).lstat().st_mode)==0o644 for n in expected),'complete precise 38 product postimages')
    git(root,'diff','--check')
    return dict(version='E04-QUIET-MOTION-1',commit=ref,previousCompile=COMPILED,sourcePaths=38,productMap=NEW_MAP,changed=POST,scope='decorative-motion-policy-consistency-only')

def prepare(root,ref):
    root,old,follow,g,initial,final,expected=reconstruct(root,ref);old.verify_prepared(root,ref,follow,g);exact_input(root,ref,PATCH,PATCH_SHA);exact_input(root,ref,FIXTURE,FIXTURE_SHA)
    for n,h in PRE.items():need(sha(regular(root,n))==h,'old E04 product source drift '+n)
    names={x.split(b'\t',2)[2].decode() for x in git(root,'apply','--numstat','-z',PATCH).split(b'\0') if x};need(names==set(POST),'only two E04 product paths')
    git(root,'apply','--check','--whitespace=error',PATCH);git(root,'apply','--whitespace=error',PATCH)
    for n in POST:(root/n).chmod(0o644)
    return verify_after(root,ref)

def extract_policy(root,ref):
    verify_after(root,ref);source=regular(root,NOTE).decode()
    match=re.search(r'(?m)^enum StudyMotionPolicy \{\n    static func suppress\(systemReduced: Bool, quiet: Bool\) -> Bool \{\n        systemReduced \|\| quiet\n    \}\n\}\n',source)
    need(match is not None and source.count('enum StudyMotionPolicy')==1,'actual exact pure policy extraction')
    return match.group().encode()
def write_pure(root,ref,out):
    root=Path(root).resolve();out=Path(out).resolve();need(not out.exists() and not out.is_relative_to(root) and not root.is_relative_to(out),'fresh disjoint pure fixture output')
    code=extract_policy(root,ref);fixture=exact_input(root,ref,FIXTURE,FIXTURE_SHA);out.mkdir(mode=0o700);(out/'Policy.swift').write_bytes(code);(out/'StudyMotionChecks.swift').write_bytes(fixture)
    return dict(policySHA256=sha(code),fixtureSHA256=sha(fixture))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('prepare','verify','extract-pure'));p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);a=p.parse_args()
    if a.mode=='extract-pure':need(a.out is not None,'private pure output required');result=write_pure(Path.cwd(),a.ref,a.out)
    else:need(a.out is None,'unexpected output');result=(prepare if a.mode=='prepare' else verify_after)(Path.cwd(),a.ref)
    print(json.dumps(result,sort_keys=True))
