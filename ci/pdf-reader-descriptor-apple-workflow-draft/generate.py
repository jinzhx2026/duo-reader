"""Dormant single-child PDF descriptor standalone Apple workflow renderer."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
BASE='1cb3f3a3adabc40d4673681fe33a99b92338d3b9'
PDF_FREEZE='a31074cbf52180d17a326570a21ac7e8cab9b32e'
E02_REF='559f7a9b8d026c4a585d728f425196d2d882de24'
HOST_FREEZE='5454426dd9ae8d481a5a78393b8fbecd0e881d06'
PDF_DIR='ci/pdf-reader-descriptor-draft';HOST_DIR='ci/pdf-reader-descriptor-apple-host-draft'
OWN='ci/pdf-reader-descriptor-apple-workflow-draft';FILES=('README.md','execute.py','generate.py','test_generate.py')
PDF='DuoReader/PDFVolume.swift';E02='ci/e02-printed-page-decoration-apple-outer-draft/execute.py'
NEW='.github/workflows/duo-pdf-reader-descriptor-apple-v1.yml'
MESSAGE='Verify PDF same-descriptor reads on Apple Foundation [duo-pdf-reader-descriptor-apple-v1]'
DEPTH=128;RESERVE=8
PINS={
 PDF:'8c84c07f334dce8a4dc1eeb6c7649c3cce553dd68cb2c8f315308b96bef85fa3',
 E02:'c6dbc1182a272cb4fc9d646b826bb84c3fb489689535c7bfe0a47c80f2498c99',
 PDF_DIR+'/derive.py':'e0a782b1ae0c30806de29981c2a6a700aa7598f235a28b955d490508e486f81e',
 PDF_DIR+'/test_source.py':'72729b3aabcc7bebf76c38ff3417ef0e8d8ec0e1111d8019d9a97ad58f7633f5',
 PDF_DIR+'/PDFDescriptorChecks.swift':'764ba4386f9df13a831376e5bcb3d48ad9afa67c621042b2b1b9644d00e493c5',
 PDF_DIR+'/README.md':'e899e4f85d818a6c00588ac232364b0ac04866f4e8e719cfbfb7c2c0f6345eef',
 HOST_DIR+'/runner.py':'649597c9397045daead6436a4b2863c01e89bc272a704742d60580e157cbddf5',
 HOST_DIR+'/test_source.py':'f8a94a0784e220692fb2abf77c70f7ee45c5f98450bc9c7f5f3d82583515f619',
 HOST_DIR+'/README.md':'a16eec0bdeab495f0930be5116685386e8e2d0c188dbbbd94ff70d671b63737b',
}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*a):return sp.check_output(['git','--no-replace-objects',*a],timeout=60)
def entry(ref,path):
 row=git('ls-tree',ref,'--',path).decode().strip()
 need(re.fullmatch(r'(?:100644 blob|040000 tree) [a-f0-9]{40}\t'+re.escape(path),row) is not None,'exact regular pinned entry '+path)
 return row
def blob(ref,path):
 need(entry(ref,path).startswith('100644 blob '),'exact ordinary file mode '+path)
 return git('show',ref+':'+path)
def reserve(distance):
 need(type(distance) is int and distance>=0 and distance+1+RESERVE<DEPTH,'bounded history reserve')
def render(parent):
 need(re.fullmatch('[a-f0-9]{40}',parent) and git('rev-parse',parent).decode().strip()==parent,'exact parent')
 need(git('rev-parse','--is-shallow-repository').strip()==b'false','complete preparation history')
 need(not git('ls-tree',parent,'--',NEW) and not git('log','--format=%H',HOST_FREEZE+'..'+parent,'--',NEW),'unconsumed distinct workflow')
 need(not git('diff','--name-only',HOST_FREEZE,parent,'--','DuoReader','DuoReaderUITests','Config','Share','project.yml'),'unchanged formal product')
 counts={}
 for ref in (BASE,PDF_FREEZE,E02_REF,HOST_FREEZE):
  git('merge-base','--is-ancestor',ref,parent)
  gap=int(git('rev-list','--count',ref+'..'+parent));reserve(gap);counts[ref]=gap+1
 for ref,folder in ((PDF_FREEZE,PDF_DIR),(HOST_FREEZE,HOST_DIR)):
  need(entry(ref,folder)==entry(parent,folder),'exact source package tree')
  need(git('ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines()==sorted(p for p in PINS if p.startswith(folder+'/')),'exact source package inventory')
 pins=dict(PINS)
 for p,h in PINS.items():
  old=BASE if p==PDF else E02_REF if p==E02 else PDF_FREEZE if p.startswith(PDF_DIR+'/') else HOST_FREEZE
  need(entry(old,p)==entry(parent,p) and sha(blob(parent,p))==h,'exact source pin '+p)
 own=git('ls-tree','-r','--name-only',parent,'--',OWN).decode().splitlines()
 need(set(own)=={OWN+'/'+n for n in FILES} and blob(parent,OWN+'/generate.py')==Path(__file__).read_bytes(),'exact committed outer package')
 for p in own:pins[p]=sha(blob(parent,p))
 trees={p:entry(parent,p) for p in sorted([PDF_DIR,HOST_DIR,OWN,*pins])}
 config=dict(parent=parent,workflow=NEW,message=MESSAGE,depth=DEPTH,url='https://github.com/jinzhx2026/duo-reader.git',pins=pins,trees=trees,counts=counts)
 execute=blob(parent,OWN+'/execute.py').decode()
 need(execute==Path(__file__).with_name('execute.py').read_text(),'exact committed retained executor')
 runner=blob(parent,HOST_DIR+'/runner.py')
 text=TEMPLATE.replace('@PARENT@',parent).replace('@PATH@',NEW).replace('@MESSAGE@',MESSAGE).replace('@EXECUTE@',''.join('          '+x+'\n' for x in execute.splitlines()).rstrip('\n')).replace('@CONFIG@',repr(config)).replace('@RUNNER@',repr(runner))
 need('rm -rf' not in text and 'os.killpg(' not in text and 'upload-artifact' not in text and 'secrets.' not in text and text.count('run(CONFIG,RUNNER)')==1,'exact retained scope')
 return text,pins,counts
TEMPLATE=r"""name: PDF same-descriptor standalone Apple Foundation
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
    timeout-minutes: 35
    steps:
      - name: Exact standalone PDF Foundation descriptor fixture
        shell: bash
        run: |
          set +x
          set -euo pipefail
          umask 077
          exec 3>&1
          exec >/dev/null 2>&1
          test -z "${RUNNER_DEBUG:-}"
          account="$(/usr/bin/id -un)"
          env -i PATH="$PATH" USER="$account" LOGNAME="$account" DEVELOPER_DIR="/Applications/Xcode_27.3.app/Contents/Developer" GITHUB_SHA="$GITHUB_SHA" RUNNER_TEMP="$RUNNER_TEMP" GITHUB_ACTIONS="$GITHUB_ACTIONS" RUNNER_ENVIRONMENT="$RUNNER_ENVIRONMENT" python3 -I -B - <<'PY'
@EXECUTE@
          CONFIG=@CONFIG@
          RUNNER=@RUNNER@
          run(CONFIG,RUNNER)
          PY
"""
def verify(parent,head):
 text,_,_=render(parent)
 need(re.fullmatch('[a-f0-9]{40}',head) is not None,'exact head')
 raw=git('cat-file','commit',head);headers,sep,body=raw.partition(b'\n\n')
 need(sep==b'\n\n' and [x for x in headers.split(b'\n') if x.startswith(b'parent ')]==[b'parent '+parent.encode()] and body==MESSAGE.encode(),'exact raw no-LF direct child')
 need(git('show','-s','--format=%B',head)==MESSAGE.encode()+b'\n','exact one-LF rendered message')
 need(git('diff','--no-renames','--name-status',parent,head,'--')==('A\t'+NEW+'\n').encode(),'exact single workflow path')
 need(blob(head,NEW)==text.encode(),'exact rendered child bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--out',type=Path);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:
  need(a.out is None,'exact one mode');verify(a.parent,a.verify_head);print('PDF DESCRIPTOR APPLE WORKFLOW SCOPE ONLY OK')
 else:
  need(a.out is not None,'outside output file required');text,pins,counts=render(a.parent);out=a.out.resolve();repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve()
  need(out!=repo and repo not in out.parents and '.github' not in out.parts,'outside checkout plain draft only')
  with out.open('x') as f:f.write(text)
  print('PDF DESCRIPTOR APPLE WORKFLOW DRAFT',len(pins),max(counts.values()),sha(text.encode()))
