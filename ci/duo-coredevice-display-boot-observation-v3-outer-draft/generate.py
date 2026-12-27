"""Dormant exact V3 owned Duo read-only boot observation workflow."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='7f3817c42770bb1f9fc11239ca2be95998a29584';ACT_TREE='73680320d3e31ffdd5db29729e0ce09711cc35d0'
PREV='63452ab3b7dd11ae38c886190506c486ec0b79c4';PREV_TREE='0d628a7c713c2604a531173fcc3863a484e41370'
OLD='.github/workflows/duo-coredevice-display-bracketed-v2.yml';OLD_SHA='5417e9872768d873682c9884011dbf58faa4185e6b74128a3eb7c6289abb0b4a'
OLD_MESSAGE='Observe exact bracketed owned Duo CoreDevice display schema [duo-coredevice-display-bracketed-v2]'
FREEZE='8f822bbeee7e05464800a99f469db7e61012f62d';TREE='7f00f9c2bc7192d9fe11e690e56d152ec32c14b1'
SOURCE='ci/duo-coredevice-display-boot-observation-v3-draft';DIR='ci/duo-coredevice-display-boot-observation-v3-outer-draft';FILES=('README.md','finalize.py','generate.py','test_generate.py')
OLD_SOURCE='ci/duo-coredevice-display-bracketed-v2-draft';OLD_OUTER='ci/duo-coredevice-display-bracketed-v2-outer-draft'
OLD_SOURCE_FREEZE='4cea0e6ed3ce29c52da06344fbae888441726473'
NEW='.github/workflows/duo-coredevice-display-boot-observation-v3.yml';MESSAGE='Observe owned Duo read-only boot readiness after exact bootstatus timeout [duo-coredevice-display-boot-observation-v3]'
SOURCE_PINS={'README.md':'647c0d3bc1b910d77a62e3914f48a850112e6cc5237e08373bd0c615f827cf9f','diagnostic.py':'42dc331a01af78900a00a0c89cf26f4ab651cad71072387339749e6f56aad28b','test_boot.py':'9dc5924aa90a53421c294232e330e4f55f840d4702c6fdce80c0e0e99720460f'}
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(r,*a):return sp.check_output(['git','--no-replace-objects','-C',str(r),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(r,ref,p):return git(r,'ls-tree',ref,'--',p)
def blob(r,ref,p):
 need(re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\n',row(r,ref,p)),'exact regular blob '+p);return git(r,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact V2 template anchor '+a[:80]);return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',FREEZE) and re.fullmatch('[a-f0-9]{40}',TREE),'official V3 source freeze not bound')
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'previous workflow drift or duplicate successor')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact V2 actual activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact V2 single-workflow scope')
 for c,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact actual/source tree');git(repo,'merge-base','--is-ancestor',c,parent)
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'formal product drift')
 for p in (OLD_SOURCE,OLD_OUTER):need(row(repo,parent,p)==row(repo,ACT,p),'exact prior package '+p)
 need(not row(repo,ACT,SOURCE) and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE) and set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_PINS},'exact immutable V3 source package')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact proven actual V2 transfer workflow')
 s=raw.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",s,re.S);need(len(blocks)==1,'exact V2 input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact V2 input pin');pins[m[2]]=m[1]
 need(len(pins)==31 and OLD not in pins,'exact V2 31 pins');pins[OLD]=OLD_SHA
 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact V3 source '+p);pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact V3 outer package inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==b,'exact committed V3 outer source');pins[p]=sha(b)
 need(len(pins)==39,'exact 39 pins')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',s);need(len(oldrefs)==9,'exact V2 ancestors')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact historical first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,FREEZE];need(len(set(refs))==12,'exact 12 distinct ancestor bindings')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded 512 history reserve exhausted')
 s=once(s,PREV,parent,3);s=once(s,OLD,NEW,3);s=once(s,OLD_MESSAGE,MESSAGE,2)
 s=once(s,'name: CoreDevice owned Duo bracketed display schema V2 (not a product pass)','name: CoreDevice owned Duo read-only boot observation V3 (not a product pass)')
 s=once(s,'coredevice-display-bracketed-v2.XXXXXXXX','coredevice-display-boot-observation-v3.XXXXXXXX')
 s=once(s,'coredevice-display-bracketed-v2-transfer-','coredevice-display-boot-observation-v3-transfer-',6)
 s=once(s,'name: coredevice-display-bracketed-v2-','name: coredevice-display-boot-observation-v3-')
 start=s.index('          test "$(git rev-parse --verify HEAD~');end=s.index('          test "$(git diff --no-renames --name-status',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for line in s[start:end].splitlines():
  if re.fullmatch(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = [a-f0-9]{40}',line):guards+=line+'\n'
 for c,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE)):guards+=f'          test "$(git rev-parse {c}^{{tree}})" = {t}\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 s=s[:start]+guards+s[end:]
 s=once(s,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 a=f'          git ls-tree -r HEAD -- {OLD_SOURCE} | cmp - <(git ls-tree -r {OLD_SOURCE_FREEZE} -- {OLD_SOURCE})\n'
 s=once(s,a,a+f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n')
 s=once(s,f'{OLD_SOURCE} {OLD_OUTER} -type l',f'{OLD_SOURCE} {OLD_OUTER} {SOURCE} {DIR} -type l')
 s=once(s,OLD_SOURCE+'/diagnostic.py check --repo',SOURCE+'/diagnostic.py check --repo')
 s=once(s,OLD_SOURCE+'/test_bracket.py "$PWD"',SOURCE+'/test_boot.py "$PWD"')
 s=once(s,'phase=COREDEVICE_BRACKETED_V2','phase=COREDEVICE_BOOT_OBSERVATION_V3')
 s=once(s,OLD_SOURCE+'/diagnostic.py run --repo',SOURCE+'/diagnostic.py run --repo')
 s=once(s,OLD_OUTER+'/finalize.py prepare',DIR+'/finalize.py prepare')
 s=once(s,'COREDEVICE DISPLAY BRACKETED V2 CIPHERTEXT SHA256','COREDEVICE DISPLAY BOOT OBSERVATION V3 CIPHERTEXT SHA256')
 s=once(s,'COREDEVICE_DISPLAY_BRACKETED_V2_NOT_PRODUCT_PASS','COREDEVICE_DISPLAY_BOOT_OBSERVATION_V3_NOT_PRODUCT_PASS')
 need(s.count(SOURCE+'/diagnostic.py run --repo')==1 and s.count('actions/upload-artifact@')==1 and s.count('ci/d09/seal.py fail ')==1 and 'timeout-minutes: 36' in s and 'group: duo-d09-root-273' in s and 'cancel-in-progress: false' in s and '--depth=512' in s and 'export TMPDIR="$temp"' in s and 'workflow_dispatch' not in s and 'downloadPlatform' not in s and 'downloadComponent' not in s and 'simctl' not in s and 'devicectl device ' not in s and OLD_SOURCE+'/diagnostic.py run' not in s,'sole exact V3 read-only diagnostic')
 tail=raw.decode().split('          phase=COREDEVICE_BRACKETED_V2\n',1)[1]
 expected=tail.replace(OLD_SOURCE+'/diagnostic.py run --repo',SOURCE+'/diagnostic.py run --repo').replace(OLD_OUTER+'/finalize.py prepare',DIR+'/finalize.py prepare').replace('coredevice-display-bracketed-v2-transfer-','coredevice-display-boot-observation-v3-transfer-').replace('name: coredevice-display-bracketed-v2-','name: coredevice-display-boot-observation-v3-').replace('COREDEVICE DISPLAY BRACKETED V2 CIPHERTEXT SHA256','COREDEVICE DISPLAY BOOT OBSERVATION V3 CIPHERTEXT SHA256').replace('COREDEVICE_DISPLAY_BRACKETED_V2_NOT_PRODUCT_PASS','COREDEVICE_DISPLAY_BOOT_OBSERVATION_V3_NOT_PRODUCT_PASS')
 need(s.split('          phase=COREDEVICE_BOOT_OBSERVATION_V3\n',1)[1]==expected,'exact native/transfer suffix, no other drift')
 return s,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct V3 workflow child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==text.encode(),'exact single new regular workflow bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('COREDEVICE_DISPLAY_BOOT_OBSERVATION_V3_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
