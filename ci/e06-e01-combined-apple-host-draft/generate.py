"""Dormant exact E06 Apple host revalidation outer; source-only."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/e06-e01-combined-apple-host-draft';FILES=('README.md','run.py','generate.py','test_wiring.py')
ACT='7e385bf5368e89d05e8c1f7f1c703a4718aae431';TREE='9ee4ea9ce588530bf58c1fa3a6fcab74788fd36d';PARENT='1681d9a7f96f2140b8087506990a01962f809b47'
OLD='.github/workflows/duo-e06-chapter-host-dependency-repair-v1.yml';OSHA='23b7332c7c599a2246c3bd7dae8c687c1f102b91170983c7eecd35ae04a0de28';OM='Verify exact E06 chapter host dependency repair only [duo-e06-chapter-host-dependency-repair-v1]'
NEW='.github/workflows/duo-e06-e01-combined-apple-host-v1.yml';MESSAGE='Revalidate exact E06 Apple host with E01 ReadingRecord [duo-e06-e01-combined-apple-host-v1]'
E='ci/e01-imported-note-integrity-draft';E01='33f9bff5b77ac5cd9db761cfde4c9de8b4317582';ETREE='5960506dbd51f582f677b69c308256ce2191443b'
C='ci/e01-f05-selected-composition-draft';COMPOSE='8c8be958b8452c831d737a228fca07caa0ad0273';CTREE='62fca5a22ecc85db3649de76921f64963ace2c0a'
A='ci/f05-e01-combined-host-linux-draft';ADAPTER='b7b57ede349988f9b0122cd10a4d7a61534e2de8';ATREE='0ca48b85d422f84b54dd364ec70131b2341bd604'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','DuoReaderUITests','Config','Share','project.yml')
MARKER='E06_E01_COMBINED_DEPENDENCY_HOST_OK';SOURCE_MARKER='E06_E01_COMBINED_DEPENDENCY_SOURCE_ONLY_OK';DEPTH=1024
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,n):return git(repo,'ls-tree','-z',ref,'--',n)
def blob(repo,ref,n):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(n.encode())+rb'\0',row(repo,ref,n)),'exact regular source '+n);return git(repo,'show',ref+':'+n)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false' and git(repo,'rev-parse',parent).decode().strip()==parent,'exact full parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW) and not git(repo,'diff','--name-only',FORMAL,parent,'--',*PROD),'exact old workflow/formal unchanged')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OM and git(repo,'diff','--no-renames','--name-status',PARENT,ACT).decode().strip()=='A\t'+OLD,'exact actual old activation')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OSHA and raw==blob(repo,parent,OLD),'exact old actual workflow')
 text=raw.decode();pins={}
 for h,n in re.findall(r'^          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)$',text,re.M):
  need(n not in pins and sha(blob(repo,ACT,n))==sha(blob(repo,parent,n))==h,'exact original old input');pins[n]=h
 need(len(pins)==166,'exact old input scope');pins[OLD]=OSHA
 counts={r:int(n) for r,n in re.findall(r'^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',text,re.M)}
 trees=dict(re.findall(r'^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',text,re.M))
 need(len(counts)==29 and len(trees)==9,'exact old ancestry')
 for r,n in counts.items():need(int(git(repo,'rev-list','--count',r+'..'+ACT))==n,'exact old actual ancestor count')
 trees.update({ACT:TREE,E01:ETREE,COMPOSE:CTREE,ADAPTER:ATREE})
 for r in sorted(set(counts)|set(trees)):
  git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 for r,t in trees.items():need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact source ancestry tree')
 need(max(counts.values())+8<DEPTH and max(counts.values())>=512,'exact 1024 history reserve; 512 insufficient')
 for folder,r in ((E,E01),(C,COMPOSE),(A,ADAPTER)):
  need(row(repo,parent,folder)==row(repo,r,folder),'exact frozen source package')
  for n in git(repo,'ls-tree','-r','--name-only',r,'--',folder).decode().splitlines():
   h=sha(blob(repo,r,n));need(n not in pins and sha(blob(repo,parent,n))==h,'exact extra source');pins[n]=h
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact outer scope')
 for n in own:
  b=blob(repo,parent,n);need(n not in pins and (repo/n).read_bytes()==b,'exact own bytes');pins[n]=sha(b)
 need(len(pins)==185,'exact total input scope')
 # New safe minimal outer. Original source/fixture/ZIP/toolchain and compile
 # commands remain in frozen runner; no artifact/age needed for structural host.
 head=f"""name: Exact E06 Apple host with E01 ReadingRecord
'on':
  push:
    branches: [codex/shelf-atlas-273]
    paths: [{NEW}]
permissions: {{}}
concurrency:
  group: duo-d09-root-273
  cancel-in-progress: false
jobs:
  verify:
    if: >-
      success() && !cancelled() && github.repository == 'jinzhx2026/duo-reader' && github.event.repository.private == false &&
      github.ref == 'refs/heads/codex/shelf-atlas-273' && github.run_attempt == '1' &&
      github.event.before == '{parent}' && github.event.head_commit.message == '{MESSAGE}'
    runs-on: xcode-27
    timeout-minutes: 60
    steps:
      - name: Exact E06 combined dependency host only
        shell: bash
        run: |
          set +x
          set -euo pipefail
          umask 077
          exec 3>&1
          exec >/dev/null 2>&1
          phase=INPUTS
          trap 'printf "E06 E01 COMBINED APPLE %s FAIL\\n" "$phase" >&3' ERR
          test -z "${{RUNNER_DEBUG:-}}"
          [[ "$GITHUB_SHA" =~ ^[a-f0-9]{{40}}$ ]]
          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
          temp="$(mktemp -d "$runner_temp/e06-e01-combined.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          cd "$temp"
          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1
          unset GH_TOKEN GITHUB_TOKEN ACTIONS_RUNTIME_TOKEN GITHUB_ENV GITHUB_OUTPUT GITHUB_STEP_SUMMARY
          git init -q repo
          cd repo
          git -c credential.helper= fetch -q --no-tags --depth=1024 https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
          git checkout -q --detach FETCH_HEAD
          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
          base={parent}
          test "$(git show -s --format=%P HEAD)" = "$base"
          test "$(git show -s --format=%B HEAD)" = '{MESSAGE}'
          test "$(git diff --no-renames --name-status "$base" HEAD --)" = "$(printf 'A\\t%s' {NEW})"
          test "$(git ls-tree HEAD -- {NEW} | cut -d' ' -f1)" = 100644
"""
 guard=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n' for r in sorted(counts))
 guard+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in sorted(trees.items()))
 guard+=f'          git diff --quiet {FORMAL} HEAD -- DuoReader DuoReaderUITests Config Share project.yml\n'
 for n in ('ci',*PROD):guard+=f'          test "$(git rev-parse HEAD:{n})" = "{git(repo,"rev-parse",parent+":"+n).decode().strip()}"\n'
 guard+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {n}\n' for n,h in sorted(pins.items()))+"          END\n          shasum -a 256 -c ../inputs\n"
 # All original exact package tree checks retained.
 guard+=''.join(line+'\n' for line in text.splitlines() if line.startswith('          git ls-tree -r HEAD -- ') or line.startswith('          test -z "$(find '))
 guard+=''.join(f'          git ls-tree -r HEAD -- {f} | cmp - <(git ls-tree -r {r} -- {f})\n' for f,r in ((E,E01),(C,COMPOSE),(A,ADAPTER)))
 tail=f"""          test -z "$(find {E} {C} {A} {DIR} -type l -print)"
          mkdir -m 700 "$temp/source-tmp"
          export TMPDIR="$(cd "$temp/source-tmp" && pwd -P)" PYTHONDONTWRITEBYTECODE=1
          python3 -I -B {DIR}/run.py check --ref "$GITHUB_SHA" > ../source.log 2>&1 3>&-
          test "$(grep -xc '{SOURCE_MARKER}' ../source.log)" = 1
          test -z "$(git status --short --untracked-files=all)"
          printf '{SOURCE_MARKER}\\n' >&3
          phase=APPLE_HOST
          runner_account=$(/usr/bin/id -un)
          [[ "$runner_account" =~ ^[A-Za-z_][A-Za-z0-9_.-]{{0,63}}$ ]]
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" \\
            DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 \\
            python3 -I -B {DIR}/run.py host --ref "$GITHUB_SHA" > ../host.log 2>&1 3>&-
          test "$(grep -xc '{MARKER}' ../host.log)" = 1
          test "$(grep -xc 'E06_CHAPTER_SNAPSHOT_PROVENANCE_HOST_OK' ../host.log)" = 1
          for step in E06-fixture-bytes ZIP-source-init ZIP-source-fetch ZIP-source-checkout ZIP-module E06-dependency-repair-compile E06-dependency-repair-fixture; do
            test "$(grep -xc "MODULE $step BEGIN" ../host.log)" = 1
            test "$(grep -xc "MODULE $step OK" ../host.log)" = 1
          done
          printf '{MARKER}\\n' >&3
"""
 result=head+guard+tail
 need('upload-artifact' not in result and 'secrets.' not in result and 'workflow_dispatch' not in result and result.count('/run.py host --ref')==1 and 'timeout-minutes: 60' in result,'exact one bounded Apple host/no upload')
 return result,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head).decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact workflow scope and bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('E06_E01_COMBINED_APPLE_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
