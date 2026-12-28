"""Dormant exact Swift version diagnostic successor of actual PDF standalone renderer."""
import argparse,hashlib,re,subprocess as sp,types
from pathlib import Path
BASE='1cb3f3a3adabc40d4673681fe33a99b92338d3b9'
PDF_FREEZE='a31074cbf52180d17a326570a21ac7e8cab9b32e'
E02_REF='559f7a9b8d026c4a585d728f425196d2d882de24'
HOST_FREEZE='5454426dd9ae8d481a5a78393b8fbecd0e881d06'
ACT='74d683de3bf0dfaa19b29382e2cf357dd47053e7';DIAG_FREEZE='1041661d4a35fb9d45a406a68f43175587607c30'
PDF_DIR='ci/pdf-reader-descriptor-draft';HOST_DIR='ci/pdf-reader-descriptor-apple-host-draft'
OLD_OWN='ci/pdf-reader-descriptor-apple-workflow-draft'
DIAG='ci/pdf-reader-descriptor-apple-swift-diagnostic-draft'
OWN='ci/pdf-reader-descriptor-apple-swift-diagnostic-workflow-draft';FILES=('README.md','execute.py','generate.py','test_generate.py')
PDF='DuoReader/PDFVolume.swift';E02='ci/e02-printed-page-decoration-apple-outer-draft/execute.py'
OLD_WORKFLOW='.github/workflows/duo-pdf-reader-descriptor-apple-v1.yml'
NEW='.github/workflows/duo-pdf-reader-descriptor-apple-swift-diagnostic-v2.yml'
MESSAGE='Locate PDF Apple Swift version gate failure [duo-pdf-reader-descriptor-apple-swift-diagnostic-v2]'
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
 OLD_OWN+'/generate.py':'230f9cc0153b120230162445164766e0db6b7736cb59d516f72575f8b6e59bd4',
 OLD_OWN+'/execute.py':'17361ffe6157d8272e3e1463bfdfdbad835e841095f5712c2d3a1a08f3f553e2',
 OLD_OWN+'/test_generate.py':'d2e48909160fd7d325bf925e4d6e993d0f49428f400c46c919ea2e79e5c4bf15',
 OLD_OWN+'/README.md':'1ae4a233b8a453621a67d1696373b8811a6584694142d327917df2e3804a1e14',
 OLD_WORKFLOW:'8b1c5ca1e20261edd97e1872d9beb887db224a1fec25c13434cdd0f288aa38a5',
 DIAG+'/derive.py':'3344663d99ca90f1fb55cd7ef4e9c804b1dc272ad937d84f5fc2229c824b15ed',
 DIAG+'/test_source.py':'d9c15e5c05b4bc6b1bf1b688f35e80aaa76d7afd7633f5da5c087e2f91f46d6e',
 DIAG+'/README.md':'5ee2a96ee597d282daea0991a16cf94e95132368ca391181a0d4a74277472c43',
 DIAG+'/runner.py':'2deeb87b3cef9568e5081a39764adbb73173924ddecb2194bc0e886058168e57',
}
EXECUTE_POST='10641efa810f75a48027d7eb9b8be734169359cd6c7e4a6d874a9de4187ee250'
ANCESTRY_STEPS=((b'GIT_CAPS=(5,90,30,5,5,5,5,10,5,5)+(5,)*8+(5,)',b'GIT_CAPS=(5,90,30,5,5,5,5,10,5,5)+(5,)*12+(5,)'),(b"need(len(config['counts'])==4)",b"need(len(config['counts'])==6)"))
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
def after_ancestry(raw):
 need(sha(raw)=='86be9240fc70489bf50471b0ef67bb9d063683a934d0682b4341eb710c7e5f06','exact derived outer preimage')
 out=raw
 for a,b in ANCESTRY_STEPS:
  need(out.count(a)==1,'exact ancestry anchor');out=out.replace(a,b,1)
 reverse=out
 for a,b in reversed(ANCESTRY_STEPS):
  need(reverse.count(b)==1,'exact ancestry inverse');reverse=reverse.replace(b,a,1)
 need(reverse==raw and sha(out)==EXECUTE_POST,'only four additional Git calls')
 return out
def derived(parent):
 raw=blob(parent,DIAG+'/derive.py');need(sha(raw)==PINS[DIAG+'/derive.py'],'exact frozen diagnostic transform')
 m=types.ModuleType('exact_pdf_diagnostic');exec(compile(raw,DIAG+'/derive.py','exec'),m.__dict__)
 need(m.ACT==ACT,'exact consumed actual source')
 old_runner=blob(ACT,HOST_DIR+'/runner.py');old_outer=blob(ACT,OLD_OWN+'/execute.py')
 runner=m.runner(old_runner);outer=after_ancestry(m.outer(old_outer))
 need(sha(runner)==PINS[DIAG+'/runner.py'],'exact derived runner')
 return runner,outer
def render(parent):
 need(re.fullmatch('[a-f0-9]{40}',parent) and git('rev-parse',parent).decode().strip()==parent,'exact parent')
 need(git('rev-parse','--is-shallow-repository').strip()==b'false','complete preparation history')
 need(not git('ls-tree',parent,'--',NEW) and not git('log','--format=%H',DIAG_FREEZE+'..'+parent,'--',NEW),'unconsumed distinct workflow')
 need(not git('diff','--name-only',HOST_FREEZE,parent,'--','DuoReader','DuoReaderUITests','Config','Share','project.yml'),'unchanged formal product')
 counts={}
 for ref in (BASE,PDF_FREEZE,E02_REF,HOST_FREEZE,ACT,DIAG_FREEZE):
  git('merge-base','--is-ancestor',ref,parent)
  gap=int(git('rev-list','--count',ref+'..'+parent));reserve(gap);counts[ref]=gap+1
 for ref,folder in ((PDF_FREEZE,PDF_DIR),(HOST_FREEZE,HOST_DIR),(ACT,OLD_OWN)):
  need(entry(ref,folder)==entry(parent,folder),'exact source package tree')
  need(git('ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines()==sorted(p for p in PINS if p.startswith(folder+'/')),'exact source package inventory')
 need(git('ls-tree','-r','--name-only',DIAG_FREEZE,'--',DIAG).decode().splitlines()==sorted(p for p in PINS if p.startswith(DIAG+'/') and p!=DIAG+'/runner.py'),'exact frozen diagnostic three files')
 need(git('ls-tree','-r','--name-only',parent,'--',DIAG).decode().splitlines()==sorted(p for p in PINS if p.startswith(DIAG+'/')),'exact diagnostic plus derived runner')
 pins=dict(PINS)
 for p,h in PINS.items():
  old=BASE if p==PDF else E02_REF if p==E02 else PDF_FREEZE if p.startswith(PDF_DIR+'/') else HOST_FREEZE if p.startswith(HOST_DIR+'/') else ACT if p.startswith(OLD_OWN+'/') or p==OLD_WORKFLOW else parent if p==DIAG+'/runner.py' else DIAG_FREEZE
  need(entry(old,p)==entry(parent,p) and sha(blob(parent,p))==h,'exact source pin '+p)
 own=git('ls-tree','-r','--name-only',parent,'--',OWN).decode().splitlines()
 need(set(own)=={OWN+'/'+n for n in FILES} and blob(parent,OWN+'/generate.py')==Path(__file__).read_bytes(),'exact committed outer package')
 for p in own:pins[p]=sha(blob(parent,p))
 trees={p:entry(parent,p) for p in sorted([PDF_DIR,HOST_DIR,OLD_OWN,DIAG,OWN,*pins])}
 config=dict(parent=parent,workflow=NEW,message=MESSAGE,depth=DEPTH,url='https://github.com/jinzhx2026/duo-reader.git',pins=pins,trees=trees,counts=counts)
 runner,expected=derived(parent)
 need(runner==blob(parent,DIAG+'/runner.py'),'exact materialized diagnostic runner')
 execute=blob(parent,OWN+'/execute.py').decode()
 need(execute.encode()==expected and execute==Path(__file__).with_name('execute.py').read_text(),'exact committed narrow diagnostic executor')
 text=TEMPLATE.replace('@PARENT@',parent).replace('@PATH@',NEW).replace('@MESSAGE@',MESSAGE).replace('@EXECUTE@',''.join('          '+x+'\n' for x in execute.splitlines()).rstrip('\n')).replace('@CONFIG@',repr(config)).replace('@RUNNER@',repr(runner))
 need('rm -rf' not in text and 'os.killpg(' not in text and 'upload-artifact' not in text and 'secrets.' not in text and text.count('run(CONFIG,RUNNER)')==1,'exact retained scope')
 return text,pins,counts
TEMPLATE=r"""name: PDF standalone Apple Swift version gate diagnostic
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
      - name: Exact standalone PDF Swift version gate diagnostic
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
  need(a.out is None,'exact one mode');verify(a.parent,a.verify_head);print('PDF DESCRIPTOR APPLE SWIFT DIAGNOSTIC SCOPE ONLY OK')
 else:
  need(a.out is not None,'outside output file required');text,pins,counts=render(a.parent);out=a.out.resolve();repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve()
  need(out!=repo and repo not in out.parents and '.github' not in out.parts,'outside checkout plain draft only')
  with out.open('x') as f:f.write(text)
  print('PDF DESCRIPTOR APPLE SWIFT DIAGNOSTIC DRAFT',len(pins),max(counts.values()),sha(text.encode()))
