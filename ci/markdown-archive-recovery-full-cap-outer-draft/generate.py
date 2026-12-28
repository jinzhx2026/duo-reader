"""Dormant Markdown full-cap one-child outer renderer; no push/activation."""
import argparse,hashlib,json,re,subprocess as sp
from pathlib import Path
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
ACT='5f11c8ef41703280ec4e2121f30c2f2e902f2b22'
DIAG='62b4d6d0f017d9ba211f3b8ae29c5f0bf5a0a18d'
FREEZE='c64ffbbe36345f2534fddebf84421dc47baaf07f'
TREE='3858783c210b0a9f7f58968def49ce63798d11f4'
DIR='ci/markdown-archive-recovery-full-cap-outer-draft'
RUNNER=DIR+'/runner.py'
RUNNER_SHA='d3558ed2ea07d474dc4df68404663e8643129ba9b02d54117857bf5a8f06530b'
NEW='.github/workflows/duo-markdown-archive-recovery-full-cap-v2.yml'
MESSAGE='Observe exact archived Markdown recovery full-cap Apple fixture [duo-markdown-archive-recovery-full-cap-v2]'
OLD='.github/workflows/duo-markdown-archive-recovery-retained-host-v1.yml'
REFS=(BASE,'f821136ba2e7f30f6ac5dce52825c84aa1ebcd0a','bfe7d7cf56e55063f93ffa8c29438683ed9c0a45','a1eaa8394be1974d2fd556ca9719326d4b69b5a8','387531123fb5da14c8eadab801694f400cf99d34','ddddc33448e902cc2e8522ea24d7356ab1b69f37','c99537ee9ae57e6bf8277a73904bb51b9e42e5bd',ACT,DIAG,FREEZE)
PKGS=((REFS[1],'ci/markdown-archive-recovery-draft'),(REFS[3],'ci/markdown-app-integration-draft'),
      (ACT,'ci/markdown-archive-recovery-retained-host-draft'),(DIAG,'ci/markdown-archive-recovery-retained-diagnostic-draft'),(FREEZE,'ci/markdown-archive-recovery-full-cap-draft'))
PINS={'ci/markdown-archive-recovery-retained-host-draft/execute.py':'6894411af16153fc9616a4294f36bd368eaf586f4eba2acc68230b23e63a4df9',
      'ci/markdown-archive-recovery-retained-diagnostic-draft/derive.py':'a8b9c884a822ef88ab33c2eaa8bc490a87eae4e8cab10228a6eba6cd7548ba63',
      'ci/markdown-archive-recovery-full-cap-draft/derive.py':'afb6fe97538d1a97d84fbe4c1abb9efc0ed0e66df77ce116cc169b41c3ae1de5',
      'ci/markdown-archive-recovery-full-cap-draft/admission.py':'bd0b35144e4bc5b988064bb8d33844604b179d57cdc632b6ababa427896532d9',
      'ci/markdown-archive-recovery-draft/check.py':'e9d34f16593d6eb4cd077702189057aafa92994cf9d73dde7536f5def21095a7',
      'ci/markdown-archive-recovery-draft/MarkdownRecoveryChecks.swift':'012cb73121e47b3ec7dab0beb1f252c9dd8c8dd4bbe8a6a637abef26820b857b',
      'ci/markdown-local-preview-draft/MarkdownPreview.swift':'e6a23928eae7da1772e00381217f61f98760534fe173d3d3c5e3aeed4ac6fd20'}
DERIVED='7a61e5a3a6f965fa708d9384ddd0189512590a45bc2cf385d6adae3830ba7b31'
OUTER=1320;INNER=600;REAP=5;LOCAL=10;RECONSTRUCT=30
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def rawgit(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def git(repo,*a):return rawgit(repo,*a).decode().strip()
def configuration(repo,parent):
    need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse','--is-shallow-repository')=='false','full exact parent')
    need(not git(repo,'ls-tree',parent,'--',NEW),'new path only')
    need(git(repo,'rev-parse',FREEZE+'^{tree}')==TREE,'exact source freeze')
    need(not git(repo,'diff','--name-status',BASE,parent,'--','DuoReader','Config','Share','DuoReaderUITests','project.yml'),'formal input unchanged')
    need(rawgit(repo,'show',ACT+':'+OLD)==rawgit(repo,'show',parent+':'+OLD),'consumed workflow unchanged')
    for p,h in PINS.items():need(sha(rawgit(repo,'show',parent+':'+p))==h,'exact source pin '+p)
    plan=[]
    def add(label,cap,args,expected=''):
        plan.append((label,cap,['git',*args],expected))
    add('GIT_INIT',10,['init','-q'])
    add('GIT_FETCH',90,['-c','credential.helper=','fetch','-q','--no-tags','--depth=1024','https://github.com/jinzhx2026/duo-reader.git','$GITHUB_SHA'])
    add('GIT_CHECKOUT',30,['-c','advice.detachedHead=false','checkout','-q','--detach','FETCH_HEAD'])
    add('CHECK_SHALLOW',10,['rev-parse','--is-shallow-repository'],'true\n')
    add('CHECK_HEAD',10,['rev-parse','HEAD'],'$GITHUB_SHA\n')
    add('CHECK_PARENT',10,['show','-s','--format=%P','HEAD'],parent+'\n')
    add('CHECK_PARENT_TREE',10,['rev-parse','HEAD^^{tree}'],git(repo,'rev-parse',parent+'^{tree}')+'\n')
    add('CHECK_MESSAGE',10,['show','-s','--format=%B','HEAD'],MESSAGE+'\n')
    add('CHECK_SCOPE',10,['diff','--no-renames','--name-status','HEAD^','HEAD'],'A\t'+NEW+'\n')
    add('CHECK_MODE',10,['ls-tree','HEAD','--',NEW],'@WORKFLOW_MODE')
    add('CHECK_FORMAL',10,['diff','--quiet',BASE,'HEAD','--','DuoReader','Config','Share','DuoReaderUITests','project.yml'])
    add('CHECK_CI_TREE',10,['rev-parse','HEAD:ci'],git(repo,'rev-parse',parent+':ci')+'\n')
    for i,r in enumerate(REFS):
        git(repo,'merge-base','--is-ancestor',r,parent)
        count=int(git(repo,'rev-list','--count',r+'..'+parent))+1;need(count+8<1024,'shallow reserve')
        tree=git(repo,'rev-parse',r+'^{tree}')
        add('ANCESTOR_'+str(i),10,['merge-base','--is-ancestor',r,'HEAD'])
        add('DISTANCE_'+str(i),10,['rev-list','--count',r+'..HEAD'],str(count)+'\n')
        add('TREE_'+str(i),10,['rev-parse',r+'^{tree}'],tree+'\n')
    for i,(r,d) in enumerate(PKGS):
        tree=git(repo,'rev-parse',r+':'+d);need(tree==git(repo,'rev-parse',parent+':'+d),'exact frozen package')
        add('PACKAGE_'+str(i),10,['rev-parse','HEAD:'+d],tree+'\n')
    add('CHECK_CLEAN',10,['status','--porcelain','--untracked-files=all'])
    nominal=sum(x[1] for x in plan)+RECONSTRUCT
    need(nominal+INNER+REAP+LOCAL<=OUTER,'prospective outer arithmetic')
    return dict(path=NEW,pins=PINS,derived=DERIVED,plan=plan,nominal=nominal)
def preview(repo,parent,runner):
    need(sha(runner)==RUNNER_SHA,'exact outer runner')
    c=configuration(repo,parent)
    # Fixed workflow header, one job and single inline Python direct-command runner.
    lines=[
      'name: Exact archived Markdown full-cap Apple fixture V2',
      "'on':",'  push:','    branches: [codex/shelf-atlas-273]','    paths: ['+NEW+']',
      'permissions: {}','concurrency:','  group: duo-f04-independent-host-273','  cancel-in-progress: false',
      'jobs:','  verify:','    if: >-',
      "      github.repository == 'jinzhx2026/duo-reader' &&",
      "      github.event.repository.private == false &&",
      "      github.ref == 'refs/heads/codex/shelf-atlas-273' &&",
      "      github.run_attempt == '1' &&",
      "      github.event.before == '"+parent+"' &&",
      "      github.event.head_commit.message == '"+MESSAGE+"'",
      '    runs-on: xcode-27','    timeout-minutes: 25','    steps:',
      '      - name: Exact retained pure Swift full-cap fixture only','        shell: bash','        run: |',
      '          set -euo pipefail','          python3 -I -B - <<\'PY\'']
    body=runner.decode()+'\nruntime('+repr(c)+')\n'
    lines.extend('          '+line for line in body.splitlines())
    lines.append('          PY')
    return '\n'.join(lines)+'\n'
def render(repo,parent):
    # Real activation rendering requires the full reviewed dormant package
    # committed in the exact parent, not just an arbitrary preview.
    files=set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).splitlines())
    need(files=={DIR+'/'+n for n in ('README.md','runner.py','generate.py','test_source.py')},'exact dormant source inventory')
    runner=rawgit(repo,'show',parent+':'+RUNNER)
    need(sha(runner)==RUNNER_SHA and rawgit(repo,'show',parent+':'+DIR+'/generate.py')==Path(__file__).read_bytes(),'exact tracked generator/runner')
    return preview(repo,parent,runner)
def verify(repo,parent,head):
    need(rawgit(repo,'show','-s','--format=%P',head)==(parent+'\n').encode() and rawgit(repo,'show','-s','--format=%B',head)==(MESSAGE+'\n').encode(),'exact one-child activation identity')
    need(rawgit(repo,'diff','--no-renames','--name-status',parent,head)==('A\t'+NEW+'\n').encode(),'one workflow path only')
    need(git(repo,'ls-tree',head,'--',NEW).startswith('100644 blob '),'exact workflow mode')
    need(rawgit(repo,'show',head+':'+NEW)==render(repo,parent).encode(),'exact rendered workflow bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head)
    else:print(render(a.repo,a.parent),end='')
