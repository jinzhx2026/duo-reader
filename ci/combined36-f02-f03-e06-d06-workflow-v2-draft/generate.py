"""Dormant selected36 V2 bounded collector alias outer from actual blocked V1."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='0f3a3a0c55d4da82aeed309157ea3e6546b66e0c';ACT_TREE='01e6390d667843959ab2c24ba03c6d0166229549';ACT_PARENT='6ba31344ec3053642da0fae9ecab09077bf0de18'
OLD='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile.yml';OLD_SHA='0a2c38bf65b7a39947ee5daac074a8302d6de3c8ed9964844f47256ebca2c04b'
OLD_MESSAGE='Compile exact selected36 F02 F03 E06 D06 App Share XCTest only [duo-combined36-f02-f03-e06-d06-selected-compile]'
OLD_NS='combined36-f02-f03-e06-d06-selected-compile';OLD_SOURCE='ci/combined36-f02-f03-e06-d06-compile-draft'
OLD_FREEZE='a522d0bb53fda4976f5fdeb8994340ca93160c0d';OLD_OUTER='3dbbd0e14ae269b3de1cc5d1f307af9979336fb7';OLD_OUTER_TREE='708edf54f1666abbf3ad97c3e9bd4f9c743aaee7'
DOC='6827a3396f4ed87a35a2542bc4c0dee830c1875e';DOC_TREE='94a78d0bae4e9332a6ca0994a583bdbfbd7a1d36'
NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='50670b641bf09750ea97a40f48b15d41e81bc501ef69f412de654dd5119863f1'
SOURCE='ci/combined36-f02-f03-e06-d06-compile-v2-draft';DIR='ci/combined36-f02-f03-e06-d06-workflow-v2-draft'
V2_FIRST='b374eba3b5bff271d645e7b3fa94b6bfbfab31f7';V2_FIRST_TREE='baab3ebe7bcdf035f4cf99fcf9d6b4cd956c8b8c'
FREEZE='e08cf38247044e5d1c146050d283699a1c2f30c7';TREE='bc6a1710476260c75eddb472801ce9ac0b891933';FOLDER_TREE='b17c658ced0ae4599676b7b97afbd5c8094b2085'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
NEW='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2.yml'
MESSAGE='Compile exact selected36 F02 F03 E06 D06 with bounded collector aliases V2 [duo-combined36-f02-f03-e06-d06-selected-compile-v2]'
NS='combined36-f02-f03-e06-d06-selected-compile-v2';MARKER='SELECTED36_F02_F03_E06_D06_APP_COMPILE_V2';STATIC='SELECTED36 F02 F03 E06 D06 V2 SOURCE ONLY OK';SCHEMA='COMBINED36-F02-F03-E06-D06-APP-COMPILE-2'
FILES=('README.md','generate.py','test_generate.py')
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
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular source '+p)
 return git(repo,'show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact prior anchor '+a[:80]);return t.replace(a,b)
def package(repo,parent,folder,names,ref=None):
 paths=git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines();need(set(paths)=={folder+'/'+n for n in names},'exact package inventory')
 if ref:need(row(repo,parent,folder)==row(repo,ref,folder),'immutable package tree')
 return {p:sha(blob(repo,parent,p)) for p in paths}
def prior(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact complete parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'prior actual path unchanged/new path unique')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact actual blocked activation')
 need(not git(repo,'diff','--name-status',BASE,parent,'--',*PROD),'formal product unchanged')
 note=blob(repo,DOC,NOTE);need(sha(note)==NOTE_SHA and b'52092794978' in note and b'COLLECT_SHA' in note and b'AttributeError' in note,'exact public actual blocker provenance')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact actual V1 workflow')
 t=raw.decode();block=t.split("          cat > ../inputs <<'END'\n",1)[1].split('\n          END',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact prior historical input')
  pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git(repo,'rev-list','--count',r+'..'+ACT)) and f'git merge-base --is-ancestor {r} HEAD' in t,'exact prior ancestry count')
  refs[r]=git(repo,'rev-parse',r+'^{tree}').decode().strip()
 treepins=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==180 and len(refs)==42 and treepins==refs,'exact prior input/ancestry inventory')
 for r,h in {ACT:ACT_TREE,OLD_OUTER:OLD_OUTER_TREE,DOC:DOC_TREE,V2_FIRST:V2_FIRST_TREE,FREEZE:TREE}.items():
  need(r not in refs,'unique new historical ref');refs[r]=h
 for r,h in refs.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==h,'exact source/actual tree');git(repo,'merge-base','--is-ancestor',r,parent)
 counts={r:int(git(repo,'rev-list','--count',r+'..'+parent))+1 for r in refs}
 need(max(counts.values())+8<512,'bounded512 reserve insufficient')
 need(row(repo,parent,SOURCE)=='040000 tree '+FOLDER_TREE+'\t'+SOURCE,'exact V2 source package')
 need(git(repo,'diff','--no-renames','--name-status',V2_FIRST,FREEZE,'--',SOURCE).decode().strip()=='M\t'+SOURCE+'/test_toolchain.py','only disjoint regression scratch test changed')
 need(sha(blob(repo,V2_FIRST,SOURCE+'/test_toolchain.py'))=='2f049ac4e18705859d95fb6173c382129dda4bbd38406d30e986b09c2f3685a0','exact first test source')
 new=package(repo,parent,SOURCE,PINS,FREEZE);need(new=={SOURCE+'/'+n:h for n,h in PINS.items()},'exact V2 source files')
 need(not set(pins)&set(new) and OLD not in pins,'unique new source inputs');pins.update(new);pins[OLD]=OLD_SHA
 return t,pins,refs,counts
def source(repo,parent):
 t,pins,refs,counts=prior(repo,parent);own=package(repo,parent,DIR,FILES)
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed new outer')
 need(not set(pins)&set(own),'unique outer inputs');pins.update(own);need(len(pins)==190,'exact total input pins')
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip(),parent
def transform(t,pins,refs,counts,ci,oldci,parent):
 a="          cat > ../inputs <<'END'\n";b='          END\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          git cat-file -e ');end=head.index('          git ls-tree -r HEAD -- '+OLD_SOURCE,start)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n' for r in refs)
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 guards+=f'          test "$(git show {DOC}:{NOTE} | shasum -a 256 | cut -d\' \' -f1)" = "{NOTE_SHA}"\n'
 guards+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 head=head[:start]+guards+head[end:]
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2);head=once(head,ACT_PARENT,parent,2)
 head=once(head,'name: Selected36 F02 F03 E06 D06 App Share XCTest compile only','name: Selected36 F02 F03 E06 D06 App Share XCTest compile only V2')
 head=once(head,'Exact selected36 compilation and private diagnostic','Exact selected36 V2 compilation and private diagnostic')
 head=once(head,'"$runner_temp/'+OLD_NS,'"$runner_temp/'+NS,2)
 changes=((OLD_SOURCE+'/invoke.py',SOURCE+'/invoke.py',2),(OLD_SOURCE+'/test_source.py',SOURCE+'/test_source.py',1),('COMBINED36-F02-F03-E06-D06-APP-COMPILE-1',SCHEMA,3),('SELECTED36 F02 F03 E06 D06 SOURCE ONLY OK',STATIC,1),('SELECTED36_F02_F03_E06_D06_APP_COMPILE',MARKER,1),(OLD_NS,NS,6))
 for x,y,n in changes:tail=once(tail,x,y,n)
 line='          python3 -B '+SOURCE+'/test_source.py "$PWD" -q 3>&-'
 tail=once(tail,line,'          python3 -B '+SOURCE+'/test_toolchain.py "$PWD" -q 3>&-\n'+line)
 t=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 need(t.count('actions/upload-artifact@')==1 and t.count(SOURCE+'/invoke.py --repo')==1 and '--depth=512' in t and 'timeout-minutes: 60' in t and 'duo-d09-root-273' in t and 'workflow_dispatch' not in t and 'simctl' not in tail,'exact single compile-only route')
 return t
def render(repo,parent):return transform(*source(repo,parent))
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct activation identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent).encode(),'exact one workflow bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('SELECTED36 V2 COMPILE ONLY SCOPE OK')
 else:sys.stdout.write(render(a.repo,a.parent))
