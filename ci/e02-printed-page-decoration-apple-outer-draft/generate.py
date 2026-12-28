"""Dormant exact single-child Apple printed-page-decoration regression."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
BASE='9925c97a7a7d2ca27b22e2fee28a4c1756d10a90'
FREEZE='92284ed9d7c9f75d19d1c4bdf475aba5b9891c9d'
DIR='ci/e02-printed-page-decoration-draft';OWN='ci/e02-printed-page-decoration-apple-outer-draft'
FILES=('README.md','execute.py','generate.py','test_generate.py')
FILE='DuoReader/SpreadReader.swift'
PRE='2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0'
NEW='.github/workflows/duo-e02-printed-page-decoration-apple-v1.yml'
MESSAGE='Verify full-source printed page decoration on Apple Foundation [duo-e02-printed-page-decoration-apple-v1]'
DEPTH=64;RESERVE=8
HELPER_STAGE_SHA='d54037e77bed88c012979b3c81d288604a4daa5ba6f13b1250c154d377b2d517'
OWNER="ci/e02-printed-page-scope-draft/PrintedPageChecks.swift"
SDK_PROVENANCE="ci/e06-macos-sdk-canonical-draft/derive.py"
SDK_IDENTITY="ci/f02-f03-host-execution-v2-draft/invoke.py"
PINS={SDK_PROVENANCE:'88bf4b15da1c3c4e2d394faf78d521f8431d53aebf65d2e342f2c3fd30f24c15',SDK_IDENTITY:'e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d',FILE:PRE,OWNER:'b3bdfe3016663058832dfa5b6194bc1224bea3dee2037ac7432ef1a0afa95853',DIR+'/page-decoration.patch':'c345aaa4942374d3d58e1bbab8e26672bbaf8f0aa6e325a61e85dc0fee8b9821',DIR+'/PrintedPageDecoration.swift.txt':'b4d5a08b49d4652d7fd14649965114c0f25c0839db6778b7bc49c338cfd21edb',DIR+'/PrintedPageDecorationChecks.swift':'1fdfc8b58424050408bda2e8a83b0bbcabbde7ecfb05038e20fe77bb5f3d706d',DIR+'/test_source.py':'0e2a65cce671aa281ed9fff417438eb54480b000f6f21b55c29751d09397020a',DIR+'/README.md':'4155253661246bbb555a3687457b6016af57487780a6a5a29edb96bc47d05d8c'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*a):return sp.check_output(['git','--no-replace-objects',*a],timeout=60)
def entry(ref,path):
    row=git('ls-tree',ref,'--',path).decode().strip()
    need(re.fullmatch(r'(?:100(?:644|755) blob|040000 tree) [a-f0-9]{40}\t'+re.escape(path),row) is not None,'exact regular pinned entry '+path)
    return row
def blob(ref,path):
    need(entry(ref,path).startswith('100644 blob '),'exact ordinary file mode '+path);return git('show',ref+':'+path)
def reserve(distance):
    need(type(distance) is int and distance>=0 and distance+1+RESERVE<DEPTH,'bounded history reserve')
def render(parent):
    need(re.fullmatch('[a-f0-9]{40}',parent) and git('rev-parse',parent).decode().strip()==parent,'exact parent')
    need(git('rev-parse','--is-shallow-repository').strip()==b'false','complete preparation history')
    need(not git('ls-tree',parent,'--',NEW) and not git('log','--format=%H',FREEZE+'..'+parent,'--',NEW),'distinct workflow path not consumed')
    need(not git('diff','--name-only',FREEZE,parent,'--','DuoReader','DuoReaderUITests','Config','Share','project.yml'),'unchanged formal product')
    counts={}
    for ref in (BASE,FREEZE):
        git('merge-base','--is-ancestor',ref,parent)
        gap=int(git('rev-list','--count',ref+'..'+parent));reserve(gap);counts[ref]=gap+1
    need(entry(FREEZE,DIR)==entry(parent,DIR),'exact frozen source package tree')
    need(git('ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()==sorted(p for p in PINS if p.startswith(DIR+'/')),'exact five source files')
    pins=dict(PINS)
    for p,h in PINS.items():
        old=BASE if p in (FILE,OWNER,SDK_PROVENANCE,SDK_IDENTITY) else FREEZE
        need(entry(old,p)==entry(parent,p) and sha(blob(parent,p))==h,'exact source pin '+p)
    need(sha(b'import Foundation\n'+blob(parent,DIR+'/PrintedPageDecoration.swift.txt'))==HELPER_STAGE_SHA,'exact Foundation-prefixed staging')
    own=git('ls-tree','-r','--name-only',parent,'--',OWN).decode().splitlines()
    need(set(own)=={OWN+'/'+n for n in FILES} and blob(parent,OWN+'/generate.py')==Path(__file__).read_bytes(),'exact committed renderer package')
    for p in own:pins[p]=sha(blob(parent,p))
    trees={p:entry(parent,p) for p in sorted([DIR,OWN,*pins])}
    config=dict(parent=parent,workflow=NEW,message=MESSAGE,depth=DEPTH,url='https://github.com/jinzhx2026/duo-reader.git',pins=pins,trees=trees,counts=counts,source_test=DIR+'/test_source.py',helper=DIR+'/PrintedPageDecoration.swift.txt',helper_stage_sha=HELPER_STAGE_SHA,fixture=DIR+'/PrintedPageDecorationChecks.swift')
    execute=blob(parent,OWN+'/execute.py').decode()
    need(execute==Path(__file__).with_name('execute.py').read_text(),'exact committed retained executor')
    text=TEMPLATE.replace('@PARENT@',parent).replace('@PATH@',NEW).replace('@MESSAGE@',MESSAGE).replace('@EXECUTE@',''.join('          '+x+'\n' for x in execute.splitlines()).rstrip('\n')).replace('@CONFIG@',repr(config))
    need('rm -rf' not in text and 'os.killpg(' not in text and 'upload-artifact' not in text and 'secrets.' not in text and text.count('run(CONFIG)')==1,'exact direct-only retained scope')
    return text,pins,counts
TEMPLATE=r"""name: Exact full-source printed page decoration Apple Foundation
'on':
  push:
    branches: [codex/shelf-atlas-273]
    paths: [@PATH@]
permissions: {}
jobs:
  pure-swift:
    if: >-
      github.repository == 'jinzhx2026/duo-reader' && github.event.repository.private == false && github.event.deleted == false && github.event.forced == false &&
      github.ref == 'refs/heads/codex/shelf-atlas-273' && github.run_attempt == '1' &&
      github.event.before == '@PARENT@' && github.event.head_commit.message == '@MESSAGE@'
    runs-on: xcode-27
    concurrency:
      group: duo-f04-independent-host-273
      cancel-in-progress: false
    timeout-minutes: 11
    steps:
      - name: Exact source and pure Foundation page decoration
        shell: bash
        run: |
          set +x
          set -euo pipefail
          umask 077
          exec 3>&1
          exec >/dev/null 2>&1
          test -z "${RUNNER_DEBUG:-}"
          env -i PATH="$PATH" GITHUB_SHA="$GITHUB_SHA" RUNNER_TEMP="$RUNNER_TEMP" GITHUB_ACTIONS="$GITHUB_ACTIONS" RUNNER_ENVIRONMENT="$RUNNER_ENVIRONMENT" python3 -I -B - <<'PY'
@EXECUTE@
          CONFIG=@CONFIG@
          run(CONFIG)
          PY
"""
def verify(parent,head):
    text,_,_=render(parent)
    need(re.fullmatch('[a-f0-9]{40}',head) is not None,'exact head')
    raw=git('cat-file','commit',head)
    headers,sep,body=raw.partition(b'\n\n')
    need(sep==b'\n\n' and [x for x in headers.split(b'\n') if x.startswith(b'parent ')]==[b'parent '+parent.encode()] and body==MESSAGE.encode(),'exact raw no-LF direct child')
    need(git('show','-s','--format=%B',head)==MESSAGE.encode()+b'\n','exact one-LF rendered message')
    need(git('diff','--no-renames','--name-status',parent,head,'--')==('A\t'+NEW+'\n').encode(),'exact trigger/path')
    need(blob(head,NEW)==text.encode(),'exact rendered child bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--out',type=Path);p.add_argument('--verify-head');x=p.parse_args()
    if x.verify_head:
        need(x.out is None,'exact one mode');verify(x.parent,x.verify_head);print('E02_PRINTED_PAGE_DECORATION_APPLE_SCOPE_ONLY_OK')
    else:
        need(x.out is not None,'outside output required');text,pins,counts=render(x.parent);out=x.out.resolve();repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve();need(out!=repo and repo not in out.parents,'outside checkout')
        dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('x') as f:f.write(text)
        print('E02_PRINTED_PAGE_DECORATION_APPLE',len(pins),max(counts.values()),sha(text.encode()))
