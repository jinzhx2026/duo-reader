"""Dormant E8 exact one-workflow outer; never push/dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
FAILED='be5eba5e8cd0a1189a27e6b5ce66c7c93008a8bb';FAILED_TREE='44cedba6256712ce32afb1b63fa70218ee898232'
FAILED_PARENT='7f683d6fb48126ffae19a7d7f92f13721d3b93b7'
TEMPLATE='.github/workflows/duo-epub16-targeted-boot-policy-v1.yml';TEMPLATE_SHA='11944bb1c83883705ba2b011ab74d4ba10557b0845298eefd046e0d60da46d6c'
FAILED_MESSAGE='Verify targeted EPUB16 with same-UUID boot readiness and one untouched original [duo-epub16-targeted-boot-policy-v1]'
SOURCE='ci/epub8-first-readable-draft';SOURCE_FREEZE='cfc800af118f55c1c500258fd8aacd0427321cca';SOURCE_TREE='57dda988e26e551d894891544d7ea2d93be92752'
NATIVE='ci/epub8-first-readable-native-draft';NATIVE_FREEZE='cd4dd050aa0b6606a0cf15419f8262eea3540d09';NATIVE_TREE='f5fe69d93586390d087175dc1aafdf84065903a9'
GEOM='ci/epub8-geometry-draft';GEOM_FREEZE='f4a994603ebe5f3a40278d05133993b6526f1daf';GEOM_TREE='a93dcff1e87aeb7da1cacf0d039790c8dc5f8a80'
ACT='fd3c616589461518b28cf115e0ec7ab3d19ffb6b';ACT_TREE='0f75d00146a70c508f27a1996dcf14bdbca3e1a5'
SETUP='ci/e02-native-rc-v3-draft/setup.py';SETUP_SHA='cd9079c7ae6d0f2b0cc72397c7eb5137d0823e538e7a86e90b418f037c0e820d'
SETUP_PINS={'ci/f02-f03-host-execution-v2-draft/invoke.py':'e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d','ci/duo-pose-metal-toolchain-draft/run.py':'337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05','ci/duo-pose-metal-prefix-v5-draft/run.py':'f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86','ci/duo-pose-runtime-install-draft/run.py':'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649','ci/coredevice-phone-capability-runtime-v2-draft/diagnostic.py':'cdceb727244f297813599ca8f45657ffbf48dac209e47f80780083c6164d506f','ci/compile_inner_ticks.py':'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4','ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',SETUP:SETUP_SHA}
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';FORMAL_PATHS=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
OLD_RECEIPT='ci/epub-targeted-boot-receipt-draft'
DIR='ci/epub8-first-readable-outer-draft';NEW='.github/workflows/duo-epub8-first-readable-original-v1.yml'
MESSAGE='Verify EPUB8 first-readable no-scroll reopen with exact one original [duo-epub8-first-readable-original-v1]';DEPTH=1024;RESERVE=8
FILES=('README.md','generate.py','clock_gate.py','test_wiring.py')
FREEZES=((FAILED,FAILED_TREE),(SOURCE_FREEZE,SOURCE_TREE),(NATIVE_FREEZE,NATIVE_TREE),(GEOM_FREEZE,GEOM_TREE),(ACT,ACT_TREE))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,path):return git(repo,'ls-tree','-z',ref,'--',path)
def blob(repo,ref,path):
 need(re.fullmatch(rb'100(?:644|755) blob [0-9a-f]{40}\t'+re.escape(path.encode())+rb'\0',row(repo,ref,path)),'unsafe tracked pin '+path)
 return git(repo,'show',ref+':'+path)
def once(text,a,b,n=1):
 need(text.count(a)==n,'exact template anchor '+a[:80]);return text.replace(a,b)
def block(text,start,end):
 need(text.count(start)==text.count(end)==1,'exact template boundaries');a=text.index(start)+len(start);b=text.index(end,a)
 return text[:a],text[a:b],text[b:]
def freeze(repo,parent,ref,tree):
 need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact freeze tree');git(repo,'merge-base','--is-ancestor',ref,parent)
def package(repo,parent,ref,folder,names):
 need(row(repo,parent,folder)==row(repo,ref,folder),'exact frozen package tree '+folder)
 paths={folder+'/'+n for n in names}
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines())==paths,'exact package inventory')
 return {p:sha(blob(repo,ref,p)) for p in paths}
def reserve(counts):need(max(counts.values())+RESERVE<DEPTH,'insufficient bounded shallow1024 reserve')
def render(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch(r'[0-9a-f]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent history')
 need(not row(repo,parent,NEW),'new workflow already exists')
 for ref,tree in FREEZES:freeze(repo,parent,ref,tree)
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*FORMAL_PATHS),'formal product scope drift')
 raw=blob(repo,FAILED,TEMPLATE);need(sha(raw)==TEMPLATE_SHA and blob(repo,parent,TEMPLATE)==raw,'exact prior actual workflow')
 a,body,b=block(raw.decode(),"          cat > ../inputs <<'END'\n",'          END\n');pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m is not None,'old pin syntax')
  h,p=m.groups();need(p not in pins and sha(blob(repo,FAILED,p))==sha(blob(repo,parent,p))==h,'prior pin drift '+p);pins[p]=h
 need(len(pins)==88,'exact prior 88 pins')
 for new in ({TEMPLATE:TEMPLATE_SHA},package(repo,parent,SOURCE_FREEZE,SOURCE,('README.md','check.py','test_source.py')),package(repo,parent,NATIVE_FREEZE,NATIVE,('README.md','target.py','receipt.py','run.py','pack_worker.py','test_receipt.py')),package(repo,parent,GEOM_FREEZE,GEOM,('README.md','test_geometry.py')),SETUP_PINS):
  for p,h in new.items():need(pins.get(p,h)==h and sha(blob(repo,parent,p))==h,'exact added pin '+p);pins[p]=h
 own=set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())
 need(own=={DIR+'/'+n for n in FILES},'exact outer source inventory')
 for p in own:
  data=blob(repo,parent,p);need((repo/p).read_bytes()==data and (repo/p).resolve()==repo/p,'own source drift');pins[p]=sha(data)
 need(len(pins)==111,'exact 111 pins')
 need(a.count(TEMPLATE)+b.count(TEMPLATE)==4,'exact activation path count')
 t=a.replace(TEMPLATE,NEW)+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+b.replace(TEMPLATE,NEW)
 a,body,b=block(t,'          # BEGIN PINNED BASELINE ANCESTRY\n','          # END PINNED BASELINE ANCESTRY')
 lines=body.splitlines();counts={};trees={};i=0
 while i<len(lines) and lines[i].startswith('          git cat-file -e '):
  m=re.fullmatch(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}',lines[i]);need(m is not None and i+2<len(lines),'exact prior ancestry')
  ref=m[1];need(ref not in counts and lines[i+1]==f'          git merge-base --is-ancestor {ref} HEAD','exact prior ancestry check')
  n=re.fullmatch(r'          test "\$\(git rev-list --count '+ref+r'\.\.HEAD\)" = "([0-9]+)"',lines[i+2])
  need(n is not None and int(n[1])==int(git(repo,'rev-list','--count',ref+'..'+FAILED)),'exact old count');git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1;i+=3
 need(len(counts)==11,'exact old ancestor count')
 for line in lines[i:]:
  m=re.fullmatch(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = ([a-f0-9]{40})',line);need(m is not None,'exact prior tree syntax')
  ref,tree=m.groups();need(ref in counts and ref not in trees,'prior freeze identity');freeze(repo,parent,ref,tree);trees[ref]=tree
 need(len(trees)==6,'exact old freeze count')
 for ref,tree in FREEZES:
  need(ref not in counts,'distinct added ancestor');counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1;trees[ref]=tree
 reserve(counts)
 t=a+''.join(f'          git cat-file -e {ref}^{{commit}}\n          git merge-base --is-ancestor {ref} HEAD\n          test "$(git rev-list --count {ref}..HEAD)" = "{n}"\n' for ref,n in counts.items())+''.join(f'          test "$(git rev-parse {ref}^{{tree}})" = {tree}\n' for ref,tree in trees.items())+b
 t=once(t,FAILED_MESSAGE,MESSAGE,2);t=once(t,'name: EPUB16 exact same-UUID boot readiness and targeted original','name: EPUB8 first-readable original and no-scroll return')
 t=once(t,FAILED_PARENT,parent,3);t=once(t,'--depth=512 ','--depth=1024 ')
 oldtree=git(repo,'rev-parse',FAILED+':ci').decode().strip()
 t=once(t,f'          test "$(git rev-parse HEAD:ci)" = "{oldtree}"',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"')
 anchor='          shasum -a 256 -c ../inputs\n'
 t=once(t,anchor,anchor+''.join(f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {ref} -- {folder})\n' for folder,ref in ((SOURCE,SOURCE_FREEZE),(NATIVE,NATIVE_FREEZE),(GEOM,GEOM_FREEZE)))+f'          test -z "$(find {SOURCE} {NATIVE} {GEOM} {DIR} -type l -print)"\n')
 anchor="          printf 'EPUB16 SOURCE REGRESSIONS OK\\n' >&3"
 t=once(t,anchor,f'          run_regression EPUB8-SOURCE {SOURCE} python3 -B {SOURCE}/test_source.py . -q\n          run_regression EPUB8-NATIVE {NATIVE} python3 -B {NATIVE}/test_receipt.py -q\n          run_regression EPUB8-CLOCK {DIR}/test_wiring.py python3 -B {DIR}/test_wiring.py Tests.test_clock -q\n'+anchor)
 a,_,b=block(t,'          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n','          phase=ENCRYPTOR\n')
 t=a+'''          runner_account=$(/usr/bin/id -un)
          [[ "$runner_account" =~ ^[A-Za-z_][A-Za-z0-9_.-]{0,63}$ ]]
          export USER="$runner_account" LOGNAME="$runner_account"
'''+''.join(f'          phase={p.upper()}\n          python3 -I -B {SETUP} {p} --repo "$PWD" 3>&-\n' for p in ('toolchain','metal','generator','runtime'))+b
 # Original private upload/retention path and exact bound source preserved.
 t=once(t,f'run_regression AGE-ROUNDTRIP {OLD_RECEIPT} env EPUB16_TEST_AGE="$temp/age/age" EPUB16_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -I -B -m unittest discover -s {OLD_RECEIPT} -v',f'run_regression AGE-ROUNDTRIP {NATIVE} env EPUB16_TEST_AGE="$temp/age/age" EPUB16_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -B {NATIVE}/test_receipt.py -q')
 t=once(t,'  group: duo-d09-root-273','  group: duo-f04-independent-host-273')
 # First job step only: no clock in final upload outcome.
 a='          set +x\n          set -euo pipefail\n          umask 077\n          exec 3>&1\n'
 t=once(t,a,'          set +x\n          set -euo pipefail\n          EPUB8_CLOCK_DEADLINE="$(python3 -B -c \'import time; print(time.monotonic()+6600)\')"\n          umask 077\n          exec 3>&1\n')
 t=once(t,'          phase=NATIVE\n',f'''          phase=NATIVE
          python3 -I -B {DIR}/clock_gate.py admit "$EPUB8_CLOCK_DEADLINE" 3>&-
          mkdir -m 700 "$temp/clock-bin"
          for command in xcodebuild xcrun xcodegen; do
            cp {DIR}/clock_gate.py "$temp/clock-bin/$command"
            chmod 700 "$temp/clock-bin/$command"
          done
''')
 t=once(t,'PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp"','PATH="$temp/clock-bin:$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" EPUB8_CLOCK_DEADLINE="$EPUB8_CLOCK_DEADLINE" EPUB8_REAL_XCODEGEN="$temp/xcodegen-dist/xcodegen/bin/xcodegen"')
 t=once(t,'USER="$(/usr/bin/id -un)" DEVELOPER_DIR=', 'USER="$runner_account" LOGNAME="$runner_account" DEVELOPER_DIR=')
 t=once(t,'python3 -B '+OLD_RECEIPT+'/run.py --repo','python3 -B '+NATIVE+'/run.py --repo')
 t=once(t,'epub16-boot-transfer-','epub8-first-readable-transfer-',3)
 t=once(t,'"$runner_temp/epub16-boot.XXXXXXXX"','"$runner_temp/epub8-first-readable.XXXXXXXX"')
 t=once(t,'name: epub16-targeted-boot-policy-v1-','name: epub8-first-readable-original-v1-')
 t=once(t,'EPUB16 BOOT POLICY CIPHERTEXT SHA256 %s','EPUB8 FIRST READABLE CIPHERTEXT SHA256 %s')
 t=t.replace('EPUB16 REGRESSION','EPUB8 REGRESSION').replace('EPUB16 SOURCE REGRESSIONS OK','EPUB8 SOURCE REGRESSIONS OK')
 t+= '''      - name: Remove only this run ciphertext transfer
        if: always()
        timeout-minutes: 1
        shell: bash
        run: |
          set -euo pipefail
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]
          rm -f -- "$RUNNER_TEMP/epub8-first-readable-transfer-$GITHUB_RUN_ID/object.age" "$RUNNER_TEMP/epub8-first-readable-transfer-$GITHUB_RUN_ID/failed"
          rmdir "$RUNNER_TEMP/epub8-first-readable-transfer-$GITHUB_RUN_ID" 2>/dev/null || true
'''
 need(t.count('actions/upload-artifact@')==1 and t.count('python3 -B '+NATIVE+'/run.py --repo')==1 and OLD_RECEIPT+'/run.py --repo' not in t and 'workflow_dispatch' not in t and 'secrets.' not in t,'sole exact EPUB8 sender')
 return t,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(re.fullmatch(r'[0-9a-f]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact single workflow activation')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('EPUB8_FIRST_READABLE_WORKFLOW_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
