"""Dormant one exact bare Duo readiness rebind; no native invocation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='d1506e951d555e0bc884aba00c77a3262edc4a2e';ACT_TREE='d5ff802ece9830933fbd6d17e1116af05f3dc94a'
PREV='31b3df6a3141536996ed83f6fc54e628df3c533b'
OLD='.github/workflows/duo-current-image-same-host-owned-boot-d09-v2.yml';OLD_SHA='9dcb1d41cff7b285f4e5d2224c3315181095661fc340ded4f2e9de97d6978d3a'
OLD_MESSAGE='Verify exact Duo 27.3 provision and owned boot [duo-same-host-boot-v2]'
NEW='.github/workflows/duo-current-image-bare-owned-readiness-v3.yml'
MESSAGE='Observe first allocated bare Duo 27.3 same-host runtime and owned boot readiness [duo-bare-owned-readiness-v3]'
DIR='ci/duo-bare-readiness-rebind-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/duo-current-image-same-host-boot-draft';FREEZE='b492d5d2dbad8520976c363d1e96a169b7bd159f';SOURCE_TREE='fbe512ea9317936e1ed492ab1468363f744680bf'
BASE='de2f9c57f752ec1bc0b961b2becc6a8107b866e5';BASE_TREE='2e43fb72cfad9054cfe19472422d89a4657184e4'
CAPACITY='4da2358e7c7fdbf898b523ea01162f72a36b9484'
FORMAL=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def sha(x):return hashlib.sha256(x).hexdigest()
def row(repo,ref,p):return git(repo,'ls-tree','-z',ref,'--',p)
def blob(repo,ref,p):
 need(re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',row(repo,ref,p)),'exact regular blob')
 return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact prior template anchor');return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'unique new path unchanged old')
 need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==ACT_TREE and git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior zero-step activation')
 need(git(repo,'rev-parse',BASE+'^{tree}').decode().strip()==BASE_TREE and git(repo,'rev-parse',FREEZE+':'+SOURCE).decode().strip()==SOURCE_TREE and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE)==row(repo,ACT,SOURCE),'exact frozen bare readiness')
 need(not git(repo,'diff','--name-only',ACT,parent,'--',*FORMAL),'unchanged formal source')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and blob(repo,parent,OLD)==raw,'exact prior workflow')
 text=raw.decode();a="          cat > ../pins <<'PINS'\n";b='          PINS\n'
 head,tail=text.split(a,1);body,tail=tail.split(b,1)
 pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact original pin')
  pins[m[2]]=m[1]
 need(len(pins)==7,'exact old seven source files')
 paths=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(paths)=={DIR+'/'+n for n in FILES},'exact own folder')
 own={p:sha(blob(repo,parent,p)) for p in paths};need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact generator')
 pins.update(own);pins[OLD]=OLD_SHA
 chain=git(repo,'rev-list','--first-parent','--max-count=1023',parent).decode().splitlines();counts={}
 for ref in (BASE,FREEZE,ACT,PREV,CAPACITY):
  need(ref in chain,'bounded exact ancestor missing');git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=chain.index(ref)+1;need(counts[ref]+8<1024,'bounded1024 reserve exhausted')
 need(max(counts.values())+8>=512,'1024 required')
 oldcount=int(git(repo,'rev-list','--count',BASE+'..'+ACT));need(oldcount==686,'exact old depth count')
 count=int(git(repo,'rev-list','--count',BASE+'..'+parent))+1
 head=once(head,PREV,parent,3);head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2);head=once(head,"= '686'","= '"+str(count)+"'")
 head=once(head,'name: Duo current xcode-27 same-host owned boot readiness','name: Duo first allocated bare runtime and owned boot readiness')
 # Public anonymous fetch and exact minimal child environment; no workflow token authority.
 head=once(head,'permissions:\n  contents: read','permissions: {}')
 head=once(head,'          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1\n','          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1\n          unset GH_TOKEN GITHUB_TOKEN ACTIONS_RUNTIME_TOKEN GITHUB_ENV GITHUB_OUTPUT GITHUB_STEP_SUMMARY\n')
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{counts[r]})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r in counts)
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=''.join(f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",ACT+":"+p).decode().strip()}"\n' for p in FORMAL)
 result=head+guards+a+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+b+tail
 need(result.split("          phase=same-host\n",1)[1]==text.split("          phase=same-host\n",1)[1] and "github.run_attempt == '1'" in result and 'timeout-minutes: 30' in result and 'upload-artifact' not in result and 'workflow_dispatch' not in result,'unchanged native suffix/one free job')
 return result,pins,counts
def verify(repo,parent,head):
 result,_,_=render(repo,parent);need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE and git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==result.encode(),'exact only new workflow')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_BARE_READINESS_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
