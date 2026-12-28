"""Dormant E06 exact standalone retained-host outer; no dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
import run as r
DIR=r.DIR;FILES=('README.md','run.py','generate.py','test_run.py','test_wiring.py')
OLD='.github/workflows/duo-e06-e01-combined-apple-host-v1.yml';ACT='73984dbb402becaf523ff985652e9143aceeb116';ACT_TREE='e5514fe142f1305af07a8b84dc9686868b4b9f1e';OLD_SHA='5db13898bf078168b9f79cc5c153d541654b0f6a4622bd00c25dce62c4cd44ba'
OWNER='.github/workflows/duo-docx-xctest-searchpath-v1.yml';OWNER_REF='b88a75205f0b3428f4be8b347888adf50d58574e';OWNER_TREE='290c43575326e13567dfbc7e2cedb44049a98638';OWNER_SHA='107c975948973369ec7239dbffe4712ad05d4de381bfe3e5f9eaa6a8ecb2737c'
NEW='.github/workflows/duo-e06-e01-retained-apple-host-v2.yml';MESSAGE='Verify exact E06 E01 standalone retained Apple host [duo-e06-e01-retained-apple-host-v2]'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml');DEPTH=1024
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,n):return git(repo,'ls-tree','-z',ref,'--',n)
def blob(repo,ref,n):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(n.encode())+rb'\0',row(repo,ref,n)),'exact tracked pin');return git(repo,'show',ref+':'+n)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and not row(repo,parent,NEW),'exact parent/new path')
 owner_ref=git(repo,'rev-parse',OWNER_REF).decode().strip()
 for ref,tree in ((ACT,ACT_TREE),(owner_ref,OWNER_TREE),(r.FREEZE,r.TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact historical tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 old=blob(repo,ACT,OLD);owner=blob(repo,owner_ref,OWNER)
 need(sha(old)==OLD_SHA and blob(repo,parent,OLD)==old and sha(owner)==OWNER_SHA and blob(repo,parent,OWNER)==owner,'exact actual workflow templates')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PROD),'unchanged formal app scope')
 text=old.decode();pins={}
 for h,n in re.findall(r'^          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)$',text,re.M):
  need(n not in pins and sha(blob(repo,ACT,n))==sha(blob(repo,parent,n))==h,'exact prior input');pins[n]=h
 need(len(pins)==185,'exact earlier185 source pins')
 for n,h in ((OLD,OLD_SHA),(OWNER,OWNER_SHA),(r.OWNER,r.OWNER_SHA),(r.SDK_GATE,r.SDK_SHA)):
  need(pins.get(n,h)==h and sha(blob(repo,parent,n))==h,'exact additional owner gate');pins[n]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for n in FILES:
  name=DIR+'/'+n;b=blob(repo,parent,name);need((repo/name).resolve()==repo/name and (repo/name).read_bytes()==b,'exact own source');pins[name]=sha(b)
 counts={k:int(v) for k,v in re.findall(r'^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',text,re.M)}
 trees=dict(re.findall(r'^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',text,re.M))
 for ref,n in counts.items():need(int(git(repo,'rev-list','--count',ref+'..'+ACT))==n,'exact prior count')
 trees.update({ACT:ACT_TREE,owner_ref:OWNER_TREE,r.FREEZE:r.TREE})
 for ref,t in trees.items():need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact freeze')
 for ref in sorted(set(counts)|set(trees)):
  git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1
 need(len(pins)==194 and len(counts)==36,'exact194 pins/36 ancestry')
 need(max(counts.values())>=512 and max(counts.values())+8<DEPTH,'strict bounded depth')
 # Exact original stop_direct source from actual no-sign template. Do not
 # execute external code or use group cleanup. Raw output remains discarded.
 a=owner.decode();begin=a.index('          def stop_direct(p):');end=a.index('          p=sp.Popen(',begin)
 stopper=a[begin:end];need('os.waitid' in stopper and 'p.kill()' in stopper and 'killpg' not in stopper and 'p.wait(timeout=5)' in stopper,'exact direct-child authority')
 # One bounded runner used for outer fetch, checkout and pin admission.
 head=f"""name: Exact E06 E01 retained standalone Apple host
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
      success() && !cancelled() && github.repository == 'jinzhx2026/duo-reader' && github.event.repository.private == false &&
      github.ref == 'refs/heads/codex/shelf-atlas-273' && github.run_attempt == '1' &&
      github.event.before == '{parent}' && github.event.head_commit.message == '{MESSAGE}'
    runs-on: xcode-27
    timeout-minutes: 35
    steps:
      - name: Exact standalone host only; no App, signing or upload
        shell: bash
        run: |
          set +x
          set -euo pipefail
          start="$(python3 -B -c 'import time; print(time.monotonic())')"
          umask 077
          exec 3>&1
          exec >/dev/null 2>&1
          phase=INPUTS
          trap 'printf "E06 RETAINED OUTER %s BLOCKED; SCRATCH RETAINED\\n" "$phase" >&3' ERR
          test -z "${{RUNNER_DEBUG:-}}"
          [[ "$GITHUB_SHA" =~ ^[a-f0-9]{{40}}$ ]]
          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
          temp="$(mktemp -d "$runner_temp/e06-retained.XXXXXXXX")"
          complete=0
          trap 'if [[ "$complete" == 1 ]]; then printf "E06 RETAINED SYNTHETIC SCRATCH RETAINED\\n" >&3; else printf "E06 RETAINED CLEANUP UNCONFIRMED SCRATCH RETAINED\\n" >&3; fi' EXIT
          mkdir -m 700 "$temp/repo" "$temp/tmp" "$temp/host"
          export TMPDIR="$temp/tmp" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 PYTHONDONTWRITEBYTECODE=1
          unset GH_TOKEN GITHUB_TOKEN ACTIONS_RUNTIME_TOKEN GITHUB_ENV GITHUB_OUTPUT GITHUB_STEP_SUMMARY
          cd "$temp/repo"
          cat > "$temp/outer.py" <<'PY_OUTER'
          import os,subprocess as sp,sys,time
""" + stopper + f"""          caps={dict((i,r.PLAN[i]) for i in (*range(4),len(r.PLAN)-1))!r}
          reserves={dict((i,r.budget(i)) for i in (*range(4),len(r.PLAN)-1))!r}
          start=float(sys.argv[1]);i=int(sys.argv[2]);now=time.monotonic()
          if i not in caps or not 0<start<=now or start+{r.WHOLE}-now<reserves[i]:raise SystemExit(1)
          p=sp.Popen(sys.argv[3:],stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
          try:rc=p.wait(timeout=caps[i][1])
          except sp.TimeoutExpired:stop_direct(p);raise SystemExit(1)
          raise SystemExit(rc)
          PY_OUTER
          python3 -I -B "$temp/outer.py" "$start" 0 git init -q 3>&-
          python3 -I -B "$temp/outer.py" "$start" 1 git -c credential.helper= fetch -q --no-tags --depth=1024 https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA" 3>&-
          python3 -I -B "$temp/outer.py" "$start" 2 git checkout -q --detach FETCH_HEAD 3>&-
          cat > "$temp/guard.sh" <<'GUARD'
          set -euo pipefail
          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
          test "$(git show -s --format=%P HEAD)" = "{parent}"
          test "$(git show -s --format=%B HEAD)" = '{MESSAGE}'
          test "$(git diff --no-renames --name-status HEAD^ HEAD)" = "$(printf 'A\\t%s' {NEW})"
          test "$(git ls-tree HEAD -- {NEW} | cut -d' ' -f1)" = 100644
"""
 guard=''.join(f'          git merge-base --is-ancestor {ref} HEAD\n          test "$(git rev-list --count {ref}..HEAD)" = "{n}"\n' for ref,n in sorted(counts.items()))
 guard+=''.join(f'          test "$(git rev-parse {ref}^{{tree}})" = "{tree}"\n' for ref,tree in sorted(trees.items()))
 guard+=f'          git diff --quiet {FORMAL} HEAD -- DuoReader Config Share DuoReaderUITests project.yml\n'
 for n in ('ci',*PROD):guard+=f'          test "$(git rev-parse HEAD:{n})" = "{git(repo,"rev-parse",parent+":"+n).decode().strip()}"\n'
 guard+="          cat > ../inputs <<'END'\n"+''.join(f'          {h}  {n}\n' for n,h in sorted(pins.items()))+"          END\n          shasum -a 256 -c ../inputs\n"
 guard+=''.join(line+'\n' for line in text.splitlines() if line.startswith('          git ls-tree -r HEAD -- ') or line.startswith('          test -z "$(find '))
 guard+=f'          test -z "$(find {DIR} -type l -print)"\n'
 tail=f"""          GUARD
          python3 -I -B "$temp/outer.py" "$start" 3 bash "$temp/guard.sh" 3>&-
          printf 'E06 RETAINED INPUTS OK\\n' >&3
          phase=APPLE_HOST
          test "$GITHUB_ACTIONS" = true && test "$RUNNER_ENVIRONMENT" = github-hosted
          runner_account=$(/usr/bin/id -un)
          [[ "$runner_account" =~ ^[A-Za-z_][A-Za-z0-9_.-]{{0,63}}$ ]]
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp/tmp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" GITHUB_ACTIONS="$GITHUB_ACTIONS" RUNNER_ENVIRONMENT="$RUNNER_ENVIRONMENT" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 PYTHONDONTWRITEBYTECODE=1 python3 -I -B {DIR}/run.py host --ref "$GITHUB_SHA" --work "$temp/host" --start "$start" >&3 2>/dev/null
          phase=FINAL_STATUS
          python3 -I -B "$temp/outer.py" "$start" {len(r.PLAN)-1} bash -c 'set -euo pipefail; status="$(git status --short --untracked-files=all)"; test -z "$status"' 3>&-
          complete=1
          printf 'E06_E01_RETAINED_APPLE_HOST_ONLY_OK\\n' >&3
"""
 result=head+guard+tail;need('rm -rf' not in result and 'actions/upload' not in result and 'workflow_dispatch' not in result and 'secrets.' not in result,'retained standalone outer');return result,pins,counts
def verify(repo,parent,head):
 raw,_,_=render(repo,parent);need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==raw.encode(),'exact child bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('E06 RETAINED WORKFLOW SOURCE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
