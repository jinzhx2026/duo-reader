"""Dormant exact V4 owned Duo observed active-field display workflow."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='40f45a0e73de5482d70a53951d4c908f8f7552bd';ACT_TREE='10db319f8e44b35c4ab5b14bb2b4d3f77cdb4238'
PREV='41bfb78dca5d1ef8064b0a0c25ddc4a9735aa23b';PREV_TREE='678f98f98ea8ea9c7475e632ecc267564ac21515'
OLD='.github/workflows/duo-coredevice-display-boot-observation-v3.yml';OLD_SHA='8e9266622e12e26ccbb9f129815b8eded8800a0dca66c41ff8df1d2f0ce85239'
OLD_MESSAGE='Observe owned Duo read-only boot readiness after exact bootstatus timeout [duo-coredevice-display-boot-observation-v3]'
FREEZE='1f4436fab17424394fa4425f066b6cb14ce44a77';TREE='170a7165f187bc458198ec3bb3cffe74758fc5cd'
SOURCE='ci/duo-coredevice-display-active-field-v4-draft';DIR='ci/duo-coredevice-display-active-field-v4-outer-draft';FILES=('README.md','finalize.py','generate.py','test_generate.py')
OLD_SOURCE='ci/duo-coredevice-display-boot-observation-v3-draft';OLD_OUTER='ci/duo-coredevice-display-boot-observation-v3-outer-draft'
OLD_SOURCE_FREEZE='8f822bbeee7e05464800a99f469db7e61012f62d'
NEW='.github/workflows/duo-coredevice-display-active-field-v4.yml';MESSAGE='Observe exact owned Duo CoreDevice display active-field schema [duo-coredevice-display-active-field-v4]'
SOURCE_PINS={'README.md':'56f8a102a6ea5f2bad94e507c803aa86dfe1eb3604f7ded09c20fe4563724b04','diagnostic.py':'852013ae5119197e57a7f538575d91fcb8626ec983ba52fad9d878603ba0f09c','test_active.py':'ba53a51c90c622e26878407791df0febc353dbd949c834d4084e810244557ed1'}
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
 for c,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact actual/source tree');git(repo,'merge-base','--is-ancestor',c,parent)
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'formal product drift')
 for p in (OLD_SOURCE,OLD_OUTER):need(row(repo,parent,p)==row(repo,ACT,p),'exact prior package '+p)
 need(not row(repo,ACT,SOURCE) and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE) and set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_PINS},'exact immutable V4 source package')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact proven actual V3 transfer workflow')
 s=raw.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",s,re.S);need(len(blocks)==1,'exact V3 input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact V3 input pin');pins[m[2]]=m[1]
 need(len(pins)==39 and OLD not in pins,'exact V3 39 pins');pins[OLD]=OLD_SHA
 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact V3 source '+p);pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact V4 outer package inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==b,'exact committed V4 outer source');pins[p]=sha(b)
 need(len(pins)==47,'exact 47 pins')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',s);need(len(oldrefs)==12,'exact V3 ancestors')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact historical first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,FREEZE];need(len(set(refs))==15,'exact 15 distinct ancestor bindings')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded 512 history reserve exhausted')
 s=once(s,PREV,parent,3);s=once(s,OLD,NEW,3);s=once(s,OLD_MESSAGE,MESSAGE,2)
 s=once(s,'name: CoreDevice owned Duo read-only boot observation V3 (not a product pass)','name: CoreDevice owned Duo observed active-field display V4 (not a product pass)')
 s=once(s,'coredevice-display-boot-observation-v3.XXXXXXXX','coredevice-display-active-field-v4.XXXXXXXX')
 s=once(s,'coredevice-display-boot-observation-v3-transfer-','coredevice-display-active-field-v4-transfer-',6)
 s=once(s,'name: coredevice-display-boot-observation-v3-','name: coredevice-display-active-field-v4-')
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
 s=once(s,OLD_SOURCE+'/test_boot.py "$PWD"',SOURCE+'/test_active.py "$PWD"')
 s=once(s,'phase=COREDEVICE_BOOT_OBSERVATION_V3','phase=COREDEVICE_ACTIVE_FIELD_V4')
 s=once(s,OLD_SOURCE+'/diagnostic.py run --repo',SOURCE+'/diagnostic.py run --repo')
 s=once(s,OLD_OUTER+'/finalize.py prepare',DIR+'/finalize.py prepare')
 s=once(s,'COREDEVICE DISPLAY BOOT OBSERVATION V3 CIPHERTEXT SHA256','COREDEVICE DISPLAY ACTIVE FIELD V4 CIPHERTEXT SHA256')
 s=once(s,'COREDEVICE_DISPLAY_BOOT_OBSERVATION_V3_NOT_PRODUCT_PASS','COREDEVICE_DISPLAY_ACTIVE_FIELD_V4_NOT_PRODUCT_PASS')
 need(s.count(SOURCE+'/diagnostic.py run --repo')==1 and s.count('actions/upload-artifact@')==1 and s.count('ci/d09/seal.py fail ')==1 and 'timeout-minutes: 36' in s and 'group: duo-d09-root-273' in s and 'cancel-in-progress: false' in s and '--depth=512' in s and 'export TMPDIR="$temp"' in s and 'workflow_dispatch' not in s and 'downloadPlatform' not in s and 'downloadComponent' not in s and 'simctl' not in s and 'devicectl device ' not in s and OLD_SOURCE+'/diagnostic.py run' not in s,'sole exact V4 read-only diagnostic')
 tail=raw.decode().split('          phase=COREDEVICE_BOOT_OBSERVATION_V3\n',1)[1]
 expected=tail.replace(OLD_SOURCE+'/diagnostic.py run --repo',SOURCE+'/diagnostic.py run --repo').replace(OLD_OUTER+'/finalize.py prepare',DIR+'/finalize.py prepare').replace('coredevice-display-boot-observation-v3-transfer-','coredevice-display-active-field-v4-transfer-').replace('name: coredevice-display-boot-observation-v3-','name: coredevice-display-active-field-v4-').replace('COREDEVICE DISPLAY BOOT OBSERVATION V3 CIPHERTEXT SHA256','COREDEVICE DISPLAY ACTIVE FIELD V4 CIPHERTEXT SHA256').replace('COREDEVICE_DISPLAY_BOOT_OBSERVATION_V3_NOT_PRODUCT_PASS','COREDEVICE_DISPLAY_ACTIVE_FIELD_V4_NOT_PRODUCT_PASS')
 need(s.split('          phase=COREDEVICE_ACTIVE_FIELD_V4\n',1)[1]==expected,'exact native/transfer suffix, no other drift')
 return s,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct V4 workflow child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==text.encode(),'exact single new regular workflow bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('COREDEVICE_DISPLAY_ACTIVE_FIELD_V4_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
