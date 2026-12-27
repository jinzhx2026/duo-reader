"""Dormant exact V4 owned Duo observed active-field display workflow."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='3ff9f85b8bba350146b86544680f3843aec6aa36';ACT_TREE='7d07c2fcb9c566533a5e62f1884cc757ad554c40'
PREV='281b9146b104a87d6d42261fbd5f2b571578475d';PREV_TREE='a9b5bc454adab07712d68276932f3064fd76aa7f'
OLD='.github/workflows/duo-post-timeout-owned-app-pid-os-observation-v3-d09.yml';OLD_SHA='efd18dee34295fb3803bc206b01bd67ab57b312dc99ffe9a21516df44429f588'
OLD_MESSAGE='Observe exact owned returned Duo app PID and CPU state after bootstatus timeout [duo-post-timeout-owned-app-pid-os-observation-v3]'
FREEZE='8761a01a6a099f3bcc20d7cbfa06ed17321d2e95';TREE='dbf63545a771824a117b7dba4283ca1e0df88200'
HINGE='6feb8859ad06f172ecd2011e110c746f62d7a3d5';HINGE_TREE='bd7556aa143101f9716454047b2d20f7897008e3'
HINGE_PARENT='89b9f9a7abfc2c26ba586675339e035884c06d4b';HINGE_PARENT_TREE='7ff9656c88fff4673a48fd41bc393fa1ba17ba4a'
HINGE_FILE='.github/workflows/duo-native-hinge-coredevice-bracketed-v1-post-f02-interval-d09.yml';HINGE_SHA='45be97926f9d70dce020c698ceb04a4c0c5297d7f9a4d162da7476741b43bf34'
HINGE_MESSAGE='Observe actual Duo native hinge in fresh allocation after independent Files interval [duo-native-hinge-coredevice-bracketed-v1-post-f02-interval]'
SNAPSHOT='ac0a8122d925415445006900468efbbf64740e00';SNAPSHOT_TREE='460a024ac98b87811b530d997588b2b6a478691f'
SOURCE='ci/duo-owned-pid-observation-v3-draft';OUTER='ci/duo-owned-pid-observation-v3-outer-draft';DIR='ci/duo-owned-pid-post-hinge-timeout-outer-draft';FILES=('README.md','generate.py','receiver.py','test_generate.py')
NEW='.github/workflows/duo-post-timeout-owned-app-pid-os-observation-v3-post-hinge-timeout-d09.yml';MESSAGE='Observe owned Duo app PID in fresh timeout-only allocation after genuine hinge timeout [duo-post-timeout-owned-app-pid-os-observation-v3-post-hinge-timeout]'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(r,*a):return sp.check_output(['git','--no-replace-objects','-C',str(r),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(r,ref,p):return git(r,'ls-tree',ref,'--',p)
def blob(r,ref,p):
 need(re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\n',row(r,ref,p)),'exact regular blob '+p);return git(r,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact V3 template anchor '+a[:80]);return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',FREEZE) and re.fullmatch('[a-f0-9]{40}',TREE),'official V4 source freeze not bound')
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'previous workflow drift or duplicate successor')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact V3 actual activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact V3 single-workflow scope')
 for c,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE),(HINGE,HINGE_TREE),(HINGE_PARENT,HINGE_PARENT_TREE),(SNAPSHOT,SNAPSHOT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact actual/source tree');git(repo,'merge-base','--is-ancestor',c,parent)
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'formal product drift')
 need(row(repo,parent,SOURCE)==row(repo,ACT,SOURCE)==row(repo,FREEZE,SOURCE) and row(repo,parent,OUTER)==row(repo,ACT,OUTER)==row(repo,PREV,OUTER),'exact immutable V3 source and outer')
 git(repo,'merge-base','--is-ancestor',ACT,HINGE);git(repo,'merge-base','--is-ancestor',HINGE,SNAPSHOT)
 need(git(repo,'show','-s','--format=%P',HINGE).decode().strip()==HINGE_PARENT and git(repo,'show','-s','--format=%B',HINGE).decode().rstrip('\n')==HINGE_MESSAGE and git(repo,'diff','--no-renames','--name-status',HINGE_PARENT,HINGE,'--').decode().strip()=='A\t'+HINGE_FILE and sha(blob(repo,HINGE,HINGE_FILE))==sha(blob(repo,parent,HINGE_FILE))==HINGE_SHA and not git(repo,'log','--format=%H',HINGE+'..'+parent,'--',HINGE_FILE),'exact independent actual hinge timeout activation')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact proven actual V3 transfer workflow')
 s=raw.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",s,re.S);need(len(blocks)==1,'exact V3 input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact V3 input pin');pins[m[2]]=m[1]
 need(len(pins)==81 and OLD not in pins and HINGE_FILE not in pins,'exact prior 81 pins');pins[OLD]=OLD_SHA;pins[HINGE_FILE]=HINGE_SHA
 for folder in {name.rsplit('/',1)[0] for name in pins if name.startswith('ci/') and '-draft/' in name}:need(row(repo,parent,folder)==row(repo,ACT,folder),'exact immutable prior complete draft tree')
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact V4 outer package inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);pins[p]=sha(b)
 need(len(pins)==87 and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact 87 pins and committed renderer')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',s);need(len(oldrefs)==26,'exact V3 ancestors')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact historical first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,HINGE,HINGE_PARENT,SNAPSHOT];need(len(set(refs))==31,'exact 15 distinct ancestor bindings')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded 512 history reserve exhausted')
 s=once(s,PREV,parent,3);s=once(s,OLD,NEW,3);s=once(s,OLD_MESSAGE,MESSAGE,2)
 s=once(s,'name: Owned Duo exact returned app PID OS observation V3 (not a product pass)','name: Owned Duo exact returned PID OS observation fresh timeout-only allocation (not a product pass)')
 s=once(s,'duo-owned-pid-observation-v3.XXXXXXXX','duo-owned-pid-post-hinge-timeout.XXXXXXXX')
 s=once(s,'duo-owned-pid-observation-v3-transfer-','duo-owned-pid-post-hinge-timeout-transfer-',6)
 s=once(s,'name: duo-owned-pid-observation-v3-','name: duo-owned-pid-post-hinge-timeout-')
 start=s.index('          test "$(git rev-parse --verify HEAD~');end=s.index('          test "$(git diff --no-renames --name-status',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for line in s[start:end].splitlines():
  if re.fullmatch(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = [a-f0-9]{40}',line):guards+=line+'\n'
 for c,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE),(HINGE,HINGE_TREE),(HINGE_PARENT,HINGE_PARENT_TREE),(SNAPSHOT,SNAPSHOT_TREE)):guards+=f'          test "$(git rev-parse {c}^{{tree}})" = {t}\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 s=s[:start]+guards+s[end:]
 s=once(s,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 # Exact V3 source checks and host/native/receipt code remain unchanged.
 oldtail=raw.decode().split('          phase=POST_TIMEOUT_APP_PID_OS_OBSERVATION_V3\n',1)[1]
 expected=oldtail.replace('duo-owned-pid-observation-v3-transfer-','duo-owned-pid-post-hinge-timeout-transfer-').replace('name: duo-owned-pid-observation-v3-','name: duo-owned-pid-post-hinge-timeout-')
 need(s.split('          phase=POST_TIMEOUT_APP_PID_OS_OBSERVATION_V3\n',1)[1]==expected,'unchanged V3 native/setup/private suffix except distinct transfer identity')
 need(s.count(SOURCE+'/diagnostic.py run --repo')==1 and s.count('actions/upload-artifact@')==1 and s.count('ci/d09/seal.py fail ')==1 and 'timeout-minutes: 48' in s and 'group: duo-d09-root-273' in s and 'cancel-in-progress: false' in s and '--depth=512' in s and 'export TMPDIR="$temp"' in s and 'workflow_dispatch' not in s and 'downloadPlatform' not in s and 'downloadComponent' not in s and 'simctl' not in s and 'devicectl device ' not in s and s.count('c.xcode();c.generator_fetch();c.generator_install()')==1,'sole exact timeout app diagnostic')
 return s,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct V4 workflow child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==text.encode(),'exact single new regular workflow bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_OWNED_PID_POST_HINGE_TIMEOUT_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
