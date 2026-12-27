"""Exact unallocated hinge bracket Duo pose outer rebind; no native or workflow activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='55b0a9beec1781022e4b8352e84a8baf2b40eb7f';TREE='93885691deb6719521e937cde602c4876336429b'
PREV='b771df68b9ab65df0579bf3fb8ff37f62f4c6c26';PREV_TREE='ea11d10b5fa3ead0926cad56790b8d59c5ce1fc0'
SOURCE_FREEZE='c508ccc29422fde81a0a539e0a6b0ab83a6392c5';SOURCE_TREE='ab71ba81a7f1a436a2fa8c9e9df60b678a091a8f'
PHONE='9a40e310ed789c34e805f8b41a14964b6806146c';PHONE_TREE='610d923cf3597e02a81d2cd12fdc7663aea1067e'
OLD='.github/workflows/duo-native-hinge-coredevice-bracketed-v1-d09.yml';OLD_SHA='b120d1ebb1010101ef5385499490e4dcde0da034f71e54888f31858f107eb06a'
OLD_MESSAGE='Observe actual Duo native hinge and CoreDevice bracketed displays [duo-native-hinge-coredevice-bracketed-v1]'
NEW='.github/workflows/duo-native-hinge-coredevice-bracketed-v1-reallocate-d09.yml';MESSAGE='Observe actual Duo native hinge and bracketed displays in fresh allocation [duo-native-hinge-coredevice-bracketed-v1-reallocate]'
DIR='ci/duo-pose-coredevice-bracketed-reallocate-draft';FILES=('README.md','generate.py','receiver.py','test_generate.py')
SOURCE='ci/duo-pose-coredevice-bracketed-draft';OUTER='ci/duo-pose-coredevice-bracketed-outer-draft'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DRAFTS=(SOURCE,OUTER)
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
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior unallocated hinge bracket activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior hinge bracket activation scope')
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(SOURCE_FREEZE,SOURCE_TREE),(PHONE,PHONE_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact reviewed historical tree');git(repo,'merge-base','--is-ancestor',r,parent)
 git(repo,'merge-base','--is-ancestor',ACT,PHONE)
 need(row(repo,ACT,SOURCE)==row(repo,SOURCE_FREEZE,SOURCE) and row(repo,ACT,OUTER)==row(repo,PREV,OUTER),'exact hinge bracket source and renderer freezes')
 for p in (*PROD,*DRAFTS):need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged pose source '+p)
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal source drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact previous hinge bracket workflow bytes')
 text=raw.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S);need(len(blocks)==1,'exact prior input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
 need(len(pins)==147 and OLD not in pins,'exact original 147 pins');pins[OLD]=OLD_SHA
 for folder in {q.rsplit('/',1)[0] for q in pins if q.startswith('ci/') and '-draft/' in q}:
  need(row(repo,parent,folder)==row(repo,ACT,folder),'exact immutable prior draft tree '+folder)
 rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact new outer inventory')
 for n in FILES:
  p=DIR+'/'+n;need(p not in pins,'new package overlap');pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',text)
 need(len(oldrefs)==50 and len({r for _,r in oldrefs})==50,'exact prior ancestry inventory')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact prior first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,PHONE]
 need(len(set(refs))==53,'exact distinct ancestry additions')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
 text=once(text,PREV,parent,3)
 text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE,2)
 text=once(text,'name: D09 native Duo hinge and bracketed CoreDevice display observations (diagnostic only)','name: D09 native Duo hinge and bracketed CoreDevice display observations fresh allocation (diagnostic only)')
 text=text.replace('duo-native-hinge-coredevice-bracketed-v1-transfer-','duo-native-hinge-coredevice-bracketed-v1-reallocate-transfer-').replace('duo-native-hinge-coredevice-bracketed-v1.XXXXXXXX','duo-native-hinge-coredevice-bracketed-v1-reallocate.XXXXXXXX')
 text=once(text,'name: d09-duo-native-hinge-coredevice-bracketed-v1-','name: d09-duo-native-hinge-coredevice-bracketed-v1-reallocate-')
 start=text.index('          test "$(git rev-parse --verify HEAD~');end=text.index('          test "$(git ls-tree HEAD -- '+NEW,start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(PHONE,PHONE_TREE)):guards+=f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n'
 for line in text[start:end].splitlines():
  if re.match(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = ',line):guards+=line+'\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 text=text[:start]+guards+text[end:]
 text=once(text,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 need(len(pins)==152 and text.count(SOURCE+'/run.py run 3>&-')==1 and 'timeout-minutes: 66' in text and '--depth=512' in text and 'export TMPDIR="$temp"' in text and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'host_hardened.py 3>&-' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text and 'downloadComponent' not in text,'exact hinge bracket fail-only route')
 oldtail=raw.decode().split('          phase=POSE_SOURCE\n',1)[1]
 expected=oldtail.replace('duo-native-hinge-coredevice-bracketed-v1-transfer-','duo-native-hinge-coredevice-bracketed-v1-reallocate-transfer-').replace('name: d09-duo-native-hinge-coredevice-bracketed-v1-','name: d09-duo-native-hinge-coredevice-bracketed-v1-reallocate-')
 need(text.split('          phase=POSE_SOURCE\n',1)[1]==expected,'no native/source/private/cleanup gate drift')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact single workflow child bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_NATIVE_HINGE_COREDEVICE_BRACKETED_REALLOCATION_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
