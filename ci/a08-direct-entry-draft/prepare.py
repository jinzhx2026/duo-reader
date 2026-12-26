"""Exact ordered A08 addition after the actually compiled combined36 product scope."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp
from pathlib import Path
DRAFT='ci/a08-direct-entry-draft';PATCH=DRAFT+'/direct-note-entry.patch';FIXTURE=DRAFT+'/A08DirectEntryUITests.swift';PRODUCT='DuoReader/ReaderScreen.swift';DEST='DuoReaderUITests/A08DirectEntryUITests.swift';CASE='DuoReaderUITests/A08DirectEntryUITests/testDirectNoteEditorAndAtlasInitialFocusReturn'
BASE='ci/combined36-purge-filelist-draft/run.py';BASE_SHA='727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75';COMPILED='78e94919ff2500b96f36e271248faf99b0763621';COMPILED_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';PRE='0a15a1036836b55a3dc5cb0a2e9c6a5e1bd3817b12302615e7de412ae2174b91';POST='edb3a5fad3830855c2f16d9b8d5de132fba20ad0ea471f30ffdf8a81c0b38aa3';OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='5e8a28e2ea276d957037b4e2c61ef69d8244ad1ebec73884172f46c8cf9613e2';PATCH_SHA='6540e9b017d5aed8d0ff698423548683477597e0b48af6a4574258276d84d205';TEST_SHA='9e4538a83480c6b334466ff931c84a341aa265639428fb741775135b53766a63'
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
SUPPORT={'DuoReader/StarAtlas.swift':'a6f1fc07f7839655db301d9bcb3fb523e3c2f76070dfe9e5be7f07872c5276e9','DuoReader/ReadingNote.swift':'bc8a7fe3eb4caa108e9a8f0dc2818859003b50e5828af8f2fec06bb8324a633a','DuoReader/LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8','DuoReaderUITests/FolioTests.swift':'ef4858e6f6a4bf6074a84a3c73f2d26e6e9b8d900b2f2b75d0a40771bbeb940b','DuoReaderUITests/ReadingModeVideoTests.swift':'2ec960a4643b771509ba59ea98d12178024b1a39cb0a8491006010993ac06ace'}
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
    need(git(root,'rev-parse',COMPILED+'^{tree}').decode().strip()==COMPILED_TREE,'exact actual prior compile ancestry');git(root,'merge-base','--is-ancestor',COMPILED,ref);exact_input(root,ref,BASE,BASE_SHA)
    spec=importlib.util.spec_from_file_location('a08_exact_combined36',root/BASE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);runner,c,third,prior,old,follow,manifest,finalmap,g,first,filelist=m.load(root,ref);initial,final=follow.reconstruct(root,ref);hashes={n:sha(v) for n,v in final.items()};need(len(initial)==len(final)==36 and hashes==finalmap and mapsha(hashes)==OLD_MAP and hashes[PRODUCT]==PRE,'exact previous complete compiled36')
    expected={**hashes,PRODUCT:POST};need(mapsha(expected)==NEW_MAP,'exact new product complete map')
    for n,h in SUPPORT.items():need(sha(regular(root,n))==h,'exact unchanged editor/Atlas/history support '+n)
    return root,old,follow,g,initial,final,expected

def verify_after(root,ref):
    root,old,follow,g,initial,final,expected=reconstruct(root,ref);tracked={n for n,v in initial.items() if v is not None};untracked=set(initial)-tracked|{DEST};names=lambda raw:set(raw.decode().rstrip('\0').split('\0'))-{''}
    need(names(git(root,'diff','--no-ext-diff','--name-only','-z',ref,'--',*SCOPE))==tracked and names(git(root,'ls-files','--others','-z','--',*SCOPE))==untracked,'only exact combined36 plus one successor test source scope')
    need({n:sha(regular(root,n)) for n in final}==expected and all(stat.S_IMODE((root/n).lstat().st_mode)==0o644 for n in final),'complete precise 36 product postimages');need(sha(regular(root,DEST))==TEST_SHA and stat.S_IMODE((root/DEST).lstat().st_mode)==0o644,'exact successor actual UI test');git(root,'diff','--check');return dict(version='A08-DIRECT-ENTRY-1',case=CASE,commit=ref,previousCompile=COMPILED,sourcePaths=36,productMap=NEW_MAP,changed={PRODUCT:POST},test={DEST:TEST_SHA},scope='actual-curated-fixed-comparison-fixture-not-physical-hinge')

def prepare(root,ref):
    root,old,follow,g,initial,final,expected=reconstruct(root,ref);old.verify_prepared(root,ref,follow,g);exact_input(root,ref,PATCH,PATCH_SHA);test=exact_input(root,ref,FIXTURE,TEST_SHA);need(not (root/DEST).exists() and not (root/DEST).is_symlink(),'existing successor fixture prohibited')
    names={x.split(b'\t',2)[2].decode() for x in git(root,'apply','--numstat','-z',PATCH).split(b'\0') if x};need(names=={PRODUCT},'only current anchor ReaderScreen action permitted')
    git(root,'apply','--check','--whitespace=error',PATCH);git(root,'apply','--whitespace=error',PATCH);(root/PRODUCT).chmod(0o644)
    with (root/DEST).open('xb') as f:f.write(test)
    (root/DEST).chmod(0o644);return verify_after(root,ref)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('prepare','verify'));p.add_argument('--ref',required=True);a=p.parse_args();print(json.dumps((prepare if a.mode=='prepare' else verify_after)(Path.cwd(),a.ref),sort_keys=True))
