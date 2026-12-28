"""Exact source-only C/D06 two-path overlay on two distinct target maps."""
import argparse,hashlib,json,os,re,subprocess as sp,sys,tempfile,types
from pathlib import Path
sys.dont_write_bytecode=True
ANCHOR='2c45a9e7cca54e2c08d4770d41cb3c4622eedcde'
REFS={ANCHOR:'164d888a686064467cb52c821c73bab12240b0d8','8c8be958b8452c831d737a228fca07caa0ad0273':'62fca5a22ecc85db3649de76921f64963ace2c0a','ce0d36ac7a5403e665611863639d7caf92d18bfb':'985f00b0fd6312e9878355fc613ecc0fa42134bd','13b6a81b33cf5f7e89f939142011ea263746fb9d':'054b70b83b3d41852bd7a3430c88b68e29911b2c','c405f47cfaefef30e0d9844ee43aa9f2d3b777d6':'51dfa47f7e894a5436c84e295e101b72bb57a55a','3476eb48433f124a969edfa8d1ba9c0f89e3a615':'07dfa7719b8b0d0d49cb27594a270d7b68261130'}
# Exact successful C Linux activation and source preparation.
REFS['868bbd0fb6953d7d0f6082c42852d3095f02806c']='599fbb0a2ccdf6da00e6e3256cd93860d43bfb9c';REFS['fcffc9edb6e552964497879548e86b73e5764ab3']='e438960cc6468dc0cd657e2dafdf78f24bca6431'
P='ci/e01-f05-selected-composition-draft';F='ci/f04-selected37-source-draft';C='ci/c-speech-cancel-terminal-draft';D='ci/d06-authorized-language-fallback-draft'
LAMP='DuoReader/ReadingLamp.swift';POLICY='DuoReader/SourcePolicy.swift';B12='DuoReaderUITests/DraftTests.swift';CIT='DuoReader/CitationReview.swift'
PRE={LAMP:'a3ce55fb5a9d114f7dadff285f9264b157e3749366995b0c81ec3c3bd93f9e34',POLICY:'f7d0598062cb8e100f6cf493355d91496e4b8308bc835162abe41a39fbfc522d'}
POST={LAMP:'d23ee8a9a0c5a6ae8581b80b2952432dcd0cd0d2b04e474c3798e0daf4bcf6e6',POLICY:'cc0c16765d4cb26b264077590f8df2bc6615cbe1899c3704817061341ac620b2'}
PINS={P+'/manifest.json':'f922b461c8a330a8cf6b1f7e1948921d0ac10aa2cb47c715b51830740e327f6a',F+'/scope.py':'4826fb3890d26d55dd408e17ee9c7a0e48964e4479c579acf564d8eca00998d3','ci/combined36-f02-f03-e06-d06-compile-v2-draft/scope.py':'05ed01c3507c7f84ffa93b1e5c8c8b9f618075a86552cda75ce5b5f5c43d9f08','ci/c-speech-terminal-linux-draft/prepare.py':'d1fdcaa0e564780e4d3527addff3025030f1e16dddf828ad075be36072806264',C+'/speech-cancel-terminal.patch':'3de539c2e4cae9b63774134f28c29bc5c2b6f88e15ee5251147335d6911f7c8e',D+'/test_source.py':'173e3bb08beb0d9c4bcb640eda02de83a1d88bda707bb3a3ad5708c0e5dd8def',D+'/language-current-fix.patch':'93eba883b9d58f26e24f878cf96297aa106237270b7c3836405070622458dc1a'}
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def hashes(rows):return {n:sha(b) for n,b in rows.items()}
def mapsha(rows):return sha(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,umask=0o022)
def exact(repo,ref,p):
 q=repo/p;raw=q.read_bytes();need(q.resolve()==q and q.is_file() and q.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+p)==git(repo,'show',ANCHOR+':'+p) and sha(raw)==PINS[p],'exact tracked source '+p);return raw
def module(repo,ref,p,name):
 m=types.ModuleType(name);m.__file__=str(repo/p);exec(compile(exact(repo,ref,p),m.__file__,'exec'),m.__dict__);return m
def two_orders(before,patches):
 need(hashes(before)==PRE,'exact two common preimages')
 out=[]
 for order in ((LAMP,POLICY),(POLICY,LAMP)):
  with tempfile.TemporaryDirectory(prefix='c-d06-compose-') as d:
   temp=Path(d);tree=temp/'tree';tree.mkdir()
   for n,b in before.items():
    q=tree/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b);q.chmod(0o644)
   want=PRE.copy()
   for i,n in enumerate(order):
    patch=temp/str(i);patch.write_bytes(patches[n])
    rows=git(tree,'apply','--numstat','-z',str(patch)).strip(b'\0').split(b'\0');need(len(rows)==1 and rows[0].split(b'\t',2)[2].decode()==n,'exact one-path patch')
    git(tree,'apply','--check','--whitespace=error',str(patch));git(tree,'apply','--whitespace=error',str(patch))
    want[n]=POST[n];need(hashes({x:(tree/x).read_bytes() for x in before})==want and all((tree/x).stat().st_mode&0o777==0o644 for x in before),'exact step postimages/modes')
   final={x:(tree/x).read_bytes() for x in before};out.append(final)
   for i,n in reversed(list(enumerate(order))):
    patch=temp/str(i);git(tree,'apply','--reverse','--check','--whitespace=error',str(patch));git(tree,'apply','--reverse','--whitespace=error',str(patch))
    want[n]=PRE[n];need(hashes({x:(tree/x).read_bytes() for x in before})==want and all((tree/x).stat().st_mode&0o777==0o644 for x in before),'exact inverse step')
   need({x:(tree/x).read_bytes() for x in before}==before and {str(q.relative_to(tree)) for q in tree.rglob('*') if q.is_file() or q.is_symlink()}==set(before),'exact original bytes/paths')
 need(out[0]==out[1] and hashes(out[0])==POST,'both patch orders same exact result')
 return out[0]
def overlay(m):
 need({n:m[n] for n in PRE}==PRE,'shared exact target preimages')
 out={**m,**POST};need(set(out)==set(m) and {n for n in out if out[n]!=m[n]}==set(PRE) and {**out,**PRE}==m,'only two existing paths and exact reverse map');return out
def audit(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for r,t in REFS.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact frozen tree');git(repo,'merge-base','--is-ancestor',r,ref)
 for folder,r in ((P,'8c8be958b8452c831d737a228fca07caa0ad0273'),(F,'c405f47cfaefef30e0d9844ee43aa9f2d3b777d6'),(C,'ce0d36ac7a5403e665611863639d7caf92d18bfb'),(D,'13b6a81b33cf5f7e89f939142011ea263746fb9d')):
  need(git(repo,'ls-tree','-r',r,'--',folder)==git(repo,'ls-tree','-r',ref,'--',folder),'exact frozen package '+folder)
 need(not git(repo,'diff','--name-only','1cede001a6f0767e31b81f4980e47b206ff31c60',ref,'--','DuoReader','DuoReaderUITests','Config','Share','project.yml'),'formal product unchanged')
 current=json.loads(exact(repo,ref,P+'/manifest.json'))
 need(len(current['focusMap'])==40 and len(current['fullMap'])==133 and mapsha(current['focusMap'])==current['newFocusSHA']=='625100f2dc19be2d6d514a00f616f3de476f670f3c1c91d99941939020365a3e' and mapsha(current['fullMap'])==current['newFullSHA']=='11f45eea2d9c080790e039de4f173149e2a1afed591da746c458e4339ffdbdab','exact officially verified previous current composition')
 need(all(current['fullMap'][n]==h for n,h in current['focusMap'].items()),'current focus/full identity')
 # Reconstruct the known actual selected36 source bytes, and independently
 # exact F04 selected37 with its actual host-validated dependencies.
 scope=module(repo,ref,'ci/combined36-f02-f03-e06-d06-compile-v2-draft/scope.py','actual_selected36')
 _,selected=scope.assembly(repo);need(len(selected)==36 and mapsha(hashes(selected))==scope.NEW_MAP,'exact compiled selected36')
 f=module(repo,ref,F+'/scope.py','independent_f04_selected37')
 c=module(repo,ref,'ci/c-speech-terminal-linux-draft/prepare.py','actual_c_source_extract')
 d=module(repo,ref,D+'/test_source.py','actual_d06_source_extract')
 patches={LAMP:exact(repo,ref,C+'/speech-cancel-terminal.patch'),POLICY:exact(repo,ref,D+'/language-current-fix.patch')}
 cwd=Path.cwd()
 try:
  os.chdir(repo);frows,frep=f.source(repo);chelper,cfixture=c.derive(repo,ref);dold,dnew,drules=d.source(repo,patches[POLICY])
 finally:os.chdir(cwd)
 ffocus={n:frows[n] for n in set(selected)|{CIT}};need(len(ffocus)==37 and mapsha(hashes(ffocus))==frep['selected37Map'] and mapsha(hashes(frows))==frep['fullMap'],'exact independent F04 full/focus')
 before={n:selected[n] for n in PRE};need(before[POLICY]==dold and all(frows[n]==before[n] for n in PRE) and all(current['fullMap'][n]==PRE[n] for n in PRE),'common exact current and independent preimages')
 after=two_orders(before,patches);need(after[POLICY]==dnew,'exact D06 independently reconstructed candidate')
 cstart=after[LAMP].index(b'// Terminal callbacks can arrive out of order');cend=after[LAMP].index(b'private final class LampSpeaker:',cstart)
 need(b'import Foundation\n\n'+after[LAMP][cstart:cend]==chelper and sha(chelper)==c.HELPER and sha(cfixture)==c.FIXTURE and sha(drules)==d.RULES,'exact independent actual Swift host helper bytes')
 # No F04 merge into current composition; each distinct map advances
 # only these same two paths. Optional B12 stays independent on current.
 curfull=overlay(current['fullMap']);curfocus=overlay(current['focusMap'])
 ffull=overlay(hashes(frows));ffoc=overlay(hashes(ffocus))
 need(all(curfull[n]==h for n,h in curfocus.items()) and all(ffull[n]==h for n,h in ffoc.items()),'exact focus/full containment')
 need({n for n in frows if after.get(n,frows[n])!=frows[n]}==set(PRE),'F04 physical byte overlay scope')
 b12prev='1cf6c74e75ccb4e5b29f9e1067d21356445f10f75c4655c52f866216dba4334c';b12post='75d35cbf5f4631825acbdc8355cab184825335a4a67f0803f8b953b25c9d11cc'
 need(curfull[B12]==b12prev and mapsha({**current['fullMap'],B12:b12post})==current['optionalB12FullSHA'],'exact prior independent B12 layer')
 return dict(anchor=ANCHOR,paths={n:dict(before=PRE[n],after=POST[n]) for n in PRE},CActualHelper=sha(chelper),D06ActualHelper=sha(drules),primary=dict(previousFocus=current['newFocusSHA'],previousFull=current['newFullSHA'],newFocus=mapsha(curfocus),newFull=mapsha(curfull),focusMap=curfocus,fullMap=curfull,optionalB12Full=mapsha({**curfull,B12:b12post})),independentF04=dict(previousFocus=frep['selected37Map'],previousFull=frep['fullMap'],newFocus=mapsha(ffoc),newFull=mapsha(ffull),focusMap=ffoc,fullMap=ffull))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);a=p.parse_args();print(json.dumps(audit(a.repo),sort_keys=True,indent=2))
