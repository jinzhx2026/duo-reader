"""Dormant one-time exact-parent A03 phone-only native acceptance workflow."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ANCHOR='96cd86de0b09408a15f39cc58a1f9bdc3528285d'
ANCHOR_TREE='a7a9bc75659eb3e775ee22b90227d1ae98cc05c8'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
TEMPLATE_BASE='faa576d4cabbb383374537def9d80f13fcb839b8'
TEMPLATE='.github/workflows/duo-txt-combined-d09.yml'
TEMPLATE_SHA='ebf230ef4adea7ff1fcf182aaf6bb7e5ba6084914c5d6d66200253f87c9392b9'
HOST_TEST_BASE='816e5a55be785d58fbbc37e69ed9b46c3b039bc6'
RECEIPT_TEST_BASE='e3f0872bf09d988410641219b8a4d01973b7eb23'
ANCESTORS=(FORMAL,TEMPLATE_BASE,HOST_TEST_BASE,RECEIPT_TEST_BASE,ANCHOR)
PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
SUPPORT=('ci/a03-geometry-native-draft','ci/a03-geometry-host-draft','ci/a03-geometry-receipt-draft','ci/reader-tools-draft','ci/reader-tools-rtl-followup','ci/exact-uuid-cleanup-v2-draft','ci/record_phone_layout.py','ci/record_shelf76.py','ci/record_duo.py','ci/phone_decode.swift','ci/start-ab/ab.py','ci/d09/d09.py','ci/d09_original_gate.py','ci/original_sample_table.py','ci/test_d09_original_gate.py','ci/compile_inner_ticks.py','ci/receipt/verify.py')
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
WORKFLOW='.github/workflows/duo-a03-geometry-phone-native.yml'
TITLE='A03 actual RTL asymmetric phone toolbar geometry and continuous reader'
MESSAGE='Verify actual A03 unscaled RTL asymmetric phone toolbar geometry [duo-a03-geometry-phone-native]'
DEPTHS=(128,256);RESERVE=8

def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*args):return sp.check_output(['git','-C',str(repo),*args],timeout=60)
def exact(x):need(isinstance(x,str) and re.fullmatch('[0-9a-f]{40}',x),'exact full SHA required')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def replace(s,a,b):
    need(s.count(a)==1,'exact template drift '+a[:50]);return s.replace(a,b,1)
def entries(repo,ref):
    return sorted(git(repo,'ls-tree',ref,'--',*(PRODUCT+SUPPORT)).decode().splitlines(),key=lambda x:x.split('\t')[1])
def pins(repo,parent):
    rows=[]
    for line in git(repo,'ls-tree','-r',parent,'--',*SUPPORT).decode().splitlines():
        meta,path=line.split('\t');need(meta.startswith(('100644 blob ','100755 blob ')) and re.fullmatch('[A-Za-z0-9_./-]+',path),'unsafe support path/mode')
        rows.append(sha(git(repo,'show',parent+':'+path))+'  '+path)
    return rows

def validate(repo,parent):
    exact(parent);need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete generator ancestry required')
    need(git(repo,'rev-parse',ANCHOR+'^{tree}').decode().strip()==ANCHOR_TREE,'reviewed anchor tree mismatch')
    distances=[]
    for ancestor in ANCESTORS:
        git(repo,'merge-base','--is-ancestor',ancestor,parent);distances.append(int(git(repo,'rev-list','--count',ancestor+'..'+parent)))
    depth=next((d for d in DEPTHS if max(distances)+2+RESERVE<=d),None);need(depth is not None,'reviewed bounded ancestry exceeded')
    old=entries(repo,ANCHOR);new=entries(repo,parent)
    need(len(old)==len(PRODUCT+SUPPORT) and old==new,'reviewed support or product tree drift')
    need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'formal product drift')
    need(not git(repo,'ls-tree',parent,'--',WORKFLOW),'one-time A03 phone workflow exists')
    return depth

def render(repo,parent):
    depth=validate(repo,parent);raw=git(repo,'show',TEMPLATE_BASE+':'+TEMPLATE);need(sha(raw)==TEMPLATE_SHA,'reviewed workflow template drift');t=raw.decode()
    need(t.count(RECIPIENT)==1,'recipient drift')
    t=replace(t,'name: D09 integrated TXT local Files import and reader on iPhone 17','name: '+TITLE)
    t=t.replace(TEMPLATE,WORKFLOW);t=t.replace('7977e5f2c79fb308e3e6f9e84f1b0f2767e7f4b0',parent)
    t=replace(t,'Retry integrated TXT after unassigned free Mac [duo-txt-combined-retry]',MESSAGE)
    t=replace(t,'--depth=64','--depth='+str(depth));t=t.replace('d09-transfer','a03-geo-transfer').replace('d09-failed','a03-geo-failed').replace('$RUNNER_TEMP/d09.','$RUNNER_TEMP/a03-geo.')
    t=replace(t,'name: d09-txt-${{ github.run_id }}','name: a03-geo-phone-${{ github.run_id }}')
    begin='          cat > ../inputs <<\'END\'\n';end='          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n'
    need(t.count(begin)==t.count(end)==1,'template input/candidate phase drift');before,tail=t.split(begin,1);_,after=tail.split(end,1)
    lines=[
      'test "$(git diff --no-renames --name-status "$base" HEAD --)" = "$(printf \'%s\\t%s\' A '+WORKFLOW+')"',
      'test "$(git ls-tree HEAD -- '+WORKFLOW+' | cut -d\' \' -f1)" = 100644',
      'for ancestor in '+' '.join(ANCESTORS)+'; do',
      '  git cat-file -e "$ancestor^{commit}"','  git merge-base --is-ancestor "$ancestor" HEAD',
      '  distance=$(git rev-list --count "$ancestor..HEAD")','  [[ "$distance" =~ ^[0-9]+$ ]]','  test "$distance" -le '+str(depth-1-RESERVE),'done',
      'test "$(git rev-parse '+ANCHOR+'^{tree})" = '+ANCHOR_TREE,
      'git diff --quiet '+FORMAL+' HEAD -- '+' '.join(PRODUCT),
      "cat > ../trees <<'TREE_PINS'",*entries(repo,parent),'TREE_PINS',
      'git ls-tree HEAD -- '+' '.join(PRODUCT+SUPPORT)+' | LC_ALL=C sort -k4,4 | cmp - ../trees',
      "cat > ../inputs <<'INPUTS'",*pins(repo,parent),'INPUTS','shasum -a 256 -c ../inputs',
      'test -z "$(find '+' '.join(SUPPORT)+' -type l -print)"',
      'DUO_READER_REPO="$PWD" python3 -I -B ci/reader-tools-draft/test_geometry.py -q 3>&-',
      'DUO_READER_REPO="$PWD" python3 -I -B ci/reader-tools-rtl-followup/test_geometry.py -q 3>&-',
      'DUO_READER_REPO="$PWD" python3 -I -B ci/a03-geometry-native-draft/test_draft.py -q 3>&-',
      'python3 -I -B ci/a03-geometry-host-draft/test_capture.py . -q 3>&-',
      'python3 -I -B ci/a03-geometry-receipt-draft/test_receipt.py . -q 3>&-',
      'python3 -I -B -m unittest discover -s ci/exact-uuid-cleanup-v2-draft -q 3>&-',
      'python3 -I -B -m unittest discover -s ci -p test_d09_original_gate.py -q 3>&-',
      "printf 'A03_REGRESSIONS OK\\n' >&3",'phase=CANDIDATE',
      'test -z "$(git status --short --untracked-files=all)"',
      "printf 'CANDIDATE OK\\n' >&3",
    ]
    t=before+''.join('          '+x+'\n' for x in lines)+end+after
    t=replace(t,end,end+'          if [[ ! -d "$DEVELOPER_DIR" ]]; then\n            export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer\n          fi\n')
    start='          phase=NATIVE\n';stop='          if [[ "$result" == fail ]]; then touch "$RUNNER_TEMP/a03-geo-failed"; fi\n'
    need(t.count(start)==t.count(stop)==1,'native/seal template drift');left,tail=t.split(start,1);_,right=tail.split(stop,1)
    block=[
      'phase=NATIVE','result=pass',
      'runner_account=$(/usr/bin/id -un)','[[ "$runner_account" =~ ^[A-Za-z_][A-Za-z0-9_.-]{0,63}$ ]]',
      'env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" \\',
      '  LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" DEVELOPER_DIR="$DEVELOPER_DIR" \\',
      '  GIT_TERMINAL_PROMPT=0 bash ci/a03-geometry-host-draft/run.sh phone 3>&- || result=fail',
      "printf 'A03_NATIVE_OUTCOME %s\\n' \"$result\" >&3",
      'phase=SEAL',
      # Host exit 0 already required strict cleanup and original gate; pass
      # binder independently replays actual sample and identity before sealing.
      'env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" \\',
      '  GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA" \\',
      '  bash ci/a03-geometry-receipt-draft/seal.sh phone "$result" "$temp/age/age" "$RUNNER_TEMP/a03-geo-transfer" 3>&-',
      'test -s "$RUNNER_TEMP/a03-geo-transfer/object.age"',
    ]
    t=left+start+''.join('          '+x+'\n' for x in block[1:])+stop+right
    need('duo-d09-root-273' in t and 'cancel-in-progress: false' in t and 'workflow_dispatch' not in t and 'secrets.' not in t,'workflow scope invariant')
    need(t.count('actions/upload-artifact@')==1 and t.count('ci/a03-geometry-host-draft/run.sh phone')==1 and t.count('ci/a03-geometry-receipt-draft/seal.sh phone')==1 and 'ci/d09/seal.py' not in t and 'run.sh fold' not in t,'native/receipt route invariant')
    return t

def verify(repo,parent,head):
    exact(head);expected=render(repo,parent).encode()
    need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent,'wrong direct parent')
    need(git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'wrong exact trigger')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+WORKFLOW,'wrong activation scope')
    need(git(repo,'ls-tree',head,'--',WORKFLOW).startswith(b'100644 blob '),'wrong activation mode')
    need(git(repo,'show',head+':'+WORKFLOW)==expected,'wrong workflow bytes')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--repo',type=Path,required=True);a.add_argument('--parent',required=True);a.add_argument('--verify-head');args=a.parse_args()
    if args.verify_head:verify(args.repo,args.parent,args.verify_head);print('A03_PHONE_WORKFLOW_SCOPE_ONLY_OK')
    else:sys.stdout.write(render(args.repo,args.parent))
