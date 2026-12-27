"""Dormant selected36 V2 reallocation: bounded1024, same exact compile/receiver."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/combined36-f02-f03-e06-d06-workflow-v2-depth1024-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/combined36-f02-f03-e06-d06-compile-v2-draft';FREEZE='e08cf38247044e5d1c146050d283699a1c2f30c7';TREE='bc6a1710476260c75eddb472801ce9ac0b891933';FOLDER_TREE='b17c658ced0ae4599676b7b97afbd5c8094b2085'
ACT='48d58d7b45b1d12a8b8e350268e5d6428c9a9fff';ACT_TREE='478cd69e0df007977e8c55d0aec4a80814819f7e';ACT_PARENT='7fbac94c85a8bddeba476b8e362e116d3c44b1ca';ACT_PARENT_TREE='78161d76286f00684ad80f81528fc8a791e10d01'
OLD_OUTER='ci/combined36-f02-f03-e06-d06-workflow-v2-draft';OLD_OUTER_TREE='40e9e87aab757b6518d9d7bbfde6df639b533776'
OLD='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2.yml';OLD_SHA='7eafcae05e99da3c0a0c4055b3d8cafd895d3509ccdcd6d07db46106cf8b7d64'
OLD_MESSAGE='Compile exact selected36 F02 F03 E06 D06 with bounded collector aliases V2 [duo-combined36-f02-f03-e06-d06-selected-compile-v2]';OLD_NS='combined36-f02-f03-e06-d06-selected-compile-v2'
DOC='6f5f8328e6617edd26da6679f411c32c92401216';DOC_TREE='753aaa3e79a91a7379c764099da2a8cfa8a68e1c';NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='c0de0cb16611bc8c68710b139d4f0e4373d1a5e03896973125ba998d8074f828'
NEW='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024.yml'
MESSAGE='Compile exact selected36 F02 F03 E06 D06 V2 in fresh bounded depth1024 allocation [duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024]'
NS='combined36-f02-f03-e06-d06-selected-compile-v2-depth1024';MARKER='SELECTED36_F02_F03_E06_D06_APP_COMPILE_V2_DEPTH1024';STATIC='SELECTED36 F02 F03 E06 D06 V2 DEPTH1024 SOURCE ONLY OK'
SCHEMA='COMBINED36-F02-F03-E06-D06-APP-COMPILE-2';BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DEPTH=1024;RESERVE=8
PINS={
 'README.md':'b4fd8f42a034270dfe33677b9fee01b3d9fdc40fa9c29273612dfa4889e562c8',
 'scope.py':'05ed01c3507c7f84ffa93b1e5c8c8b9f618075a86552cda75ce5b5f5c43d9f08',
 'invoke.py':'35f4a48b037c30b5846c0c02e6b2dff5ba9bfcac6d7837a34c7d3fa8280912f4',
 'receipt.py':'cec93fac0f90273d68563e5820d85593bc28008ac91f71c26804be9db2b06799',
 'test_source.py':'165def5ac2f45d760b59d49c2b932560312574efc92d353caea45db4a6a400fb',
 'test_toolchain.py':'97920f7415d2b6131d9c62dfd3d435d01ed971bc58fc76b27c3551d4991162ce',
}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular input '+p);return git(repo,'show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact original template anchor '+a[:80]);return t.replace(a,b)
def prior(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact complete parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'historical actual route unchanged/new path unique')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior actual unallocated activation')
 need(not git(repo,'diff','--name-status',BASE,parent,'--',*PROD),'unchanged formal product scope')
 note=blob(repo,DOC,NOTE);need(sha(note)==NOTE_SHA and b'52095360969' in note and b'48d58d7b45b1d12a8b8e350268e5d6428c9a9fff' in note and b'job\xe6\x97\xa0\xe6\x89\xa7\xe8\xa1\x8c\xe6\xad\xa5\xe9\xaa\xa4\xe3\x80\x81\xe6\x97\xa0artifact' in note,'exact documented unallocated outcome')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact prior actual workflow')
 t=raw.decode();block=t.split("          cat > ../inputs <<'END'\n",1)[1].split('\n          END',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact prior input')
  pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git(repo,'rev-list','--count',r+'..'+ACT)) and f'git merge-base --is-ancestor {r} HEAD' in t,'exact actual historical count')
  refs[r]=git(repo,'rev-parse',r+'^{tree}').decode().strip()
 treepins=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==190 and len(refs)==47 and treepins==refs,'exact prior input/ancestry inventory')
 need(row(repo,parent,SOURCE)=='040000 tree '+FOLDER_TREE+'\t'+SOURCE and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'exact unchanged corrected source')
 need(row(repo,parent,OLD_OUTER)=='040000 tree '+OLD_OUTER_TREE+'\t'+OLD_OUTER and row(repo,parent,OLD_OUTER)==row(repo,ACT_PARENT,OLD_OUTER),'exact unchanged prior outer')
 for n,h in PINS.items():need(pins[SOURCE+'/'+n]==h and sha(blob(repo,FREEZE,SOURCE+'/'+n))==h,'exact corrected prior source pin')
 for r,h in {ACT:ACT_TREE,ACT_PARENT:ACT_PARENT_TREE,DOC:DOC_TREE}.items():
  need(r not in refs,'unique new provenance');refs[r]=h
 chain=git(repo,'rev-list','--first-parent','--max-count='+str(DEPTH-1),parent).decode().splitlines();counts={}
 for r,h in refs.items():
  need(r in chain and git(repo,'rev-parse',r+'^{tree}').decode().strip()==h,'exact pinned first-parent ancestry tree')
  git(repo,'merge-base','--is-ancestor',r,parent)
  n=chain.index(r)+1;need(int(git(repo,'rev-list','--count',r+'..'+parent))+1==n,'first-parent and total count agree');counts[r]=n
 need(max(counts.values())+RESERVE<DEPTH,'bounded1024 reserve insufficient')
 need(OLD not in pins,'new prior activation input');pins[OLD]=OLD_SHA
 return t,pins,refs,counts
def source(repo,parent):
 t,pins,refs,counts=prior(repo,parent)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact successor inventory')
 for p in own:
  need(p not in pins,'unique successor input');pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes() and len(pins)==194 and len(refs)==50,'exact committed source and pin/ancestry scope')
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip(),parent
def transform(t,pins,refs,counts,ci,oldci,parent):
 a="          cat > ../inputs <<'END'\n";b='          END\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          git cat-file -e ');end=head.index('          test "$(git show ',start)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse --verify HEAD~{counts[r]})" = "{r}"\n' for r in refs)
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 guards+=f'          test "$(git show {DOC}:{NOTE} | shasum -a 256 | cut -d\' \' -f1)" = "{NOTE_SHA}"\n'
 head=head[:start]+guards+head[end:]
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2);head=once(head,"github.event.before == '"+ACT_PARENT+"'","github.event.before == '"+parent+"'");head=once(head,'          base='+ACT_PARENT+'\n','          base='+parent+'\n')
 head=once(head,'name: Selected36 F02 F03 E06 D06 App Share XCTest compile only V2','name: Selected36 F02 F03 E06 D06 compile-only V2 bounded depth1024 fresh allocation')
 head=once(head,'Exact selected36 V2 compilation and private diagnostic','Exact selected36 V2 bounded1024 and private diagnostic')
 head=once(head,'"$runner_temp/'+OLD_NS,'"$runner_temp/'+NS,2);head=once(head,'--depth=512','--depth=1024')
 tail=once(tail,'SELECTED36 F02 F03 E06 D06 V2 SOURCE ONLY OK',STATIC)
 tail=once(tail,'SELECTED36_F02_F03_E06_D06_APP_COMPILE_V2',MARKER)
 tail=once(tail,OLD_NS,NS,6)
 text=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 need(text.count('actions/upload-artifact@')==1 and text.count(SOURCE+'/invoke.py --repo')==1 and '--depth=1024' in text and 'timeout-minutes: 60' in text and 'duo-d09-root-273' in text and SCHEMA in text and 'workflow_dispatch' not in text and 'simctl' not in tail,'exact one compile-only transport')
 return text
def render(repo,parent):return transform(*source(repo,parent))
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct normal child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent).encode(),'exact one workflow path/bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('SELECTED36 V2 DEPTH1024 SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
