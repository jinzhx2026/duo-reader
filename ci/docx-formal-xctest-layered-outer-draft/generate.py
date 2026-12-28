"""Unique dormant standalone DOCX diagnostic outer. No activation or native work."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/docx-formal-xctest-layered-outer-draft';SOURCE='ci/docx-formal-xctest-layered-draft'
FREEZE='ce805f46507af6646e6ccf76524ef0eacd1245c8';TREE='214959e01b66c657033c5d0c12595de051e2bf40';FOLDER_TREE='58e9d4fb9a9e0d11d524df50490acaaf818fe9a3'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';ACT='fd7b53177203bb41444d5c0438a93a1f247d69e1'
OLD='.github/workflows/duo-docx-formal-sdk-typecheck-v5.yml';OLD_SHA='34d5bd6a91fdba6c5e9c9bed201edc35c76adbaeac0413a11bb07d961592daf4'
NEW='.github/workflows/duo-docx-formal-xctest-layered-v1.yml';MESSAGE='Diagnose exact standalone DOCX XCTest admission layers [duo-docx-formal-xctest-layered-v1]'
STATIC='DOCX LAYERED EXACT SOURCE AND OFFLINE TESTS VERIFIED';SDK='DOCX LAYERED EXACT SDK ADMITTED';DEPTH=1024
PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
REFS={
 BASE:'bee549ee1df1ceaa7c6ca7d27088e8b2815ab907',
 ACT:'ae56f5cce273b97fe30d1e663f2ca442ace526a7',
 '35067e60c03c5f4ccfb4131a9ea16894f969ff87':'3997e47f720e9f00a0cc63e7f7efc4409f8d0599',
 'acb5fff4ac4aec6ff55da442046690c7e52bf599':'e9da0a5b822f50a66760c8b003569006af2b56e8',
 '8fe7590adc0fdedff1262916dce9e0383658c656':'6347e90362c23739736b94400430a459b7a144ba',
 '4aa692301e70d4169c569963324a4852dd2e34fd':'95c464d567cd9917415ed23f172c9fe2fd125be4',
 '9fa185f46f262776da22faec6cbe62d9a0375069':'c43b62f38400ceef5674100239debd16bee65011',
 '4f61b74c1a2007704b92fcc0c60e0e29fc97619a':'2a32ec7392d53eedaabf1041d0f5aa0e8e380ff5',
 FREEZE:TREE,
}
PINS={
 SOURCE+'/README.md':'89bfd7fff8b9771700ceef7713131e29bbc1e02bed4520f3eddf870b587f7dee',
 SOURCE+'/probe.py':'6e70e8aab337ac113bbb1d59ba1bd600f16f5a04e3362d3f6971259140f4e063',
 SOURCE+'/test_probe.py':'056c279e71fbe456c1dfc6a68da44c85a7c4321f3a31a83a75cf7eeebec90a44',
 OLD:OLD_SHA,
 'ci/docx-formal-baseline-verification-draft/hosted_scope.py':'5c3ab7f5f2bb8bec8bc41b70a9281c61541562c96f8a1e65b67b71c6e1e40c73',
 '.github/workflows/duo-docx-anchor-joint-restore-d09.yml':'28b0dfdf472a04954ced300f52ad132740ad60cba4f411d2970b50c819e8fc92',
 'ci/duo-pose-afterboot-retry-draft/run.py':'9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b',
 'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',
}
FILES=('README.md','generate.py','test_generate.py','execute.py')
OWN={'README.md': '09c0d37edec5b9a8425c490e428c8a121ee061d0754021f6d7ad909b81fdae39', 'test_generate.py': '8ad430dc3048a5406d0f09cbb8b7acd369cbe396ac9e0b1656253eb5658e881e', 'execute.py': '67494cbdb955bb5986e6092f75c6570084ed0f62c69bcea5f7af1dc531536dd8'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,stderr=sp.DEVNULL)
def row(repo,ref,path):return git(repo,'ls-tree',ref,'--',path).decode().strip()
def blob(repo,ref,path):
 need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(path),row(repo,ref,path)),'exact regular source path')
 return git(repo,'show',ref+':'+path)
def prior(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'old workflow unchanged and unique successor')
 need(not git(repo,'diff','--name-status',BASE,parent,'--',*PROD),'exact formal product')
 need(row(repo,parent,SOURCE)=='040000 tree '+FOLDER_TREE+'\t'+SOURCE and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'exact layered source folder')
 counts={}
 for ref,tree in REFS.items():
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact prior actual/source tree')
  git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1
 need(max(counts.values())+8<DEPTH and max(counts.values())>512,'exact natural bounded reserve')
 pins=dict(PINS)
 for path,h in pins.items():
  need(sha(blob(repo,parent,path))==h,'exact pinned input')
 need(sha(blob(repo,ACT,OLD))==OLD_SHA,'exact old actual owner workflow')
 return counts,pins
def inputs(repo,parent):
 counts,pins=prior(repo,parent);own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact dormant outer inventory')
 for path in own:
  h=sha(blob(repo,parent,path));name=Path(path).name
  need(name=='generate.py' or h==OWN[name],'exact own outer source pin');pins[path]=h
 need(len(pins)==12 and len(counts)==9,'exact scope')
 return counts,pins,git(repo,'rev-parse',parent+':ci').decode().strip()
def render(repo,parent):
 counts,pins,ci=inputs(repo,parent)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in REFS.items())
 checks=''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))
 return f"""name: Exact standalone DOCX XCTest layered admission V1
'on':
  push:
    branches: [codex/shelf-atlas-273]
    paths: [{NEW}]
permissions: {{}}
concurrency:
  group: duo-f04-independent-host-273
  cancel-in-progress: false
jobs:
  verify:
    if: >-
      github.repository == 'jinzhx2026/duo-reader' &&
      github.event.repository.private == false &&
      github.ref == 'refs/heads/codex/shelf-atlas-273' &&
      github.run_attempt == '1' &&
      github.event.before == '{parent}' &&
      github.event.head_commit.message == '{MESSAGE}'
    runs-on: xcode-27
    timeout-minutes: 12
    steps:
      - name: Exact no-sign no-upload standalone source and five diagnostic layers
        shell: bash
        run: |
          set -euo pipefail
          exec 3>&1
          exec >/dev/null 2>&1
          umask 077
          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 PYTHONDONTWRITEBYTECODE=1
          phase=SOURCE
          trap 'printf "DOCX LAYERED %s BLOCKED\\n" "$phase" >&3' ERR
          test -z "${{RUNNER_DEBUG:-}}"
          runner_temp="$(cd "${{RUNNER_TEMP:?}}" && pwd -P)"
          work="$(mktemp -d "$runner_temp/docx-xctest-layered.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$work"' EXIT
          mkdir "$work/repo" "$work/tmp"
          export TMPDIR="$work/tmp"
          cd "$work/repo"
          git init -q
          python3 -I -B - "$GITHUB_SHA" <<'FETCH'
          import os,signal,subprocess as sp,sys
          p=sp.Popen(['git','-c','credential.helper=','fetch','-q','--no-tags','--depth=1024','https://github.com/jinzhx2026/duo-reader.git',sys.argv[1]],stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
          try: r=p.wait(timeout=90)
          except sp.TimeoutExpired:
              os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=5);raise SystemExit(1)
          raise SystemExit(r)
          FETCH
          git -c advice.detachedHead=false checkout -q --detach FETCH_HEAD
          test "$(git rev-parse --is-shallow-repository)" = true
          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
          test "$(git show -s --format=%P HEAD)" = "{parent}"
          test "$(git show -s --format=%B HEAD)" = '{MESSAGE}'
          test "$(git diff --no-renames --name-status HEAD^ HEAD)" = "$(printf 'A\\t%s' '{NEW}')"
          test "$(git ls-tree HEAD -- {NEW} | cut -d' ' -f1)" = 100644
          git diff --quiet {BASE} HEAD -- {' '.join(PROD)}
          test "$(git rev-parse HEAD:ci)" = "{ci}"
{guards.rstrip()}
          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})
          cat > "$work/inputs" <<'PINS'
{checks.rstrip()}
          PINS
          shasum -a 256 -c "$work/inputs"
          python3 -I -B {DIR}/execute.py --source "$PWD" >&3
          test -z "$(git status --porcelain --untracked-files=all)"
          phase=LAYERS
          python3 -I -B {DIR}/execute.py --layers "$PWD" >&3
"""
def verify(repo,parent,head):
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct successor')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent).encode(),'exact single workflow addition')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DOCX LAYERED OUTER SCOPE OK')
 else:sys.stdout.write(render(a.repo,a.parent))
