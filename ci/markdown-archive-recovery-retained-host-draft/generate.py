"""Source-only exact retained host outer, no activation."""
import argparse,re,subprocess as sp,sys,hashlib
from pathlib import Path
DIR='ci/markdown-archive-recovery-retained-host-draft';NEW='.github/workflows/duo-markdown-archive-recovery-retained-host-v1.yml';MESSAGE='Observe exact archived Markdown recovery Apple fixture with retained scratch [duo-markdown-archive-recovery-retained-host-v1]'
ACT='c99537ee9ae57e6bf8277a73904bb51b9e42e5bd';OLD='.github/workflows/duo-docx-renamed-searchpath-v1.yml'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';FREEZE='f821136ba2e7f30f6ac5dce52825c84aa1ebcd0a'
REFS=(BASE,FREEZE,'bfe7d7cf56e55063f93ffa8c29438683ed9c0a45','a1eaa8394be1974d2fd556ca9719326d4b69b5a8','387531123fb5da14c8eadab801694f400cf99d34','ddddc33448e902cc2e8522ea24d7356ab1b69f37',ACT)
REFERENCE_SHA='3fb4e9841f55b29098054b37df38652e0286b9aafa4a0401ae5804f3d92c6f87'
FILES=('README.md','execute.py','generate.py','test_generate.py')
PKGS=((FREEZE,'ci/markdown-archive-recovery-draft'),(REFS[3],'ci/markdown-app-integration-draft'))
def need(ok):
 if not ok:raise ValueError('exact guard')
def rawgit(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,stderr=sp.DEVNULL)
def git(repo,*a):return rawgit(repo,*a).decode().strip()
def render(repo,parent):
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse','--is-shallow-repository')=='false' and not git(repo,'ls-tree',parent,'--',NEW))
 need(not git(repo,'diff','--name-status',BASE,parent,'--','DuoReader','Config','Share','DuoReaderUITests','project.yml'))
 refs={r:git(repo,'rev-parse',r+'^{tree}') for r in REFS}
 guards=''
 for r,t in refs.items():
  git(repo,'merge-base','--is-ancestor',r,parent);c=int(git(repo,'rev-list','--count',r+'..'+parent))+1;need(c+8<1024)
  guards+=f'          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{c}"\n          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n'
 for r,d in PKGS:
  need(git(repo,'ls-tree','-r',r,'--',d)==git(repo,'ls-tree','-r',parent,'--',d))
  guards+=f'          git ls-tree -r HEAD -- {d} | cmp - <(git ls-tree -r {r} -- {d})\n'
 parser='ci/markdown-local-preview-draft/MarkdownPreview.swift'
 need(rawgit(repo,'show',parent+':'+parser)==rawgit(repo,'show',REFS[4]+':'+parser))
 guards+=f'          test "$(git show HEAD:{parser} | shasum -a 256 | cut -d\' \' -f1)" = "e6a23928eae7da1772e00381217f61f98760534fe173d3d3c5e3aeed4ac6fd20"\n'
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).splitlines())=={DIR+'/'+n for n in FILES})
 need(rawgit(repo,'show',parent+':'+DIR+'/generate.py')==Path(__file__).read_bytes())
 for n in FILES:
  p=DIR+'/'+n;b=rawgit(repo,'show',parent+':'+p);need(git(repo,'ls-tree',parent,'--',p).startswith('100644 blob '))
  guards+=f'          test "$(shasum -a 256 {p} | cut -d\' \' -f1)" = "{hashlib.sha256(b).hexdigest()}"\n'
 raw=rawgit(repo,'show',ACT+':'+OLD);need(hashlib.sha256(raw).hexdigest()==REFERENCE_SHA and raw==rawgit(repo,'show',parent+':'+OLD))
 head=raw.decode().split('          git cat-file -e ',1)[0]
 oldparent=REFS[5]
 head=head.replace(OLD,NEW).replace('Typecheck exact renamed DOCX driver with verified XCTest include [duo-docx-renamed-searchpath-v1]',MESSAGE).replace(oldparent,parent).replace('6c6c633dcdc1fcb0bf5832a34c7d8a51375ab248',git(repo,'rev-parse',parent+'^{tree}')).replace('1948e162f62b7e98e6cfce8efc35d6092fbe43d2',git(repo,'rev-parse',parent+':ci'))
 head=head.replace('Exact full renamed DOCX XCTest source typecheck V1','Exact retained archived Markdown Apple fixture V1').replace('Exact full renamed source typecheck after verified same-host path','Exact pure Swift fixture only').replace('timeout-minutes: 12','timeout-minutes: 10').replace('time.monotonic()+720','time.monotonic()+600').replace('708<=remaining<=720','588<=remaining<=600').replace('docx-renamed-searchpath.','markdown-retained.').replace('DOCX RENAMED','MARKDOWN RETAINED')
 head=head.replace('EPHEMERAL SCRATCH RETAINED','DIRECT COMMAND OBSERVATION ONLY SCRATCH RETAINED')
 head=head.replace('stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True','stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True')
 tail=f'''          python3 -I -B {DIR}/execute.py source --repo "$PWD" --source "$work/source" --deadline "$deadline" >&3
          test -z "$(git status --porcelain --untracked-files=all)"
          phase=APPLE_HOST
          python3 -I -B {DIR}/execute.py host --repo "$PWD" --source "$work/source" --work "$work/host" --deadline "$deadline" >&3
          complete=1
'''
 text=head+guards+tail
 need('rm -rf' not in text and 'os.killpg(' not in text and 'upload-artifact' not in text)
 return text
def verify(repo,parent,head):
 need(git(repo,'show','-s','--format=%P',head)==parent and git(repo,'show','-s','--format=%B',head)==MESSAGE and git(repo,'diff','--no-renames','--name-status',parent,head)=='A\t'+NEW and rawgit(repo,'show',head+':'+NEW)==render(repo,parent).encode() and git(repo,'ls-tree',head,'--',NEW).startswith('100644 blob '))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head)
 else:sys.stdout.write(render(a.repo,a.parent))
