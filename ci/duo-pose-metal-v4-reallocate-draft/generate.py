"""Exact unallocated V4 Duo pose outer rebind; no native or workflow activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='d814824330d34006c9f93e9163bdfa72172892c9';TREE='61b5f92040925acff7e1072588dddade79649230'
PREV='8caf2d5ab3c72453964a40308a9ba7ca964d1ffd';PREV_TREE='bb39795a3f8715b9a85d1e9143314ee9c9a6241a'
SOURCE_FREEZE='7751f0aae46023e1e939c38a228b8c9d0ad16fb9';SOURCE_TREE='0ed0d31096b0fc05246bc182d25ef60551c69f40'
EPUB='ee6597b9023e0be69fea807902d612cfa8a812cf';EPUB_TREE='1a1c07afcd17f34d28d1642a0a1dc1836188bb17'
OLD='.github/workflows/duo-native-pose-mapping-metal-v4-d09.yml';OLD_SHA='9444ad8c79a4810daa4c21e101a264b8609b1825583d859d0448df8cc8c7349e'
OLD_MESSAGE='Observe actual native Duo pose after conditional exact Metal compiler component remediation [duo-native-pose-mapping-metal-v4]'
NEW='.github/workflows/duo-native-pose-mapping-metal-v4-reallocate-d09.yml';MESSAGE='Observe actual native Duo pose after exact Metal V4 remediation in fresh allocation [duo-native-pose-mapping-metal-v4-reallocate]'
DIR='ci/duo-pose-metal-v4-reallocate-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/duo-pose-metal-toolchain-draft';OUTER='ci/duo-pose-metal-v4-workflow-draft'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DRAFTS=('ci/duo-pose-mapping-preflight-draft','ci/duo-pose-mapping-diagnostic-draft','ci/duo-pose-mapping-workflow-draft','ci/duo-pose-mapping-reallocate-draft','ci/duo-pose-runtime-install-draft','ci/duo-pose-runtime-install-workflow-draft','ci/duo-pose-afterboot-retry-draft','ci/duo-pose-afterboot-retry-workflow-draft','ci/exact-uuid-cleanup-v2-draft',SOURCE,OUTER)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p)
 return git(repo,'show',ref+':'+p)
def once(text,a,b,n=1):need(text.count(a)==n,'exact template anchor '+a[:80]);return text.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full exact history')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'prior workflow drift or duplicate successor')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior unallocated V4 activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior V4 activation scope')
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(SOURCE_FREEZE,SOURCE_TREE),(EPUB,EPUB_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact reviewed historical tree');git(repo,'merge-base','--is-ancestor',r,parent)
 git(repo,'merge-base','--is-ancestor',ACT,EPUB)
 need(row(repo,ACT,SOURCE)==row(repo,SOURCE_FREEZE,SOURCE) and row(repo,ACT,OUTER)==row(repo,PREV,OUTER),'exact V4 source and renderer freezes')
 for p in (*PROD,*DRAFTS):need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged pose source '+p)
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal source drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact previous V4 workflow bytes')
 text=raw.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S);need(len(blocks)==1,'exact prior input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
 need(len(pins)==68 and OLD not in pins,'exact original 68 pins');pins[OLD]=OLD_SHA
 rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact new outer inventory')
 for n in FILES:
  p=DIR+'/'+n;need(p not in pins,'new package overlap');pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',text)
 need(len(oldrefs)==19 and len({r for _,r in oldrefs})==19,'exact prior ancestry inventory')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact prior first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,EPUB]
 need(len(set(refs))==22,'exact distinct ancestry additions')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
 text=once(text,PREV,parent,3)
 text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE,2)
 text=once(text,'name: D09 native Duo pose with conditional Metal compiler remedy V4 (diagnostic only)','name: D09 native Duo pose with exact Metal V4 fresh allocation (diagnostic only)')
 text=text.replace('duo-pose-metal-v4-transfer-','duo-pose-metal-v4-reallocate-transfer-').replace('duo-pose-metal-v4.XXXXXXXX','duo-pose-metal-v4-reallocate.XXXXXXXX')
 text=once(text,'name: d09-duo-native-pose-mapping-metal-v4-','name: d09-duo-native-pose-mapping-metal-v4-reallocate-')
 start=text.index('          test "$(git rev-parse --verify HEAD~');end=text.index('          test "$(git rev-parse e0afca',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(EPUB,EPUB_TREE)):guards+=f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n'
 for line in text[start:end].splitlines():
  if re.match(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = ',line):guards+=line+'\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 text=text[:start]+guards+text[end:]
 text=once(text,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 need(len(pins)==72 and text.count(SOURCE+'/run.py run 3>&-')==1 and 'timeout-minutes: 66' in text and '--depth=512' in text and 'export TMPDIR="$temp"' in text and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'host_hardened.py 3>&-' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text and 'downloadComponent' not in text,'exact V4 fail-only route')
 oldtail=raw.decode().split('          phase=POSE_SOURCE\n',1)[1]
 expected=oldtail.replace('duo-pose-metal-v4-transfer-','duo-pose-metal-v4-reallocate-transfer-').replace('name: d09-duo-native-pose-mapping-metal-v4-','name: d09-duo-native-pose-mapping-metal-v4-reallocate-')
 need(text.split('          phase=POSE_SOURCE\n',1)[1]==expected,'no native/source/private/cleanup gate drift')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact single workflow child bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POSE_METAL_V4_REALLOCATION_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
