"""Dormant exact CoreDevice screenrecording leaf-help-only activation generator."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='b405274151e4feedc1422c8e2b6cad46767952de';ACT_TREE='fb3c6522f9fcbc2ba2ea878451ca36682c76a3ec';ACT_PARENT='591387a11d5fa2feb9649ca4ac5fd795792140a1'
ACT_MESSAGE='Discover exact unallocated Duo simulator CoreDevice capability with fresh strict identity [duo-devicectl-capability-hardened-reallocate]'
OLD='.github/workflows/duo-devicectl-capability-hardened-reallocate-d09.yml';OLD_SHA='b38846eddbdc4675f8436d0d4946fed1931e58aeae6f03bb4e42978c3c4eabdf'
FREEZE='46f06e5fd588c8d586022578e043bd2991af0885';TREE='d073df433224ff02cc06beafd9a037ba6c496abb'
SOURCE='ci/devicectl-screenrecording-help-draft';DIR='ci/devicectl-screenrecording-help-outer-draft';FILES=('README.md','generate.py','test_wiring.py')
NEW='.github/workflows/duo-devicectl-screenrecording-help-v1.yml';MESSAGE='Observe exact installed CoreDevice screenrecording leaf help only [duo-devicectl-screenrecording-help-v1]'
SOURCE_PINS={'README.md':'e98018cbce9b0af1c6de6a6308685402c5ee1929898bf2f4a8ee3630ae11f302','help.py':'e63afb1f3f6eb6e455d2264255e3767c109ba1800969701e8a5a60dbfe318eed','test_help.py':'7f01bdab8b05cf46f7928071db915f37f28cc48714d484b17a59ce1ae4b045cb'}
SUPPORT={'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','ci/duo-devicectl-cap-probe-draft/probe.py':'c70e70dcb4bdb7a7d79af56cf79ebb4ef83625ac4c73b1855c8966572e475e89','ci/d09/seal.py':'906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f','ci/receipt/verify.py':'3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1','ci/archive-live-generated-v5-draft/cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c'}
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(r,*a):return sp.check_output(['git','--no-replace-objects','-C',str(r),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(r,ref,p):return git(r,'ls-tree',ref,'--',p)
def blob(r,ref,p):
 need(re.fullmatch(rb'100(?:644|755) blob [0-9a-f]{40}\t'+re.escape(p.encode())+rb'\n',row(r,ref,p)),'exact regular blob '+p)
 return git(r,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def split(s,a,b):
 need(s.count(a)==s.count(b)==1,'exact template boundaries');x=s.index(a)+len(a);y=s.index(b,x);return s[:x],s[x:y],s[y:]
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW),'duplicate workflow')
 for ref,t in ((ACT,ACT_TREE),(FREEZE,TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact actual source tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==ACT_MESSAGE,'exact actual historical activation')
 need(git(repo,'diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact historical workflow-only scope')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'formal product drift')
 need(row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE) and set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_PINS},'exact source freeze directory')
 pins={}
 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(sha(blob(repo,parent,p))==h,'exact reviewed leaf help source');pins[p]=h
 for p,h in SUPPORT.items():need(sha(blob(repo,parent,p))==sha(blob(repo,ACT,p))==h,'exact historical help/transport input');pins[p]=h
 old=blob(repo,ACT,OLD);need(sha(old)==OLD_SHA and old==blob(repo,parent,OLD),'exact prior template');pins[OLD]=OLD_SHA
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact new outer inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==b,'exact own source');pins[p]=sha(b)
 need(len(pins)==12,'exact input pin count')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={r:chain.index(r)+1 for r in (FORMAL,ACT,FREEZE)};need(max(counts.values())+8<512,'bounded shallow512 history')
 t=old.decode();a,_,b=split(t,f'          test "$(git show -s --format=%P HEAD)" = "{ACT_PARENT}"\n','          phase=ENCRYPTOR\n')
 t=a+''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())+''.join(f'          test "$(git rev-parse {r}^{{tree}})" = {tree}\n' for r,tree in ((ACT,ACT_TREE),(FREEZE,TREE)))
 t+=f'''          test "$(git rev-parse HEAD:ci)" = "{git(repo,'rev-parse',parent+':ci').decode().strip()}"
          test "$(git show -s --format=%B HEAD)" = '{MESSAGE}'
          test "$(git diff --no-renames --name-status "$base" HEAD --)" = "$(printf 'A\\t{NEW}')"
          test "$(git ls-tree HEAD -- {NEW} | cut -d' ' -f1)" = 100644
          git diff --quiet {FORMAL} HEAD -- {' '.join(PRODUCT)}
'''
 for p in PRODUCT:t+=f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",parent+":"+p).decode().strip()}"\n'
 t+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+"          END\n"
 t+=f'''          shasum -a 256 -c ../inputs
          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})
          test -z "$(find {SOURCE} {DIR} -type l -print)"
          test -z "$(git status --short --untracked-files=all)"
          python3 -I -B {SOURCE}/help.py source --repo "$PWD" 3>&-
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
'''+b
 a,_,b=split(t,'          phase=CAPABILITY_STAGE0\n','          phase=SEAL\n')
 t=a+f'''          env HELP_TEST_AGE="$temp/age/age" HELP_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -B {SOURCE}/test_help.py -v 3>&-
          test -z "$(git status --short --untracked-files=all)"
          host_rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 \\
            USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 \\
            python3 -I -B {SOURCE}/help.py run --repo "$PWD" --out "$PWD/citation-proof" 3>&- || host_rc=$?
          test "$host_rc" = 2
          python3 -I -B - 3>&- <<'CHECK_HELP_ONLY'
          import sys,pathlib,stat
          sys.path.insert(0,"{SOURCE}")
          import help as h
          root=pathlib.Path("citation-proof").resolve();h.validate(root)
          assert root.stat().st_mode&0o077==0 and all(p.stat().st_mode&0o077==0 for p in root.iterdir())
          CHECK_HELP_ONLY
'''+b
 t=once(t,'name: D09 Duo simulator-only hardened reallocation capability (not a product pass)','name: CoreDevice installed screenrecording leaf help only (not a product pass)')
 t=once(t,'paths: ['+OLD+']','paths: ['+NEW+']')
 t=once(t,ACT_MESSAGE,MESSAGE);t=once(t,ACT_PARENT,parent,3);t=once(t,'timeout-minutes: 25','timeout-minutes: 15')
 t=once(t,'temp=$(mktemp -d "$RUNNER_TEMP/cap-hardened-reallocate.XXXXXXXX")','runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"\n          temp="$(mktemp -d "$runner_temp/coredevice-screenrecording-help.XXXXXXXX")"\n          export TMPDIR="$temp"\n          test "$(cd "$temp" && pwd -P)" = "$temp"')
 t=once(t,'cap-hardened-reallocate-transfer-','coredevice-screenrecording-help-transfer-',6)
 head,tail=t.split('      - name: Transfer one diagnostic ciphertext',1)
 head=once(head,'$RUNNER_TEMP/coredevice-screenrecording-help-transfer-','$runner_temp/coredevice-screenrecording-help-transfer-',4)
 t=head+'      - name: Transfer one diagnostic ciphertext'+tail
 t=once(t,'name: d09-duo-devicectl-capability-hardened-reallocate-','name: coredevice-screenrecording-help-v1-')
 t=once(t,'tar -C .. -xzf ../age.tgz age/age','tar -C .. -xzf ../age.tgz age/age age/age-keygen')
 t=once(t,"printf 'SEALED %s\\n'","printf 'COREDEVICE SCREENRECORDING HELP CIPHERTEXT SHA256 %s\\n'")
 t=once(t,'CAPABILITY_STAGE0_BLOCKED_NOT_PRODUCT_PASS','COREDEVICE_SCREENRECORDING_HELP_ONLY_NOT_PRODUCT_PASS')
 t=once(t,'phase=CAPABILITY_STAGE0','phase=HELP_ONLY')
 need(t.count(SOURCE+'/help.py run --repo')==1 and t.count('actions/upload-artifact@')==1 and 'host_hardened.py 3>&-' not in t and 'workflow_dispatch' not in t and 'downloadPlatform' not in t and 'downloadComponent' not in t and 'simctl' not in t and 'devicectl device ' not in t,'sole help-only source entry')
 return t,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact single path bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('COREDEVICE_SCREENRECORDING_HELP_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
