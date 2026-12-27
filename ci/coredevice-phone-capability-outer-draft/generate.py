"""Dormant exact one ordinary-phone capability-only outer, never dispatcher."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='988aa48ac6b5c6816d5d5c89118cef7ad328257a';ACT_TREE='72438c45ef76c08b77fa4d89682ff2d5b04259a1';ACT_PARENT='f590810349109051be0cfca0bbe6c1f46866ab5a';ACT_MESSAGE='Observe exact installed CoreDevice screenrecording leaf help only [duo-devicectl-screenrecording-help-v1]'
OLD='.github/workflows/duo-devicectl-screenrecording-help-v1.yml';OLD_SHA='6a1db28f0269c508d27f950c11151e11c1eebfbfcacacfb9a23cd9218b7bdfaa'
FREEZE='b4c541907208512c46d2cf8b7443b64dff3ca5bd';TREE='3accafd296e1d087ce3fc759d7706c20a07622d0'
V2='4cea0e6ed3ce29c52da06344fbae888441726473';V2_TREE='2dbe68af2276e328825a814b0ad7fe7e90799ad3'
V1='7ab7c7e8d523dcbd3c304a4416cbb45b8776287e';V1_TREE='04f1211f9ce54167d827a585279dbea57415e2cb'
V1_ACT='8b7d50238355bec276d8406e0c131e3f0290c5e0';V1_ACT_TREE='eae77d9ad98063bd2a9f0e88f5f5b69f57ff45ce'
STAGE0='b405274151e4feedc1422c8e2b6cad46767952de';STAGE0_TREE='fb3c6522f9fcbc2ba2ea878451ca36682c76a3ec'
HELP_FREEZE='46f06e5fd588c8d586022578e043bd2991af0885';HELP_TREE='d073df433224ff02cc06beafd9a037ba6c496abb'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
SOURCE='ci/coredevice-phone-capability-draft';DIR='ci/coredevice-phone-capability-outer-draft';FILES=('README.md','generate.py','test_wiring.py')
NEW='.github/workflows/duo-coredevice-phone-primary-capability-v1.yml';MESSAGE='Observe exact ordinary phone CoreDevice primary capture capability only [duo-coredevice-phone-primary-capability-v1]'
SOURCE_PINS={'README.md':'1c6706d51e626fdd8cf2f388886db1639fe961c40a4678a0ca79e2c6dc4c8807','diagnostic.py':'b6002d7a7b73677e0b1fffbe8563ae58e60c79d2ae3c5cb3d6083ecc296bf4a2','pack_worker.py':'78fc48c00c802135ffba0c6b11b99f4cd1f3e3f5c0d02f2286ab75e0b7238675','receipt.py':'9657192ce29bd44d6e59c7b870d741640dbd619526bf1858870aa1a6c3e0af91','run.py':'914ab190a2f1e3288a9405f1c58a3e8bd6cdffe7b6b946f14f940010c177afdb','test_capability.py':'9e4dc61c63a581774bd19f3a00285d39c88e8dd07757c636bc945a071777af74'}
SUPPORT={'ci/duo-coredevice-display-bracketed-v2-draft/diagnostic.py':'7b8c7443d7de52a9b8fa28236d2d946e6b5338c7dbc49725693271e3ffc8d77d','ci/duo-coredevice-display-readonly-draft/diagnostic.py':'aa66453762d28e1cb436f84c3977e4f7cb3ca9bc3ddee29d7c8aada00ffc079c','ci/duo-devicectl-cap-hardened-draft/host_hardened.py':'565371bceef0c7fea5d38186c56c93fd9baa651b2340b65ace880cc1e62f43bd','ci/duo-devicectl-cap-probe-draft/probe.py':'c70e70dcb4bdb7a7d79af56cf79ebb4ef83625ac4c73b1855c8966572e475e89','ci/duo-devicectl-cap-workflow-draft/host.py':'af392f255ac1a35d4a8da27dc58b41367b5338b4626b49e616fcad73f7f50316','ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','ci/duo-pose-runtime-install-draft/run.py':'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649','ci/duo-pose-afterboot-retry-draft/run.py':'9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b','ci/record_phone_layout.py':'66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9','ci/original_sample_table.py':'85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5','ci/epub16-boundary-recovery-draft/capture.py':'b85f478918d33d2093cd783e296c0a8d7e22691746c9b8439e87f0c9226dc9b4','ci/epub-targeted-boot-receipt-draft/receipt.py':'4f3cd1f2f0fafef3863c5d780db67e1d311487a19ffd2b61abea29011ec455a8','ci/pdf-deadline-outer-draft/outer.py':'680ce0a8af7a6b59242e63ef64f63ba9dd4f687eaf8a08a362678a381cdce5ca','ci/archive-live-generated-v5-draft/cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(r,*a):return sp.check_output(['git','--no-replace-objects','-C',str(r),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(r,ref,p):return git(r,'ls-tree',ref,'--',p)
def blob(r,ref,p):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\n',row(r,ref,p)),'exact regular blob '+p);return git(r,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def split(s,a,b):
 need(s.count(a)==s.count(b)==1,'exact template boundaries');x=s.index(a)+len(a);y=s.index(b,x);return s[:x],s[x:y],s[y:]
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent history')
 need(not row(repo,parent,NEW),'duplicate workflow')
 refs=((ACT,ACT_TREE),(FREEZE,TREE),(V2,V2_TREE),(V1,V1_TREE),(V1_ACT,V1_ACT_TREE),(STAGE0,STAGE0_TREE),(HELP_FREEZE,HELP_TREE))
 for ref,t in refs:
  need(re.fullmatch('[a-f0-9]{40}',ref) and re.fullmatch('[a-f0-9]{40}',t),'actual source freeze must be bound')
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact source/actual tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==ACT_MESSAGE and git(repo,'diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact historical workflow-only activation')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'formal product drift')
 need(row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE) and set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_PINS},'exact source freeze directory')
 pins={}
 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(sha(blob(repo,parent,p))==h,'exact reviewed phone source');pins[p]=h
 for p,h in SUPPORT.items():
  need(sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact reviewed transitive source '+p);pins[p]=h
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact historic template bytes');pins[OLD]=OLD_SHA
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact new outer inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==b,'exact outer source');pins[p]=sha(b)
 need(len(pins)==24,'exact 24 explicit pins')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={r:chain.index(r)+1 for r in (FORMAL,*[r for r,t in refs])};need(max(counts.values())+8<512,'bounded shallow512 history')
 t=raw.decode();a,_,b=split(t,f'          test "$(git show -s --format=%P HEAD)" = "{ACT_PARENT}"\n','          phase=ENCRYPTOR\n')
 t=a+''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())+''.join(f'          test "$(git rev-parse {r}^{{tree}})" = {tree}\n' for r,tree in refs)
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
          python3 -I -B - "$PWD" "$GITHUB_SHA" 3>&- <<'SOURCE_ONLY'
          import sys,pathlib
          sys.path.insert(0,str(pathlib.Path(sys.argv[1])/"{SOURCE}"))
          import receipt
          receipt.scope(pathlib.Path(sys.argv[1]),sys.argv[2])
          SOURCE_ONLY
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
'''+b
 a,_,b=split(t,'          phase=HELP_ONLY\n','          cipher_sha=')
 t=a+f'''          env PHONE_CAP_TEST_AGE="$temp/age/age" PHONE_CAP_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -B {SOURCE}/test_capability.py -v 3>&-
          test -z "$(git status --short --untracked-files=all)"
          host_rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 \\
            USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 \\
            GITHUB_SHA="$GITHUB_SHA" GITHUB_RUN_ID="$GITHUB_RUN_ID" \\
            python3 -B "$PWD/{SOURCE}/run.py" --repo "$PWD" --out "$temp/citation-proof" --cipher "$runner_temp/coredevice-phone-capability-transfer-$GITHUB_RUN_ID/object.age" --age "$temp/age/age" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" 3>&- || host_rc=$?
          test "$host_rc" = 1
          phase=SEAL
          test "$(find "$runner_temp/coredevice-phone-capability-transfer-$GITHUB_RUN_ID" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = 1
          python3 -I -B - "$runner_temp/coredevice-phone-capability-transfer-$GITHUB_RUN_ID/object.age" 3>&- <<'CAP_CIPHER'
          import os,pathlib,stat,sys
          p=pathlib.Path(sys.argv[1]);s=p.lstat()
          assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_mode&0o077==0 and 31<s.st_size<=(1<<30)+(64<<20)
          CAP_CIPHER
          cipher_sha='''+b[len('          cipher_sha='):]
 t=once(t,'name: CoreDevice installed screenrecording leaf help only (not a product pass)','name: CoreDevice ordinary phone primary capture capability only (not a product pass)')
 t=once(t,'paths: ['+OLD+']','paths: ['+NEW+']')
 t=once(t,ACT_MESSAGE,MESSAGE);t=once(t,ACT_PARENT,parent,3)
 t=once(t,'timeout-minutes: 15','timeout-minutes: 30')
 t=once(t,'coredevice-screenrecording-help.XXXXXXXX','coredevice-phone-capability.XXXXXXXX')
 t=once(t,'coredevice-screenrecording-help-transfer-','coredevice-phone-capability-transfer-',4)
 t=once(t,'name: coredevice-screenrecording-help-v1-','name: coredevice-phone-primary-capability-v1-')
 t=once(t,'COREDEVICE SCREENRECORDING HELP CIPHERTEXT SHA256','COREDEVICE PHONE CAPABILITY CIPHERTEXT SHA256')
 t=once(t,'COREDEVICE_SCREENRECORDING_HELP_ONLY_NOT_PRODUCT_PASS','COREDEVICE_PHONE_CAPABILITY_ONLY_NOT_PRODUCT_PASS')
 t=once(t,'phase=HELP_ONLY','phase=PHONE_CAPABILITY')
 need(t.count(SOURCE+'/run.py" --repo')==1 and t.count('actions/upload-artifact@')==1 and 'workflow_dispatch' not in t and 'downloadPlatform' not in t and 'downloadComponent' not in t and 'host_hardened.py 3>&-' not in t,'single capability sender')
 return t,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent);need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact one path bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('COREDEVICE_PHONE_CAPABILITY_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
