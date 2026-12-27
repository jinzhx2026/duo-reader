"""Exact current native Duo pose-mapping diagnostic outer; no native invocation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='b405274151e4feedc1422c8e2b6cad46767952de';TREE='fb3c6522f9fcbc2ba2ea878451ca36682c76a3ec';PREV='591387a'
OLD='.github/workflows/duo-devicectl-capability-hardened-reallocate-d09.yml';OLD_SHA='b38846eddbdc4675f8436d0d4946fed1931e58aeae6f03bb4e42978c3c4eabdf'
OLD_MESSAGE='Discover exact unallocated Duo simulator CoreDevice capability with fresh strict identity [duo-devicectl-capability-hardened-reallocate]'
NEW='.github/workflows/duo-native-pose-mapping-preflight-d09.yml';MESSAGE='Observe actual native Duo closed opened closed pose and panel mapping [duo-native-pose-mapping-preflight]'
DIR='ci/duo-pose-mapping-workflow-draft';SOURCE='ci/duo-pose-mapping-preflight-draft';FILES=('README.md','generate.py','test_generate.py')
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
# Exact official source freeze inserted once after parent confirms.
FREEZE='8023200435b7e842f48b01474d9af52dc5585b5c';FREEZE_TREE='7b3bf24b59898af80bcd48d7abbba7cc9781b6d1'
PINS={SOURCE+'/DuoPoseMappingUITests.swift':'24ecea098ce93e88b1f6470f7e531e941fa169cdf35f9f6bdf087c5ff603bad2',SOURCE+'/README.md':'7547c1ef5c339de9b74d52143910b42b3014f6917c0d1b4eea2ad533c9957ce3',SOURCE+'/run.py':'7cf468548018778010c8cb645c636b334645326093f36cd5e2722958ba47159c',SOURCE+'/test_run.py':'3533db9bcb0e52db5a5ac8ef56165b476514b1e9a214db50bbdc7b4f282ea223','project.yml':'2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82','DuoReaderUITests/ShelfAtlasTests.swift':'39e5ac02b06f3513da448332e23dc23e0664e34834023a986efb5a3799acf6d6','ci/record_shelf76.py':'ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c','ci/compile_inner_ticks.py':'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4'}
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
    need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p);return git(repo,'show',ref+':'+p)
def once(text,a,b,n=1):need(text.count(a)==n,'exact template anchor '+a[:80]);return text.replace(a,b)
def render(repo,parent):
    repo=Path(repo).resolve()
    need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full exact history')
    need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',FREEZE+'..'+parent,'--',NEW),'no previous pose activation')
    previous=git(repo,'rev-parse',PREV).decode().strip()
    need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==TREE and git(repo,'show','-s','--format=%P',ACT).decode().strip()==previous and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior blocked activation')
    need(git(repo,'diff','--no-renames','--name-status',previous,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior activation scope')
    need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==FREEZE_TREE and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'exact official source freeze')
    for ref in (ACT,FREEZE):git(repo,'merge-base','--is-ancestor',ref,parent)
    for p in PROD:need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged formal product '+p)
    need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal drift')
    raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact previous workflow bytes');text=raw.decode();pins={}
    block=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S)[1]
    for line in block.splitlines():
        m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
    need(len(pins)==26,'exact prior input inventory');pins[OLD]=OLD_SHA
    for p,h in PINS.items():need(p not in pins or pins[p]==h,'pin collision');need(sha(blob(repo,parent,p))==h,'exact pose source '+p);pins[p]=h
    need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={p for p in PINS if p.startswith(SOURCE+'/')},'exact pose source inventory')
    rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
    need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact outer inventory')
    for n in FILES:p=DIR+'/'+n;pins[p]=sha(blob(repo,parent,p))
    need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
    refs=re.findall(r'HEAD~\d+\)" = "([a-f0-9]{40})"',text);need(len(refs)==7 and len(set(refs))==7,'exact prior ancestor inventory');refs.extend((ACT,FREEZE))
    chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
    for r in refs:
        need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
    text=once(text,previous,parent,3);text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE,2)
    text=once(text,'name: D09 Duo simulator-only hardened reallocation capability (not a product pass)','name: D09 native Duo closed opened closed pose and panel mapping (diagnostic only)')
    text=once(text,'timeout-minutes: 25','timeout-minutes: 40')
    text=once(text,'Read-only diagnostic and encrypt fail receipt','Native pose mapping diagnostic and encrypt fail receipt')
    text=text.replace('cap-hardened-reallocate-transfer-','duo-pose-mapping-transfer-').replace('cap-hardened-reallocate.XXXXXXXX','duo-pose-mapping.XXXXXXXX')
    text=once(text,'name: d09-duo-devicectl-capability-hardened-reallocate-','name: d09-duo-native-pose-mapping-preflight-')
    start=text.index('          test "$(git rev-parse --verify HEAD~');end=text.index('          test "$(git rev-parse e0afca',start)
    guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
    guards+=f'          test "$(git rev-parse {ACT}^{{tree}})" = {TREE}\n          test "$(git rev-parse {FREEZE}^{{tree}})" = {FREEZE_TREE}\n          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
    guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
    text=text[:start]+guards+text[end:]
    text=once(text,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
    start=text.index('          python3 -I -B -m unittest discover -s ci/duo-devicectl-cap-probe-draft');end=text.index('          export DEVELOPER_DIR=',start)
    text=text[:start]+f'''          phase=POSE_SOURCE
          python3 -I -B {SOURCE}/run.py check 3>&-
          python3 -B {SOURCE}/test_run.py "$PWD" -q 3>&-
          test -z "$(git status --short --untracked-files=all)"
          printf 'DUO_POSE_MAPPING_SOURCE_ONLY_OK\\n' >&3
'''+text[end:]
    start=text.index('          phase=CAPABILITY_STAGE0\n');end=text.index('          # No successful product receipt is possible.',start)
    text=text[:start]+f'''          phase=POSE_MAPPING
          host_rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 \\
            python3 -I -B - 3>&- <<'POSE_TOOLCHAIN' || host_rc=$?
          import subprocess as sp,sys
          sp.run([sys.executable,'-I','-B','-c','import sys;sys.path.insert(0,"ci");import compile_inner_ticks as c;c.xcode();c.generator_fetch();c.generator_install()'],timeout=180,check=True)
          POSE_TOOLCHAIN
          if [[ "$host_rc" = 0 ]]; then
            env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 \\
              python3 -I -B {SOURCE}/run.py run 3>&- || host_rc=$?
          fi
'''+text[end:]
    text=once(text,'"kind":"duo-devicectl-capability-readonly"','"kind":"duo-native-pose-mapping-preflight-v1"')
    text=once(text,'"stage":"host-interrupted","deviceScope":"fresh-disposable-simulator-only"','"stage":"host-or-toolchain-interrupted","mappingObserved":False,"deviceCreated":None,"productEvidence":False,"deviceScope":"fresh-disposable-simulator-only"')
    text=once(text,'Stage-0 host diagnostics missing; cleanup unconfirmed.','Pose mapping host diagnostics missing; cleanup unconfirmed.')
    text=once(text,'CAPABILITY_STAGE0_BLOCKED_NOT_PRODUCT_PASS','DUO_POSE_MAPPING_DIAGNOSTIC_NOT_PRODUCT_PASS')
    need(text.count(SOURCE+'/run.py run 3>&-')==1 and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'host_hardened.py 3>&-' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text,'native diagnostic-only route')
    return text,pins,counts
def verify(repo,parent,head):
    need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact child scope/bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POSE_MAPPING_SCOPE_ONLY_OK')
    else:sys.stdout.write(render(a.repo,a.parent)[0])
