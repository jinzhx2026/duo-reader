"""Dormant exact owned Duo CoreDevice read-only activation binder."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='988aa48ac6b5c6816d5d5c89118cef7ad328257a';ACT_TREE='72438c45ef76c08b77fa4d89682ff2d5b04259a1'
PREV='f590810349109051be0cfca0bbe6c1f46866ab5a';PREV_TREE='9524dac5ec3bbc2238541b24a7336e470909a4d8'
OLD='.github/workflows/duo-devicectl-screenrecording-help-v1.yml';OLD_SHA='6a1db28f0269c508d27f950c11151e11c1eebfbfcacacfb9a23cd9218b7bdfaa'
OLD_MESSAGE='Observe exact installed CoreDevice screenrecording leaf help only [duo-devicectl-screenrecording-help-v1]'
FREEZE='7ab7c7e8d523dcbd3c304a4416cbb45b8776287e';TREE='04f1211f9ce54167d827a585279dbea57415e2cb'
SOURCE='ci/duo-coredevice-display-readonly-draft';DIR='ci/duo-coredevice-display-readonly-outer-draft';FILES=('README.md','finalize.py','generate.py','test_generate.py')
NEW='.github/workflows/duo-coredevice-display-readonly-v1.yml';MESSAGE='Discover exact owned Duo CoreDevice read-only display identity [duo-coredevice-display-readonly-v1]'
SOURCE_PINS={'README.md':'38a4661c792d0b1a08aefc10a8f90a5e8c7c898224b52908728fcc666c4a9c5e','diagnostic.py':'aa66453762d28e1cb436f84c3977e4f7cb3ca9bc3ddee29d7c8aada00ffc079c','test_diagnostic.py':'50831ecd8da7ef5a791d67b6292ade6953a712c476474783a7ac9517dabf6f21'}
SUPPORT={'ci/duo-devicectl-cap-hardened-draft/host_hardened.py':'565371bceef0c7fea5d38186c56c93fd9baa651b2340b65ace880cc1e62f43bd','ci/duo-pose-runtime-install-draft/run.py':'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649','ci/duo-pose-afterboot-retry-draft/run.py':'9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b'}
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(r,*a):return sp.check_output(['git','--no-replace-objects','-C',str(r),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(r,ref,p):return git(r,'ls-tree',ref,'--',p)
def blob(r,ref,p):
 need(re.fullmatch(rb'100644 blob [0-9a-f]{40}\t'+re.escape(p.encode())+rb'\n',row(r,ref,p)),'exact regular blob '+p);return git(r,'show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'previous template drift or duplicate successor')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact actual historical leaf-help activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior one-workflow activation')
 for c,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact actual/source tree');git(repo,'merge-base','--is-ancestor',c,parent)
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'formal product drift')
 need(not row(repo,ACT,SOURCE) and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE) and set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_PINS},'exact immutable current source package')
 old=blob(repo,ACT,OLD);need(sha(old)==OLD_SHA and old==blob(repo,parent,OLD),'exact actual leaf-help transfer template')
 s=old.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",s,re.S);need(len(blocks)==1,'exact previous input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact prior input pin');pins[m[2]]=m[1]
 need(len(pins)==12 and OLD not in pins,'exact historical leaf inputs');pins[OLD]=OLD_SHA
 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact current source '+p);pins[p]=h
 for p,h in SUPPORT.items():
  need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact reused bounded runtime/inventory support');pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact outer package inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==b,'exact committed own source');pins[p]=sha(b)
 need(len(pins)==23,'exact pin inventory')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',s);need(len(oldrefs)==3,'exact prior ancestors')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact prior first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,FREEZE];need(len(set(refs))==6,'exact distinct ancestor bindings')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded 512 history reserve exhausted')
 s=once(s,PREV,parent,3);s=once(s,OLD,NEW,3);s=once(s,OLD_MESSAGE,MESSAGE,2)
 s=once(s,'name: CoreDevice installed screenrecording leaf help only (not a product pass)','name: CoreDevice owned Duo read-only display identity (not a product pass)')
 s=once(s,'timeout-minutes: 15','timeout-minutes: 36')
 s=once(s,'coredevice-screenrecording-help.XXXXXXXX','coredevice-display-readonly.XXXXXXXX')
 s=once(s,'coredevice-screenrecording-help-transfer-','coredevice-display-readonly-transfer-',6)
 s=once(s,'name: coredevice-screenrecording-help-v1-','name: coredevice-display-readonly-v1-')
 start=s.index('          test "$(git rev-parse --verify HEAD~');end=s.index('          test "$(git diff --no-renames --name-status',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for line in s[start:end].splitlines():
  if re.fullmatch(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = [a-f0-9]{40}',line):guards+=line+'\n'
 for r,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE)):guards+=f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 s=s[:start]+guards+s[end:]
 s=once(s,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 start=s.index('          git ls-tree -r HEAD -- ci/devicectl-screenrecording-help-draft');end=s.index('          export DEVELOPER_DIR=',start)
 s=s[:start]+f'''          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})
          test -z "$(find {SOURCE} {DIR} -type l -print)"
          test -z "$(git status --short --untracked-files=all)"
          python3 -I -B {SOURCE}/diagnostic.py check --repo "$PWD" --ref "$GITHUB_SHA" 3>&-
          python3 -B {SOURCE}/test_diagnostic.py "$PWD" 3>&-
          test -z "$(git status --short --untracked-files=all)"
'''+s[end:]
 s=once(s,'tar -C .. -xzf ../age.tgz age/age age/age-keygen','tar -C .. -xzf ../age.tgz age/age')
 start=s.index('          phase=HELP_ONLY\n');end=s.index('          phase=SEAL\n',start)
 s=s[:start]+f'''          phase=COREDEVICE_READONLY
          host_rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 \\
            USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 \\
            GITHUB_SHA="$GITHUB_SHA" GITHUB_RUN_ID="$GITHUB_RUN_ID" \\
            python3 -I -B {SOURCE}/diagnostic.py run --repo "$PWD" --ref "$GITHUB_SHA" --out "$PWD/citation-proof" 3>&- || host_rc=$?
          python3 -I -B {DIR}/finalize.py prepare --repo "$PWD" --ref "$GITHUB_SHA" --out "$PWD/citation-proof" --host-exit "$host_rc" 3>&-
'''+s[end:]
 s=once(s,"printf 'COREDEVICE SCREENRECORDING HELP CIPHERTEXT SHA256 %s\\n'","printf 'COREDEVICE DISPLAY READONLY CIPHERTEXT SHA256 %s\\n'")
 s=once(s,'COREDEVICE_SCREENRECORDING_HELP_ONLY_NOT_PRODUCT_PASS','COREDEVICE_DISPLAY_READONLY_NOT_PRODUCT_PASS')
 s=once(s,'transfer="$RUNNER_TEMP/coredevice-display-readonly-transfer-$GITHUB_RUN_ID"','runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"\n          transfer="$runner_temp/coredevice-display-readonly-transfer-$GITHUB_RUN_ID"')
 # Scope includes source helper imports, not additional native CLI commands
 # in the outer. Actual leaf commands exist only in the frozen diagnostic.
 need(s.count(SOURCE+'/diagnostic.py run --repo')==1 and s.count('actions/upload-artifact@')==1 and s.count('ci/d09/seal.py fail ')==1 and 'timeout-minutes: 36' in s and '--depth=512' in s and 'export TMPDIR="$temp"' in s and 'workflow_dispatch' not in s and 'downloadPlatform' not in s and 'downloadComponent' not in s and 'simctl' not in s and 'devicectl device ' not in s and 'host_hardened.py 3>&-' not in s,'sole exact readonly diagnostic route')
 # Proven transfer suffix unchanged except unique aliases and physical cleanup.
 tail=old.decode().split('          phase=SEAL\n',1)[1]
 expected=tail.replace('coredevice-screenrecording-help-transfer-','coredevice-display-readonly-transfer-').replace('name: coredevice-screenrecording-help-v1-','name: coredevice-display-readonly-v1-').replace('COREDEVICE SCREENRECORDING HELP CIPHERTEXT SHA256','COREDEVICE DISPLAY READONLY CIPHERTEXT SHA256').replace('COREDEVICE_SCREENRECORDING_HELP_ONLY_NOT_PRODUCT_PASS','COREDEVICE_DISPLAY_READONLY_NOT_PRODUCT_PASS').replace('transfer="$RUNNER_TEMP/coredevice-display-readonly-transfer-$GITHUB_RUN_ID"','runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"\n          transfer="$runner_temp/coredevice-display-readonly-transfer-$GITHUB_RUN_ID"')
 need(s.split('          phase=SEAL\n',1)[1]==expected,'exact proven fail-only transfer suffix')
 return s,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==text.encode(),'exact one workflow child scope/bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('COREDEVICE_DISPLAY_READONLY_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
