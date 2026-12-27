"""Dormant exact V4 owned Duo observed active-field display workflow."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='ae961225d3460f21fc542bacc1faf40c810c6ac1';ACT_TREE='82533157c1b4dfc7f75fa99e8e9091ad950386f2'
PREV='dbf73093da42a155e22149ee5e119999f1eaf67f';PREV_TREE='ecc6d00c01a10dd630b2994753ddfcabe3a4c6ee'
OLD='.github/workflows/duo-coredevice-display-active-field-v4.yml';OLD_SHA='7ca8df4ee4545c63cf5e68828a69bee4506fe1bf2e61f4e853f175248d7b2433'
OLD_MESSAGE='Observe exact owned Duo CoreDevice display active-field schema [duo-coredevice-display-active-field-v4]'
FREEZE='713bd11c05706561196b71195b9cda7e235c1773';TREE='31e656c8bd508893f0d072daa3508077f633f2de'
HINGE='5c8082da487cced482b415d69932ca1a70025f5a';HINGE_TREE='b782baf9ba1ef000a71fc21fa9e2b7177a72c05b'
HINGE_PARENT='e846450c6ce9228c7d161365dc45d7053502a3c7';HINGE_PARENT_TREE='2743f7669ecd93d82db3a61aac126c8057155a55'
HINGE_FILE='.github/workflows/duo-native-hinge-coredevice-bracketed-v1-reallocate-d09.yml';HINGE_SHA='32433c59135bcbccfe7cc3b26777da464f271eb26ab389f64f291690fa4fb126'
TOOL='ci/compile_inner_ticks.py';TOOL_SHA='bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4'
SOURCE='ci/duo-post-timeout-app-capability-draft';DIR='ci/duo-post-timeout-app-capability-outer-draft';FILES=('README.md','finalize.py','generate.py','test_generate.py')
OLD_SOURCE='ci/duo-coredevice-display-active-field-v4-draft';OLD_OUTER='ci/duo-coredevice-display-active-field-v4-outer-draft';OLD_SOURCE_FREEZE='1f4436fab17424394fa4425f066b6cb14ce44a77'
NEW='.github/workflows/duo-post-timeout-owned-app-capability-v1-d09.yml';MESSAGE='Observe tiny owned Duo app foreground after actual bootstatus timeout [duo-post-timeout-owned-app-capability-v1]'
SOURCE_PINS={'AppDelegate.swift':'b80df439869b4852eb588920d18f72d9a5bd47a8a1c56427e2f395c5f21f1acc','README.md':'69c1dd7d8fce8dd02815552a8242aa5946c5478bf0e9bee40f33edf33da5ff00','app_probe.py':'77ea5d00339e35084cd948ed468e99694fa53bdbb14484081e1d30aa4fd45d39','diagnostic.py':'920d5d6b8905c2afd69dc92271505b99707b102a9161d1b46e289137a36f1045','project.yml':'b402055fe62aaf5caea9e27de3f6ee134fe29640e17a2487e0bde94fbe207db8','test_probe.py':'910c65e32d549bba74461cc4ee57b0ff09a2d9984ead49906539f2e80f020b7c'}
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
 for c,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE),(HINGE,HINGE_TREE),(HINGE_PARENT,HINGE_PARENT_TREE)):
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
 need(len(pins)==47 and OLD not in pins,'exact V4 47 pins');pins[OLD]=OLD_SHA
 need(git(repo,'show','-s','--format=%P',HINGE).decode().strip()==HINGE_PARENT and git(repo,'diff','--no-renames','--name-status',HINGE_PARENT,HINGE,'--').decode().strip()=='A\t'+HINGE_FILE,'exact timed-out actual hinge activation')
 for name,h in ((HINGE_FILE,HINGE_SHA),(TOOL,TOOL_SHA)):
  need(name not in pins and sha(blob(repo,HINGE,name))==sha(blob(repo,parent,name))==h,'exact proven native toolchain provenance');pins[name]=h
 for folder in {name.rsplit('/',1)[0] for name in pins if name.startswith('ci/') and '-draft/' in name}:need(row(repo,parent,folder)==row(repo,ACT,folder),'exact prior complete draft tree')

 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact V3 source '+p);pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact V4 outer package inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);pins[p]=sha(b)
 need(len(pins)==60 and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact 60 pins and committed renderer')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',s);need(len(oldrefs)==15,'exact V3 ancestors')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact historical first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,FREEZE,HINGE,HINGE_PARENT];need(len(set(refs))==20,'exact 15 distinct ancestor bindings')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded 512 history reserve exhausted')
 s=once(s,PREV,parent,3);s=once(s,OLD,NEW,3);s=once(s,OLD_MESSAGE,MESSAGE,2)
 s=once(s,'name: CoreDevice owned Duo observed active-field display V4 (not a product pass)','name: Owned Duo tiny app after bootstatus timeout V1 (not a product pass)')
 s=once(s,'coredevice-display-active-field-v4.XXXXXXXX','duo-post-timeout-app-capability-v1.XXXXXXXX')
 s=once(s,'coredevice-display-active-field-v4-transfer-','duo-post-timeout-app-capability-v1-transfer-',6)
 s=once(s,'name: coredevice-display-active-field-v4-','name: duo-post-timeout-app-capability-v1-')
 start=s.index('          test "$(git rev-parse --verify HEAD~');end=s.index('          test "$(git diff --no-renames --name-status',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for line in s[start:end].splitlines():
  if re.fullmatch(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = [a-f0-9]{40}',line):guards+=line+'\n'
 for c,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE),(HINGE,HINGE_TREE),(HINGE_PARENT,HINGE_PARENT_TREE)):guards+=f'          test "$(git rev-parse {c}^{{tree}})" = {t}\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 s=s[:start]+guards+s[end:]
 s=once(s,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 a=f'          git ls-tree -r HEAD -- {OLD_SOURCE} | cmp - <(git ls-tree -r {OLD_SOURCE_FREEZE} -- {OLD_SOURCE})\n'
 s=once(s,a,a+f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n')
 s=once(s,f'{OLD_SOURCE} {OLD_OUTER} -type l',f'{OLD_SOURCE} {OLD_OUTER} {SOURCE} {DIR} -type l')
 s=once(s,OLD_SOURCE+'/diagnostic.py check --repo',SOURCE+'/diagnostic.py check --repo')
 s=once(s,OLD_SOURCE+'/test_active.py "$PWD"',SOURCE+'/test_probe.py "$PWD"')
 s=once(s,'phase=COREDEVICE_ACTIVE_FIELD_V4','phase=POST_TIMEOUT_APP_CAPABILITY_V1')
 s=once(s,OLD_SOURCE+'/diagnostic.py run --repo',SOURCE+'/diagnostic.py run --repo')
 s=once(s,'timeout-minutes: 36','timeout-minutes: 48')
 s=once(s,'Read-only diagnostic and encrypt fail receipt','Tiny owned app diagnostic and encrypt fail receipt')
 native_start='          host_rc=0\n          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 '+chr(92)+'\n'
 setup=r'''          host_rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 \
            python3 -I -B - 3>&- <<'APP_PROBE_TOOLCHAIN' || host_rc=$?
          import subprocess as sp,sys
          sp.run([sys.executable,'-I','-B','-c','import sys;sys.path.insert(0,"ci");import compile_inner_ticks as c;c.xcode();c.generator_fetch();c.generator_install()'],timeout=180,check=True)
          APP_PROBE_TOOLCHAIN
          if [[ "$host_rc" = 0 ]]; then
            env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 \
'''
 s=once(s,native_start,setup)
 s=once(s,'--out "$PWD/citation-proof" 3>&- || host_rc=$?\n','--out "$PWD/citation-proof" 3>&- || host_rc=$?\n          fi\n')

 s=once(s,OLD_OUTER+'/finalize.py prepare',DIR+'/finalize.py prepare')
 s=once(s,'COREDEVICE DISPLAY ACTIVE FIELD V4 CIPHERTEXT SHA256','DUO POST TIMEOUT APP CAPABILITY V1 CIPHERTEXT SHA256')
 s=once(s,'COREDEVICE_DISPLAY_ACTIVE_FIELD_V4_NOT_PRODUCT_PASS','DUO_POST_TIMEOUT_APP_CAPABILITY_V1_NOT_PRODUCT_PASS')
 need(s.count(SOURCE+'/diagnostic.py run --repo')==1 and s.count('actions/upload-artifact@')==1 and s.count('ci/d09/seal.py fail ')==1 and 'timeout-minutes: 48' in s and 'group: duo-d09-root-273' in s and 'cancel-in-progress: false' in s and '--depth=512' in s and 'export TMPDIR="$temp"' in s and 'workflow_dispatch' not in s and 'downloadPlatform' not in s and 'downloadComponent' not in s and 'simctl' not in s and 'devicectl device ' not in s and OLD_SOURCE+'/diagnostic.py run' not in s and s.count('c.xcode();c.generator_fetch();c.generator_install()')==1,'sole exact timeout app diagnostic')
 return s,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct V4 workflow child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==text.encode(),'exact single new regular workflow bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POST_TIMEOUT_OWNED_APP_CAPABILITY_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
