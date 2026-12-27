"""Exact previous unallocated hardened Duo stage0 rebind. No device operation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='41a793733b3e2ac2df0c594f34f345437ba3614c';TREE='fb4db179c724ccd17c12d5ce4ae1db8d6cbfcd44';PREV='b13b3a780085dbd34698b280a2898691c86d5de5'
OLD='.github/workflows/duo-devicectl-capability-hardened-d09.yml';OLD_SHA='ae4c1e99fd1371ab2a666ad18999ea5c0b6c648f4baa8a95237970f5411a6c87'
OLD_MESSAGE='Discover exact fresh Duo simulator CoreDevice capability with strict identity [duo-devicectl-capability-hardened]'
NEW='.github/workflows/duo-devicectl-capability-hardened-reallocate-d09.yml';MESSAGE='Discover exact unallocated Duo simulator CoreDevice capability with fresh strict identity [duo-devicectl-capability-hardened-reallocate]'
DIR='ci/duo-devicectl-cap-hardened-reallocate-draft';FILES=('README.md','generate.py','test_generate.py')
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DRAFTS=('ci/duo-devicectl-cap-workflow-draft','ci/duo-devicectl-cap-probe-draft','ci/duo-devicectl-cap-rebind-draft','ci/exact-uuid-cleanup-v2-draft','ci/duo-devicectl-cap-hardened-draft')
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
    need(not row(repo,parent,NEW) and not row(repo,parent,'.github/workflows/duo-devicectl-capability-fresh-d09.yml'),'no alternate or existing successor')
    need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==TREE and git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior unallocated activation')
    need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior activation scope')
    git(repo,'merge-base','--is-ancestor',ACT,parent)
    need(not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'prior workflow drift/retry')
    for p in (*PROD,*DRAFTS):need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged source tree '+p)
    need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal drift')
    raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact prior workflow bytes');text=raw.decode();pins={}
    block=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S)[1]
    for line in block.splitlines():
        m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
    need(len(pins)==22,'exact prior input inventory');pins[OLD]=OLD_SHA
    rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
    need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact successor inventory')
    for n in FILES:
        p=DIR+'/'+n;pins[p]=sha(blob(repo,parent,p))
    need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
    refs=re.findall(r'HEAD~\d+\)" = "([a-f0-9]{40})"',text);need(len(refs)==6 and len(set(refs))==6,'exact prior ancestor inventory');refs.append(ACT)
    chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
    for r in refs:
        need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
    text=once(text,PREV,parent,3);text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE)
    text=once(text,'name: D09 Duo fresh simulator-only hardened read-only capability (not a product pass)','name: D09 Duo simulator-only hardened reallocation capability (not a product pass)')
    text=once(text,"      github.repository ==","      success() && !cancelled() && github.repository ==")
    text=once(text,'          export GIT_TERMINAL_PROMPT=0','          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1')
    text=once(text,'          test -z "${RUNNER_DEBUG:-}"','          test -z "${RUNNER_DEBUG:-}"\n          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]\n          [[ "$GITHUB_SHA" =~ ^[a-f0-9]{40}$ ]]')
    text=text.replace('cap-hardened-transfer','cap-hardened-reallocate-transfer-$GITHUB_RUN_ID').replace('cap-hardened.XXXXXXXX','cap-hardened-reallocate.XXXXXXXX')
    text=once(text,'${{ runner.temp }}/cap-hardened-reallocate-transfer-$GITHUB_RUN_ID/object.age','${{ runner.temp }}/cap-hardened-reallocate-transfer-${{ github.run_id }}/object.age')
    text=once(text,'name: d09-duo-devicectl-capability-hardened-','name: d09-duo-devicectl-capability-hardened-reallocate-')
    anchor='          test "$(git rev-parse --verify HEAD~';start=text.index(anchor);end=text.index('          test "$(git rev-parse e0afca',start)
    guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
    guards+=f'          test "$(git rev-parse {ACT}^{{tree}})" = {TREE}\n          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
    guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
    text=text[:start]+guards+text[end:]
    text=once(text,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
    text=once(text,'      - name: Transfer one diagnostic ciphertext\n        uses:', '      - name: Transfer one diagnostic ciphertext\n        id: transfer_ciphertext\n        if: ${{ success() && !cancelled() }}\n        timeout-minutes: 3\n        uses:')
    text=once(text,'      - name: Preserve intentionally blocked diagnostic outcome\n        shell: bash\n        run: exit 1', '''      - name: Validate actual transfer and preserve intentionally blocked diagnostic outcome
        if: ${{ !cancelled() }}
        timeout-minutes: 1
        env:
          TRANSFER_OUTCOME: ${{ steps.transfer_ciphertext.outcome }}
          TRANSFER_ID: ${{ steps.transfer_ciphertext.outputs['artifact-id'] }}
          TRANSFER_DIGEST: ${{ steps.transfer_ciphertext.outputs['artifact-digest'] }}
        shell: bash
        run: |
          set +x
          set -euo pipefail
          exec >/dev/null 2>&1
          test "$TRANSFER_OUTCOME" = success
          [[ "$TRANSFER_ID" =~ ^[1-9][0-9]*$ ]]
          [[ "$TRANSFER_DIGEST" =~ ^[a-f0-9]{64}$ ]]
          exit 1
      - name: Remove only this diagnostic transfer
        if: ${{ always() && !cancelled() }}
        timeout-minutes: 1
        shell: bash
        run: |
          set +x
          set -euo pipefail
          exec >/dev/null 2>&1
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]
          transfer="$RUNNER_TEMP/cap-hardened-reallocate-transfer-$GITHUB_RUN_ID"
          test ! -L "$transfer"
          if [[ -d "$transfer" ]]; then rm -f -- "$transfer/object.age"; rmdir -- "$transfer"; fi''')
    need(text.count('ci/duo-devicectl-cap-hardened-draft/host_hardened.py 3>&-')==1 and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'xcodebuild' not in text and 'workflow_dispatch' not in text,'read-only fail-only route')
    return text,pins,counts
def verify(repo,parent,head):
    need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact child scope/bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_STAGE0_REALLOCATION_SCOPE_ONLY_OK')
    else:sys.stdout.write(render(a.repo,a.parent)[0])
