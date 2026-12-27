"""Exact unique first-allocation successor; diagnostic body and all 219/78 inputs unchanged."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='5bc97596c78d3ae9f209226e97e7a7de7d482193';TREE='5406f9e770d36f7ab084e3281b2ada8ce4b7359d'
PREV='98ed09c9418b77845eeb5abbeab5707ebad1b397'
OLD='.github/workflows/duo-one-owned-boot-disjoint-hinge-or-timeout-v1-d09.yml';OLD_SHA='1f11323aae8d4fdc62426c47c17422bd3bcefe9e8f410f058cb62db79f7f7608'
OLD_MESSAGE='Observe one owned Duo boot with disjoint native hinge or timeout-only probe [duo-one-owned-boot-disjoint-hinge-or-timeout-v1]'
NEW='.github/workflows/duo-one-owned-boot-disjoint-hinge-or-timeout-v1-first-allocation-d09.yml'
MESSAGE='Observe first allocated one owned Duo boot with unchanged disjoint hinge or timeout-only probe [duo-one-owned-boot-disjoint-hinge-or-timeout-v1-first-allocation]'
DIR='ci/duo-dual-owned-boot-first-allocation-draft'
FILES=('README.md','generate.py','receiver.py','test_generate.py')
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p);return git(repo,'show',ref+':'+p)
def once(s,a,b,n):
 need(s.count(a)==n,'exact historical anchor '+a[:80]);return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'historical drift/duplicate successor')
 need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==TREE and git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior actual single workflow')
 git(repo,'merge-base','--is-ancestor',ACT,parent)
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal tree drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==sha(blob(repo,parent,OLD))==OLD_SHA,'exact prior workflow')
 rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
 need(sorted(x.split('\t')[1] for x in rows)==sorted(DIR+'/'+n for n in FILES) and all(x.startswith('100644 blob ') for x in rows),'exact successor package')
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact generator')
 text=raw.decode();block=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S);need(block is not None,'existing pin block')
 pins={}
 for line in block[1].splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'original pin drift')
  pins[m[2]]=m[1]
 need(len(pins)==219,'exact original 219 pins')
 for p in {p.rsplit('/',1)[0] for p in pins if p.startswith('ci/') and '-draft/' in p}:
  need(row(repo,parent,p)==row(repo,ACT,p),'exact historical complete support folder '+p)
 refs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',text)
 need(len(refs)==78 and len({r for _,r in refs})==78,'exact original 78 refs')
 chain=git(repo,'rev-list','--first-parent','--max-count=1023',parent).decode().splitlines();counts={}
 for old,r in refs:
  need(git(repo,'rev-parse',ACT+'~'+old).decode().strip()==r and r in chain,'actual historical and current ancestry')
  git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<1024,'bound exhausted')
 need(max(counts.values())+8>=512,'1024 still necessary')
 for r,t in re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = ([a-f0-9]{40})',text):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'original tree pin')
 s=once(text,PREV,parent,3);s=once(s,OLD,NEW,3);s=once(s,OLD_MESSAGE,MESSAGE,2)
 for old,r in refs:
  s=once(s,f'HEAD~{old})" = "{r}"',f'HEAD~{counts[r]})" = "{r}"',1)
 s,n=re.subn(r'(?m)(git rev-list --first-parent --count HEAD\)" -ge )\d+',lambda m:m[1]+str(max(counts.values())+9),s);need(n==1,'exact depth boundary')
 s,n=re.subn(r'(?m)(git rev-parse HEAD:ci\)" = ")[a-f0-9]{40}"',lambda m:m[1]+git(repo,'rev-parse',parent+':ci').decode().strip()+'"',s);need(n==1,'exact current ci tree')
 anchor='          phase=ONE_OWNED_BOOT_DISJOINT_DIAGNOSTIC\n'
 need(s.split(anchor,1)[1]==text.split(anchor,1)[1],'exact native, budget, encryption, transfer and cleanup suffix unchanged')
 need(s.count("github.run_attempt == '1'")==1 and 'timeout-minutes: 48' in s and '--depth=1024' in s,'strict first allocation')
 return s,pins,counts
def verify(repo,parent,head):
 s,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE and git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==s.encode(),'exact unique activation child')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_FIRST_ALLOCATION_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
