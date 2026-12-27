"""Exact unallocated hinge bracket Duo pose outer rebind; no native or workflow activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='5c8082da487cced482b415d69932ca1a70025f5a';TREE='b782baf9ba1ef000a71fc21fa9e2b7177a72c05b'
PREV='e846450c6ce9228c7d161365dc45d7053502a3c7';PREV_TREE='2743f7669ecd93d82db3a61aac126c8057155a55'
SOURCE_FREEZE='c508ccc29422fde81a0a539e0a6b0ab83a6392c5';SOURCE_TREE='ab71ba81a7f1a436a2fa8c9e9df60b678a091a8f'
BOOT='3ff9f85b8bba350146b86544680f3843aec6aa36';BOOT_TREE='7d07c2fcb9c566533a5e62f1884cc757ad554c40'
BOOT_PARENT='281b9146b104a87d6d42261fbd5f2b571578475d';BOOT_PARENT_TREE='a9b5bc454adab07712d68276932f3064fd76aa7f'
BOOT_FILE='.github/workflows/duo-post-timeout-owned-app-pid-os-observation-v3-d09.yml';BOOT_SHA='efd18dee34295fb3803bc206b01bd67ab57b312dc99ffe9a21516df44429f588'
BOOT_MESSAGE='Observe exact owned returned Duo app PID and CPU state after bootstatus timeout [duo-post-timeout-owned-app-pid-os-observation-v3]'
OLD='.github/workflows/duo-native-hinge-coredevice-bracketed-v1-reallocate-d09.yml';OLD_SHA='32433c59135bcbccfe7cc3b26777da464f271eb26ab389f64f291690fa4fb126'
OLD_MESSAGE='Observe actual Duo native hinge and bracketed displays in fresh allocation [duo-native-hinge-coredevice-bracketed-v1-reallocate]'
NEW='.github/workflows/duo-native-hinge-coredevice-bracketed-v1-post-boot-success-d09.yml';MESSAGE='Observe actual Duo native hinge after independent bootstatus success [duo-native-hinge-coredevice-bracketed-v1-post-boot-success]'
ORIGINAL='.github/workflows/duo-native-hinge-coredevice-bracketed-v1-d09.yml';ORIGINAL_MESSAGE='Observe actual Duo native hinge and CoreDevice bracketed displays [duo-native-hinge-coredevice-bracketed-v1]'
DIR='ci/duo-hinge-post-boot-success-outer-draft';FILES=('README.md','generate.py','receiver.py','test_generate.py')
SOURCE='ci/duo-pose-coredevice-bracketed-draft';OUTER='ci/duo-pose-coredevice-bracketed-reallocate-draft'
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
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior actual hinge bracket timeout activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior hinge bracket activation scope')
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(SOURCE_FREEZE,SOURCE_TREE),(BOOT,BOOT_TREE),(BOOT_PARENT,BOOT_PARENT_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact reviewed historical tree');git(repo,'merge-base','--is-ancestor',r,parent)
 git(repo,'merge-base','--is-ancestor',ACT,BOOT)
 need(git(repo,'show','-s','--format=%P',BOOT).decode().strip()==BOOT_PARENT and git(repo,'show','-s','--format=%B',BOOT).decode().rstrip('\n')==BOOT_MESSAGE and git(repo,'diff','--no-renames','--name-status',BOOT_PARENT,BOOT,'--').decode().strip()=='A\t'+BOOT_FILE and sha(blob(repo,BOOT,BOOT_FILE))==sha(blob(repo,parent,BOOT_FILE))==BOOT_SHA and not git(repo,'log','--format=%H',BOOT+'..'+parent,'--',BOOT_FILE),'exact independent successful boot actual activation')
 need(row(repo,ACT,SOURCE)==row(repo,SOURCE_FREEZE,SOURCE) and row(repo,ACT,OUTER)==row(repo,PREV,OUTER),'exact hinge bracket source and renderer freezes')
 for p in (*PROD,*DRAFTS):need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged pose source '+p)
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal source drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact previous hinge bracket workflow bytes')
 text=raw.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S);need(len(blocks)==1,'exact prior input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
 need(len(pins)==152 and OLD not in pins and BOOT_FILE not in pins,'exact prior 152 pins');pins[OLD]=OLD_SHA;pins[BOOT_FILE]=BOOT_SHA
 for folder in {q.rsplit('/',1)[0] for q in pins if q.startswith('ci/') and '-draft/' in q}:
  need(row(repo,parent,folder)==row(repo,ACT,folder),'exact immutable prior draft tree '+folder)
 rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact new outer inventory')
 for n in FILES:
  p=DIR+'/'+n;need(p not in pins,'new package overlap');pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',text)
 need(len(oldrefs)==53 and len({r for _,r in oldrefs})==53,'exact prior ancestry inventory')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact prior first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,BOOT,BOOT_PARENT]
 need(len(set(refs))==57,'exact distinct ancestry additions')
 chain=git(repo,'rev-list','--first-parent','--max-count=1023',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<1024,'bounded 1024 reserve exhausted')
 need(max(counts.values())+8>=512,'expanded history only when strict 512 reserve insufficient')
 text=once(text,'--depth=512','--depth=1024')
 text=once(text,PREV,parent,3)
 text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE,2)
 text=once(text,'name: D09 native Duo hinge and bracketed CoreDevice display observations fresh allocation (diagnostic only)','name: D09 native Duo hinge after independent bootstatus success (diagnostic only)')
 text=text.replace('duo-native-hinge-coredevice-bracketed-v1-reallocate-transfer-','duo-native-hinge-coredevice-bracketed-v1-post-boot-success-transfer-').replace('duo-native-hinge-coredevice-bracketed-v1-reallocate.XXXXXXXX','duo-native-hinge-coredevice-bracketed-v1-post-boot-success.XXXXXXXX')
 text=once(text,'name: d09-duo-native-hinge-coredevice-bracketed-v1-reallocate-','name: d09-duo-native-hinge-coredevice-bracketed-v1-post-boot-success-')
 start=text.index('          test "$(git rev-parse --verify HEAD~');end=text.index('          test "$(git ls-tree HEAD -- '+NEW,start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(BOOT,BOOT_TREE),(BOOT_PARENT,BOOT_PARENT_TREE)):guards+=f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n'
 for line in text[start:end].splitlines():
  if re.match(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = ',line):guards+=line+'\n'
 guards+=f'          test "$(git rev-list --first-parent --count HEAD)" -ge {max(counts.values())+9}\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 text=text[:start]+guards+text[end:]
 text=once(text,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 need(len(pins)==158 and text.count(SOURCE+'/run.py run 3>&-')==1 and 'timeout-minutes: 66' in text and '--depth=1024' in text and 'export TMPDIR="$temp"' in text and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'host_hardened.py 3>&-' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text and 'downloadComponent' not in text,'exact hinge bracket fail-only route')
 oldtail=raw.decode().split('          phase=POSE_SOURCE\n',1)[1]
 expected=oldtail.replace('duo-native-hinge-coredevice-bracketed-v1-reallocate-transfer-','duo-native-hinge-coredevice-bracketed-v1-post-boot-success-transfer-').replace('name: d09-duo-native-hinge-coredevice-bracketed-v1-reallocate-','name: d09-duo-native-hinge-coredevice-bracketed-v1-post-boot-success-')
 need(text.split('          phase=POSE_SOURCE\n',1)[1]==expected,'no native/source/private/cleanup gate drift')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact single workflow child bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_NATIVE_HINGE_COREDEVICE_BRACKETED_POST_BOOT_SUCCESS_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
