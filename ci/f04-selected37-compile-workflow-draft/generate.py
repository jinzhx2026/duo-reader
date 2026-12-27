"""Dormant exact-parent selected37 compile-only successor to actual green selected36."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/f04-selected37-compile-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/f04-selected37-compile-draft';FREEZE='889f425de525e7748359ae4b0edf143709f78f1b';TREE='8762d9c91f68fe01950c5216142dc71f930a56d5';SOURCE_TREE='f5275201e05e1a376910e6e712ab45ea9364fd19'
ASSEMBLY='ci/f04-selected37-source-draft';ASSEMBLY_FREEZE='c405f47cfaefef30e0d9844ee43aa9f2d3b777d6';ASSEMBLY_TREE='51dfa47f7e894a5436c84e295e101b72bb57a55a';ASSEMBLY_FOLDER='0c5aa713592451ee74df2378c387420e742098eb'
ACT='79523b11180041ffaadcdb7b52a444a700226812';ACT_TREE='f3977b8ff6d90bd003c10eab9f5b573137f721b7';ACT_PARENT='38062c60c575fba3d90fff226ecd959ee7ded669'
OLD='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024.yml';OLD_SHA='edfead0d5c03c4d7d06bc2d9f2efc7b3b894a03c66fd23153815702957f9fc8a'
OLD_MESSAGE='Compile exact selected36 F02 F03 E06 D06 V2 in fresh bounded depth1024 allocation [duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024]';OLD_NS='combined36-f02-f03-e06-d06-selected-compile-v2-depth1024'
HOST='253b0de32e9d11f6e00ccf28189ec6c2265b56e1';HOST_TREE='276b249404501392a2403db4516152da352b2534';HOST_PATH='.github/workflows/duo-f04-extracted-live-citation-host-depth1024-v2.yml';HOST_SHA='1f943a3befd096a7b30e421379d68892f0741b9a669ec905e6e10c21c13f164b'
OLD_SOURCE='ci/combined36-f02-f03-e06-d06-compile-v2-draft'
NEW='.github/workflows/duo-f04-selected37-compile-depth1024-v1.yml'
MESSAGE='Compile exact selected37 with host-validated F04 endpoint recheck [duo-f04-selected37-compile-depth1024-v1]'
NS='f04-selected37-compile-depth1024-v1';MARKER='F04_SELECTED37_APP_COMPILE_DEPTH1024_V1';STATIC='F04 SELECTED37 DEPTH1024 SOURCE ONLY OK'
SCHEMA='F04-SELECTED37-APP-COMPILE-1';OLD_SCHEMA='COMBINED36-F02-F03-E06-D06-APP-COMPILE-2'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DEPTH=1024;RESERVE=8
PINS={
 SOURCE+'/README.md':'0a0f68c6b60e7792cb618e0022bebfda6918d96041d13365d1a70675ee31ac22',
 SOURCE+'/scope.py':'53c88e96da9cd3c0893c0ac30f0c4fea0c0ede405f2b79ab266b6ba8b9ead1de',
 SOURCE+'/invoke.py':'39eaadce150926f8dc55b5b76932ee2204197e19708d1deb3e60192171ddf01f',
 SOURCE+'/receipt.py':'bf317a738032540f5df98787860560be166fe6d41086316ad423fb8da8617ad4',
 SOURCE+'/test_compile.py':'79a47ebe55022d099bf87cb19de14420178ba974883b6f3046aa34acf285ed0a',
 ASSEMBLY+'/README.md':'19f04cb614faa584079735d776685579649cc7d7ae61a327b96b5c1378f73387',
 ASSEMBLY+'/scope.py':'4826fb3890d26d55dd408e17ee9c7a0e48964e4479c579acf564d8eca00998d3',
 ASSEMBLY+'/test_scope.py':'54309a8a6a1ec99cc5d9cdc623d091e0e40067e74bf83915ada2cc2657dc93af',
 'ci/f04-live-citation-host-draft/prepare.py':'0f815639883123dfd6045a7a29af7d0105b39a3d88fa475e3efaeca32f468c14',
 'ci/f04-live-citation-recheck-draft/live-citation-recheck.patch':'951da7b61da7ff24413fd0b06aadac801bed2f81b37e83aab69e64cd4bc18b79',
 OLD:OLD_SHA,HOST_PATH:HOST_SHA}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular input '+p);return git(repo,'show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact original template anchor '+a[:80]);return t.replace(a,b)
def source(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact complete parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW) and not git(repo,'log','--format=%H',HOST+'..'+parent,'--',HOST_PATH),'historical actual route unchanged/new path unique')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact successful actual activation')
 need(git(repo,'diff-tree','--no-commit-id','--name-status','-r',HOST).decode().strip()=='A\t'+HOST_PATH,'exact actual extracted host activation')
 need(not git(repo,'diff','--name-status',BASE,parent,'--',*PROD),'unchanged formal product scope')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact successful template')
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
 need(len(pins)==194 and len(refs)==50 and treepins==refs,'exact old actual input/ancestry inventory')
 for folder,ref,tree in ((SOURCE,FREEZE,SOURCE_TREE),(ASSEMBLY,ASSEMBLY_FREEZE,ASSEMBLY_FOLDER)):
  need(row(repo,parent,folder)==row(repo,ref,folder)=='040000 tree '+tree+'\t'+folder,'exact frozen source package')
 for p,h in PINS.items():
  ref=FREEZE if p.startswith(SOURCE+'/') else ASSEMBLY_FREEZE if p.startswith(ASSEMBLY+'/') else ACT if p==OLD else HOST if p==HOST_PATH else ASSEMBLY_FREEZE
  need(p not in pins and sha(blob(repo,ref,p))==sha(blob(repo,parent,p))==h,'exact new input '+p);pins[p]=h
 for r,h in {ACT:ACT_TREE,HOST:HOST_TREE,FREEZE:TREE,ASSEMBLY_FREEZE:ASSEMBLY_TREE}.items():
  need(r not in refs,'unique new provenance');refs[r]=h
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact successor inventory')
 for p in own:
  need(p not in pins,'unique successor input');pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes() and len(pins)==209 and len(refs)==54,'exact committed source and pin/ancestry scope')
 chain=git(repo,'rev-list','--first-parent','--max-count='+str(DEPTH-1),parent).decode().splitlines();counts={}
 for r,h in refs.items():
  need(r in chain and git(repo,'rev-parse',r+'^{tree}').decode().strip()==h,'exact pinned first-parent ancestry tree')
  git(repo,'merge-base','--is-ancestor',r,parent)
  n=chain.index(r)+1;need(int(git(repo,'rev-list','--count',r+'..'+parent))+1==n,'first-parent and total count agree');counts[r]=n
 need(max(counts.values())+RESERVE<DEPTH,'bounded1024 reserve insufficient')
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip(),parent
def transform(t,pins,refs,counts,ci,oldci,parent):
 a="          cat > ../inputs <<'END'\n";b='          END\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          git cat-file -e ');end=head.index('          test "$(git show ',start)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse --verify HEAD~{counts[r]})" = "{r}"\n' for r in refs)
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 head=head[:start]+guards+head[end:]
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2);head=once(head,"github.event.before == '"+ACT_PARENT+"'","github.event.before == '"+parent+"'");head=once(head,'          base='+ACT_PARENT+'\n','          base='+parent+'\n')
 head=once(head,'name: Selected36 F02 F03 E06 D06 compile-only V2 bounded depth1024 fresh allocation','name: F04 selected37 compile-only bounded depth1024')
 head=once(head,'Exact selected36 V2 bounded1024 and private diagnostic','Exact F04 selected37 and private compile diagnostic')
 head=once(head,'"$runner_temp/'+OLD_NS,'"$runner_temp/'+NS,2)
 head=once(head,'  group: duo-d09-root-273\n','  group: duo-f04-independent-host-273\n')
 tail=once(tail,'grep -Fq "SCHEMA=\''+OLD_SCHEMA+'\'" '+OLD_SOURCE+'/invoke.py','grep -Fq "\''+SCHEMA+'\'" '+SOURCE+'/invoke.py')
 tail=once(tail,'          python3 -B '+OLD_SOURCE+'/test_toolchain.py "$PWD" -q 3>&-\n          python3 -B '+OLD_SOURCE+'/test_source.py "$PWD" -q 3>&-','          python3 -B '+SOURCE+'/test_compile.py "$PWD" -q 3>&-')
 tail=once(tail,OLD_SOURCE+'/invoke.py --repo',SOURCE+'/invoke.py --repo')
 tail=once(tail,OLD_SCHEMA,SCHEMA,2)
 tail=once(tail,'SELECTED36 F02 F03 E06 D06 V2 DEPTH1024 SOURCE ONLY OK',STATIC)
 tail=once(tail,'SELECTED36_F02_F03_E06_D06_APP_COMPILE_V2_DEPTH1024',MARKER)
 tail=once(tail,OLD_NS,NS,6)
 tail=once(tail,'Transfer only selected36 compile ciphertext','Transfer only F04 selected37 compile ciphertext')
 tail=once(tail,'Remove only this selected36 compile transfer','Remove only this F04 selected37 compile transfer')
 text=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 need(text.count('actions/upload-artifact@')==1 and text.count(SOURCE+'/invoke.py --repo')==1 and '--depth=1024' in text and 'timeout-minutes: 60' in text and '  group: duo-f04-independent-host-273\n' in text and 'cancel-in-progress: false' in text and 'github.event.repository.private == false' in text and SCHEMA in text and 'workflow_dispatch' not in text and 'simctl' not in tail,'exact one compile-only transport')
 return text
def render(repo,parent):return transform(*source(repo,parent))
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct normal child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent).encode(),'exact one workflow path/bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F04 SELECTED37 DEPTH1024 SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
