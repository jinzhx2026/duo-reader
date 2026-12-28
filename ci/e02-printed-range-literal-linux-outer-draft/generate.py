"""Dormant exact single-child Linux printed-literal-range regression."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
BASE='d0d3889a8e7c3044d7d764018e6f4ee05d876868'
FREEZE='eb34fc307c3ab9172fa28a46fd128df89c9c7f9a'
DIR='ci/e02-printed-range-literal-draft';OWN='ci/e02-printed-range-literal-linux-outer-draft'
FILES=('README.md','execute.py','generate.py','test_generate.py')
FILE='DuoReader/SpreadReader.swift'
PRE='2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0'
NEW='.github/workflows/duo-e02-printed-unique-range-linux-v1.yml'
MESSAGE='Verify exact unique printed quote range and ambiguity on Linux [duo-e02-printed-unique-range-linux-v1]'
DEPTH=32;RESERVE=8
PINS={FILE:PRE,DIR+'/printed-range.patch':'715e9db735db6e6eb6bb96fcf2d6e120a6576fbb04fbcdf0be6444295574ce38',DIR+'/PrintedQuoteRangeTests.swift':'55957842be7ba502825b06b3d35bdf502fcb9fe34c6d2bc33ec65734fef63d71',DIR+'/PrintedQuoteRange.swift.txt':'7715f44ac29b2ef35123b2d6d5db8ca8f5b7aef4c56d6bebc5960d6d3faefb51',DIR+'/test_source.py':'cab09ffbf41c811f5c0a5a0fc0edece240cc72fa7079f44d43388b8ff84fe9f6',DIR+'/README.md':'14e728e72cf8932ecfe96be6447ecff65730674f53c67fb042d1c5243ca655b3'}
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
        old=BASE if p==FILE else FREEZE
        need(entry(old,p)==entry(parent,p) and sha(blob(parent,p))==h,'exact source pin '+p)
    own=git('ls-tree','-r','--name-only',parent,'--',OWN).decode().splitlines()
    need(set(own)=={OWN+'/'+n for n in FILES} and blob(parent,OWN+'/generate.py')==Path(__file__).read_bytes(),'exact committed renderer package')
    for p in own:pins[p]=sha(blob(parent,p))
    trees={p:entry(parent,p) for p in sorted([DIR,OWN,*pins])}
    config=dict(parent=parent,workflow=NEW,message=MESSAGE,depth=DEPTH,url='https://github.com/jinzhx2026/duo-reader.git',pins=pins,trees=trees,counts=counts,source_test=DIR+'/test_source.py',helper=DIR+'/PrintedQuoteRange.swift.txt',fixture=DIR+'/PrintedQuoteRangeTests.swift')
    execute=blob(parent,OWN+'/execute.py').decode()
    need(execute==Path(__file__).with_name('execute.py').read_text(),'exact committed retained executor')
    text=TEMPLATE.replace('@PARENT@',parent).replace('@PATH@',NEW).replace('@MESSAGE@',MESSAGE).replace('@EXECUTE@',''.join('          '+x+'\n' for x in execute.splitlines()).rstrip('\n')).replace('@CONFIG@',repr(config))
    need('rm -rf' not in text and 'os.killpg(' not in text and 'upload-artifact' not in text and 'secrets.' not in text and text.count('run(CONFIG)')==1,'exact direct-only retained scope')
    return text,pins,counts
TEMPLATE=r"""name: Exact unique printed quote range Linux
'on':
  push:
    branches: [codex/shelf-atlas-273]
    paths: [@PATH@]
permissions: {}
jobs:
  pure-swift:
    if: >-
      github.repository == 'jinzhx2026/duo-reader' && github.event.repository.private == false &&
      github.ref == 'refs/heads/codex/shelf-atlas-273' && github.run_attempt == '1' &&
      github.event.before == '@PARENT@' && github.event.head_commit.message == '@MESSAGE@'
    runs-on: ubuntu-24.04
    timeout-minutes: 8
    steps:
      - name: Exact source and pure Foundation literal range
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
        need(x.out is None,'exact one mode');verify(x.parent,x.verify_head);print('E02_PRINTED_RANGE_LINUX_SCOPE_ONLY_OK')
    else:
        need(x.out is not None,'outside output required');text,pins,counts=render(x.parent);out=x.out.resolve();repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve();need(out!=repo and repo not in out.parents,'outside checkout')
        dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('x') as f:f.write(text)
        print('E02_PRINTED_RANGE_LINUX',len(pins),max(counts.values()),sha(text.encode()))
