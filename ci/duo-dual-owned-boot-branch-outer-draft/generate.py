"""Exact dormant dual 48m job with original native tools/crypto and private replay."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='edd1fbcc54507f9122c21f564db83b8c24e7e076';ACT_TREE='bd502e4cc961c7ef6427cb955c373ae6e58f82cc'
PREV='abf40ec1d9dfd73515e26086b3776b838541573a';PREV_TREE='ee7809ede3a95e9b5674c5daff534e86bd9fe35c'
OLD='.github/workflows/duo-post-timeout-owned-app-simulator-pid-os-observation-v4-d09.yml';OLD_SHA='b312ce503efaa0c4808b18f90e37c711cdd6ce7d141850c5af1e38e2b3ff9858'
OLD_MESSAGE='Observe exact returned Duo app PID inside owned simulator with spawn help and ABI gate [duo-post-timeout-owned-app-simulator-pid-os-observation-v4]'
HINGE='6feb8859ad06f172ecd2011e110c746f62d7a3d5';HINGE_TREE='bd7556aa143101f9716454047b2d20f7897008e3'
HP='89b9f9a7abfc2c26ba586675339e035884c06d4b';HP_TREE='7ff9656c88fff4673a48fd41bc393fa1ba17ba4a'
HFILE='.github/workflows/duo-native-hinge-coredevice-bracketed-v1-post-f02-interval-d09.yml';HSHA='45be97926f9d70dce020c698ceb04a4c0c5297d7f9a4d162da7476741b43bf34'
HMSG='Observe actual Duo native hinge in fresh allocation after independent Files interval [duo-native-hinge-coredevice-bracketed-v1-post-f02-interval]'
FREEZE='2cfab82c08b4e05a08db7d6e7ae045a689de6195';TREE='c2cdeeb7839f1e6be24f4d4de72f6c0919ca8e44'
SOURCE='ci/duo-dual-owned-boot-branch-draft';OLD_SOURCE='ci/duo-owned-simulator-pid-v4-draft';OLD_OUTER='ci/duo-owned-simulator-pid-v4-outer-draft';DIR='ci/duo-dual-owned-boot-branch-outer-draft';FILES=('README.md','finalize.py','generate.py','test_generate.py')
NEW='.github/workflows/duo-one-owned-boot-disjoint-hinge-or-timeout-v1-d09.yml';MESSAGE='Observe one owned Duo boot with disjoint native hinge or timeout-only probe [duo-one-owned-boot-disjoint-hinge-or-timeout-v1]'
SOURCE_PINS={'README.md':'d3d80d06612fac81798591554d9b8af70235998c91afbb729940a83a4b0539a5','receiver.py':'eed310ba9e6be0f0d662b95ddd81caba02c626804d1e71247fe27402c236b4a6','routing.py':'4a283ebf5758d597e498046abd401fb7ad32651e1d9b1adf32f21ff4f47f2b4d','run.py':'c4c9cab49687950bfa5a2c46cad5ef53cd826a7720a77c5ae290b5de1264ccb9','test_dual.py':'4a27ed5f168770ead4d67e83fd29912a2667f75267ea3582c37f3df709988c3e'}
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
BIND=((ACT,ACT_TREE),(PREV,PREV_TREE),(HINGE,HINGE_TREE),(HP,HP_TREE),(FREEZE,TREE))
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p);return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def inspect(repo,ref,parent,t,pins,refs,trees,witness,expected_pins,expected_refs):
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",t,re.S);need(len(blocks)==1,'exact prior pin block')
 known={}
 for line in blocks[0].splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in known and sha(blob(repo,ref,m[2]))==sha(blob(repo,parent,m[2]))==m[1] and (m[2] not in pins or pins[m[2]]==m[1]),'exact unchanged prior pin')
  known[m[2]]=m[1]
  if m[2].startswith('ci/') and '-draft/' in m[2]:witness[m[2].rsplit('/',1)[0]]=ref
 need(len(known)==expected_pins,'exact prior input inventory');pins.update(known)
 d=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',t)
 need(len(d)==expected_refs and len({r for _,r in d})==expected_refs,'exact prior ancestry inventory')
 for n,r in d:need(git(repo,'rev-parse',ref+'~'+n).decode().strip()==r,'exact historical first-parent offset');refs[r]=None
 for r,x in re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = ([a-f0-9]{40})',t):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==x and (r not in trees or trees[r]==x),'exact historical tree');trees[r]=x
 return blocks[0]
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW) and not git(repo,'log','--format=%H',HINGE+'..'+parent,'--',HFILE),'previous workflow drift/duplicate successor')
 for r,p,file,msg,h in ((ACT,PREV,OLD,OLD_MESSAGE,OLD_SHA),(HINGE,HP,HFILE,HMSG,HSHA)):
  need(git(repo,'show','-s','--format=%P',r).decode().strip()==p and git(repo,'show','-s','--format=%B',r).decode().rstrip('\n')==msg and git(repo,'diff','--no-renames','--name-status',p,r,'--').decode().strip()=='A\t'+file and sha(blob(repo,r,file))==sha(blob(repo,parent,file))==h,'exact historical one-workflow activation')
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal product drift')
 for r,t in BIND:
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact source/actual tree');git(repo,'merge-base','--is-ancestor',r,parent)
 need(git(repo,'ls-tree','-r',parent,'--',SOURCE)==git(repo,'ls-tree','-r',FREEZE,'--',SOURCE),'exact official dual source folder')
 pins={};refs={};trees={};witness={}
 raw=blob(repo,ACT,OLD).decode();hraw=blob(repo,HINGE,HFILE).decode()
 block=inspect(repo,ACT,parent,raw,pins,refs,trees,witness,96,34)
 inspect(repo,HINGE,parent,hraw,pins,refs,trees,witness,164,62)
 need(len(pins)==209 and len(refs)==75 and pins.get(HFILE)==HSHA and OLD not in pins,'exact compatible union; hinge actual already pinned');pins[OLD]=OLD_SHA
 for p,r in witness.items():need(row(repo,parent,p)==row(repo,r,p),'exact old complete draft tree '+p)
 for r,t in BIND:refs[r]=None;trees[r]=t
 need(len(refs)==78,'exact ancestry union')
 for folder,names in ((SOURCE,SOURCE_PINS),(DIR,FILES)):
  rows=git(repo,'ls-tree','-r',parent,'--',folder).decode().splitlines()
  need(sorted(x.split('\t')[1] for x in rows)==sorted(folder+'/'+n for n in names) and all(x.startswith('100644 blob ') for x in rows),'exact new package inventory')
  for n in names:
   q=folder+'/'+n;h=sha(blob(repo,parent,q));need(q not in pins and (folder!=SOURCE or h==SOURCE_PINS[n]),'exact new package pin');pins[q]=h
 need(len(pins)==219 and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact 219 pins and generator')
 chain=git(repo,'rev-list','--first-parent','--max-count=1023',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<1024,'bounded1024 reserve exhausted')
 need(max(counts.values())+8>=512,'1024 only because strict512 reserve insufficient')
 s=once(raw,PREV,parent,3);s=once(s,OLD,NEW,3);s=once(s,OLD_MESSAGE,MESSAGE,2)
 s=once(s,'name: Owned simulator exact returned PID OS observation V4 (not a product pass)','name: One owned Duo boot disjoint hinge or timeout-only observation (diagnostic only)')
 s=once(s,'Owned simulator returned app PID observation and encrypt fail receipt','One owned Duo boot disjoint diagnostic and encrypt fail receipt')
 s=once(s,'duo-owned-simulator-pid-v4.XXXXXXXX','duo-dual-owned-boot-branch.XXXXXXXX')
 s=once(s,'duo-owned-simulator-pid-v4-transfer-','duo-dual-owned-boot-branch-transfer-',6)
 s=once(s,'name: duo-owned-simulator-pid-v4-','name: duo-dual-owned-boot-branch-')
 start=s.index('          test "$(git rev-parse --verify HEAD~');end=s.index('          test "$(git diff --no-renames --name-status',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n' for r,t in trees.items())
 guards+=f'          test "$(git rev-list --first-parent --count HEAD)" -ge {max(counts.values())+9}\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 s=s[:start]+guards+s[end:]
 s=once(s,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 a='          exec >/dev/null 2>&1\n          phase=INPUTS'
 b='          exec >/dev/null 2>&1\n          allocation_start="$(python3 -I -B -c \'import time;print(time.monotonic())\' 3>&-)"\n          phase=INPUTS'
 s=once(s,a,b)
 hinge_src=hraw.split('          phase=POSE_SOURCE\n',1)[1].split('          test -z "$(git status --short --untracked-files=all)"',1)[0]
 need(len(hinge_src.splitlines())==17 and all(x.startswith('          python3 ') for x in hinge_src.splitlines()),'exact prior hinge source suite')
 check='          python3 -B '+OLD_SOURCE+'/test_namespace.py "$PWD" 3>&-\n'
 added=check+hinge_src+'          python3 -I -B '+SOURCE+'/run.py check 3>&-\n'+'          python3 -B '+SOURCE+'/test_dual.py "$PWD" -q 3>&-\n'
 s=once(s,check,added)
 anchor=f'          git ls-tree -r HEAD -- {OLD_SOURCE} | cmp - <(git ls-tree -r 506febca8653f8f37acae94d6dfea663066b4d1c -- {OLD_SOURCE})\n'
 s=once(s,anchor,anchor+f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n')
 s=once(s,f'{OLD_SOURCE} {OLD_OUTER} -type l',f'{OLD_SOURCE} {OLD_OUTER} {SOURCE} {DIR} -type l')
 s=once(s,'phase=POST_TIMEOUT_APP_SIMULATOR_PID_OS_OBSERVATION_V4','phase=ONE_OWNED_BOOT_DISJOINT_DIAGNOSTIC')
 a='            GITHUB_SHA="$GITHUB_SHA" GITHUB_RUN_ID="$GITHUB_RUN_ID" '+chr(92)+'\n'+'            python3 -I -B '+OLD_SOURCE+'/diagnostic.py run --repo "$PWD" --ref "$GITHUB_SHA" --out "$PWD/citation-proof" 3>&- || host_rc=$?'
 b='            GITHUB_SHA="$GITHUB_SHA" GITHUB_RUN_ID="$GITHUB_RUN_ID" DUO_BRANCH_ALLOCATION_START_MONOTONIC="$allocation_start" '+chr(92)+'\n'+'            python3 -I -B '+SOURCE+'/run.py run 3>&- || host_rc=$?'
 s=once(s,a,b)
 gate='          python3 -I -B -c \'import math,sys,time;t=float(sys.argv[1]);r=int(sys.argv[2]);n=time.monotonic();assert math.isfinite(t) and 0<t<=n and n+r<=t+2880\' "$allocation_start" '
 before=gate+'330 3>&-\n';after=gate+'300 3>&-\n'
 seal='          python3 -I -B '+OLD_OUTER+'/finalize.py prepare --repo "$PWD" --ref "$GITHUB_SHA" --out "$PWD/citation-proof" --host-exit "$host_rc" 3>&-'
 newseal=before+'          python3 -I -B '+DIR+'/finalize.py prepare --repo "$PWD" --ref "$GITHUB_SHA" --out "$PWD/citation-proof" --host-exit "$host_rc" --allocation-start "$allocation_start" 3>&-'
 s=once(s,seal,newseal)
 moved='          mv ../private.age "$runner_temp/duo-dual-owned-boot-branch-transfer-$GITHUB_RUN_ID/object.age"'
 s=once(s,moved,after+moved)
 s=once(s,'DUO POST TIMEOUT APP SIMULATOR PID OS OBSERVATION V4 CIPHERTEXT SHA256','DUO ONE OWNED BOOT DISJOINT CIPHERTEXT SHA256')
 s=once(s,'DUO_POST_TIMEOUT_APP_SIMULATOR_PID_OS_OBSERVATION_V4_NOT_PRODUCT_PASS','DUO_ONE_OWNED_BOOT_DISJOINT_NOT_PRODUCT_PASS')
 ot=raw.split('          phase=POST_TIMEOUT_APP_SIMULATOR_PID_OS_OBSERVATION_V4\n',1)[1]
 expected=ot.replace(a,b).replace(seal,newseal).replace('duo-owned-simulator-pid-v4-transfer-','duo-dual-owned-boot-branch-transfer-').replace('name: duo-owned-simulator-pid-v4-','name: duo-dual-owned-boot-branch-').replace(moved,after+moved).replace('DUO POST TIMEOUT APP SIMULATOR PID OS OBSERVATION V4 CIPHERTEXT SHA256','DUO ONE OWNED BOOT DISJOINT CIPHERTEXT SHA256').replace('DUO_POST_TIMEOUT_APP_SIMULATOR_PID_OS_OBSERVATION_V4_NOT_PRODUCT_PASS','DUO_ONE_OWNED_BOOT_DISJOINT_NOT_PRODUCT_PASS')
 need(s.split('          phase=ONE_OWNED_BOOT_DISJOINT_DIAGNOSTIC\n',1)[1]==expected,'exact old native setup/crypto/private suffix with dual source and budget gates only')
 need(s.count(SOURCE+'/run.py run 3>&-')==1 and s.count('actions/upload-artifact@')==1 and s.count('ci/d09/seal.py fail ')==1 and 'timeout-minutes: 48' in s and 'group: duo-d09-root-273' in s and 'cancel-in-progress: false' in s and '--depth=1024' in s and 'export TMPDIR="$temp"' in s and 'workflow_dispatch' not in s and 'downloadPlatform' not in s and 'downloadComponent' not in s and 'recordVideo' not in s and 'simctl' not in s and s.count('c.xcode();c.generator_fetch();c.generator_install()')==1,'sole exact dual native route')
 return s,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct dual workflow child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==text.encode(),'exact single new regular workflow bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_ONE_OWNED_BOOT_DISJOINT_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
