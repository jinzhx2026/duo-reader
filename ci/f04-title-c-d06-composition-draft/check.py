"""F04 literal title plus C/D06 independent focus38; source only."""
import argparse,hashlib,json,subprocess as sp,sys,tempfile,types
from pathlib import Path
sys.dont_write_bytecode=True
DIR='ci/f04-title-c-d06-composition-draft';BASE='0f1c43455403e46f0696b3e3cddf9dc10176b724';BASE_TREE='a6210329038af29d93bebf31667f8b1e8ecedb4c'
TITLE='c6157995483973b0a9ea2aa36ca1c4e1643e9cb4';TITLE_TREE='eaed4f21f1bd2c609da32e85248d32bc2e415e45'
PROOF='cc17ea60e127a8e0334a6c2801d0da0b671c99df';PROOF_TREE='bcfc65785f1541d151c29738cc8776e648c56c95'
MANIFEST='ci/c-d06-selected-composition-draft/manifest.json';MANIFEST_SHA='4f112f64756c5d1a46d0af136c10c62e3113a6bde374f55d4fe5ab7b31f969d1'
F='ci/f04-selected37-source-draft/scope.py';F_SHA='4826fb3890d26d55dd408e17ee9c7a0e48964e4479c579acf564d8eca00998d3'
T='ci/f04-literal-title-draft/check.py';T_SHA='a246728adae97658ac90945e867077f2fdc30e1b6d99dcfe70b67a412bd378b8'
C='ci/c-speech-terminal-linux-draft/prepare.py';C_SHA='d1fdcaa0e564780e4d3527addff3025030f1e16dddf828ad075be36072806264'
D='ci/d06-authorized-language-fallback-draft/test_source.py';D_SHA='173e3bb08beb0d9c4bcb640eda02de83a1d88bda707bb3a3ad5708c0e5dd8def'
LAMP='DuoReader/ReadingLamp.swift';POLICY='DuoReader/SourcePolicy.swift';CIT='DuoReader/CitationReview.swift';ATLAS='DuoReader/AtlasPresentation.swift'
PRE={LAMP:'a3ce55fb5a9d114f7dadff285f9264b157e3749366995b0c81ec3c3bd93f9e34',POLICY:'f7d0598062cb8e100f6cf493355d91496e4b8308bc835162abe41a39fbfc522d',CIT:'b8f2d7dcd59d0d16139b9413a0bbb72f81f752cbc4de4e4795885ccfbbd742d5',ATLAS:'f387a4f765a05ed9ceda508af4ee8bce2ddfaf33183e6a3f2688608b4c494dbb'}
POST={LAMP:'d23ee8a9a0c5a6ae8581b80b2952432dcd0cd0d2b04e474c3798e0daf4bcf6e6',POLICY:'cc0c16765d4cb26b264077590f8df2bc6615cbe1899c3704817061341ac620b2',CIT:'ec1366ee4ffe701fdd8bddfedfd577178a88c0198334c78f42c0e17513753fdf',ATLAS:'156c35aea520dd860e776335f24689485ddecd4ef66506ee5af00f6f4f184567'}
PINS={'ci/c-speech-cancel-terminal-draft/speech-cancel-terminal.patch':'3de539c2e4cae9b63774134f28c29bc5c2b6f88e15ee5251147335d6911f7c8e','ci/d06-authorized-language-fallback-draft/language-current-fix.patch':'93eba883b9d58f26e24f878cf96297aa106237270b7c3836405070622458dc1a','ci/f04-literal-title-draft/literal-title.patch':'a926c631ea3626cb586fb11fdbf1f6a78aa2f09c70c092009e11d15441e95f9f'}
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def hashes(rows):return {n:sha(b) for n,b in rows.items()}
def mapsha(rows):return sha(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120,umask=0o022)
def exact(root,n,h):
 p=root/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(root,'show','HEAD:'+n)==git(root,'show',BASE+':'+n),'exact frozen source '+n);return raw
def mod(root,n,h):
 m=types.ModuleType(Path(n).stem);m.__file__=str(root/n);exec(compile(exact(root,n,h),m.__file__,'exec'),m.__dict__);return m
def orders(before,patches):
 need(hashes(before)==PRE,'exact four preimages');out=[]
 for order in ((0,1,2),(2,1,0)):
  with tempfile.TemporaryDirectory(prefix='f04-c-d06-composition-') as td:
   top=Path(td);tree=top/'tree';tree.mkdir()
   for n,b in before.items():
    p=tree/n;p.parent.mkdir(exist_ok=True);p.write_bytes(b);p.chmod(0o644)
   want=PRE.copy()
   def verify():
    need(hashes({n:(tree/n).read_bytes() for n in before})==want and all((tree/n).stat().st_mode&0o777==0o644 for n in before),'exact step modes/bytes')
    need({str(p.relative_to(tree)) for p in tree.rglob('*') if p.is_file() or p.is_symlink()}==set(before),'exact four-path scope')
   for i in order:
    p=top/str(i);scope,raw=patches[i];p.write_bytes(raw)
    names={x.split(b'\t',2)[2].decode() for x in git(tree,'apply','--numstat','-z',str(p)).split(b'\0') if x};need(names==set(scope),'exact patch path scope')
    git(tree,'apply','--check','--whitespace=error',str(p));git(tree,'apply','--whitespace=error',str(p))
    want.update({n:POST[n] for n in scope});verify()
   out.append({n:(tree/n).read_bytes() for n in before})
   for i in reversed(order):
    p=top/str(i);scope,_=patches[i];git(tree,'apply','--reverse','--check',str(p));git(tree,'apply','--reverse',str(p))
    want.update({n:PRE[n] for n in scope});verify()
   need(all((tree/n).read_bytes()==before[n] for n in before),'exact original restored')
 need(out[0]==out[1] and hashes(out[0])==POST,'both groups in opposite orders byte-identical')
 return out[0]
def load(root):
 root=Path(root).resolve();need(Path.cwd().resolve()==root,'exact source checkout cwd');ref=git(root,'rev-parse','HEAD').decode().strip()
 for r,t in ((BASE,BASE_TREE),(TITLE,TITLE_TREE),(PROOF,PROOF_TREE)):
  need(git(root,'rev-parse',r+'^{tree}').decode().strip()==t,'exact frozen source tree');git(root,'merge-base','--is-ancestor',r,ref)
 m=json.loads(exact(root,MANIFEST,MANIFEST_SHA));prior=m['independentF04'];need(len(prior['focusMap'])==37 and len(prior['fullMap'])==131 and mapsha(prior['focusMap'])==prior['newFocus'] and mapsha(prior['fullMap'])==prior['newFull'],'exact official C/D06 independent F04 map')
 f=mod(root,F,F_SHA);t=mod(root,T,T_SHA);c=mod(root,C,C_SHA);d=mod(root,D,D_SHA)
 rows,r=f.source(root);title,host,fixture,titlemap=t.load(root);chelper,cfixture=c.derive(root,ref)
 raws=[exact(root,p,h) for p,h in PINS.items()]
 dold,dnew,drules=d.source(root,raws[1])
 need(hashes(rows)==r['sourceSHA256'] and len(rows)==131 and hashes({n:rows[n] for n in PRE})==PRE,'exact selected37 full base')
 need({n for n in title if title[n]!=rows[n]}=={CIT,ATLAS} and titlemap=='8af3b66cb1ac4497d354f6dfaad99a2962dad9cea00eb9e47f29220e5f42ec1a','exact independent literal-title proof source')
 after=orders({n:rows[n] for n in PRE},[((LAMP,),raws[0]),((POLICY,),raws[1]),((CIT,ATLAS),raws[2])])
 need(after[POLICY]==dnew and all(after[n]==title[n] for n in (CIT,ATLAS)) and dold==rows[POLICY],'exact independent postimages')
 start=after[LAMP].index(b'// Terminal callbacks can arrive out of order');end=after[LAMP].index(b'private final class LampSpeaker:',start)
 need(b'import Foundation\n\n'+after[LAMP][start:end]==chelper and sha(chelper)==c.HELPER and sha(cfixture)==c.FIXTURE and sha(drules)==d.RULES,'unchanged independent actual C/D06 helper')
 need({n:sha(b) for n,b in host.items()}==t.HOST and sha(fixture)==t.FIXTURE_SHA,'unchanged literal host declarations')
 cd={**hashes(rows),LAMP:POST[LAMP],POLICY:POST[POLICY]};need(cd==prior['fullMap'],'exact previously composed C/D06 independent F04')
 final={**rows,**after};full=hashes(final);focus={n:full[n] for n in set(prior['focusMap'])|{ATLAS}}
 need(len(focus)==38 and len(full)==131 and set(full)==set(prior['fullMap']) and {n for n in full if full[n]!=hashes(rows)[n]}==set(PRE),'exact independent focus38 full131')
 need({**full,**{n:PRE[n] for n in PRE}}==hashes(rows),'exact reversible full map')
 return dict(scope='independent F04 only',previousFocus=prior['newFocus'],previousFull=prior['newFull'],newFocus=mapsha(focus),newFull=mapsha(full),focusMap=focus,fullMap=full,paths={n:dict(before=PRE[n],after=POST[n]) for n in PRE},CActualHelper=sha(chelper),D06ActualHelper=sha(drules),F04ActualDeclarations=t.HOST)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);a=p.parse_args();print(json.dumps(load(a.repo),sort_keys=True,indent=2))
