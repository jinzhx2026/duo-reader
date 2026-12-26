"""Dormant exact-parent E02-CANVAS-2 generated scope native path; no dispatch."""
import argparse,hashlib,re,subprocess as sp,types
from pathlib import Path
OLD_FOLDER='ci/e02-continuous-workflow-draft';FOLDER='ci/e02-generated-workflow-draft';ADAPTER='ci/e02-generated-scope-draft';OLD=OLD_FOLDER+'/generate.py';OLD_SHA='4cb80c6698e03078fc01b03aaad1c9bc909f3a89b33cc864faaae0c4715a511c'
FREEZE='92a5cc2257dfb3f961ef26aa3b45509b243d1e57';FREEZE_TREE='679d4f1fc31b8c6e65b81a1942c2cec4ad814385'
SPAN='ci/e02-generated-span-draft';SPAN_FREEZE='c4457d00caa737abf75395a2509873b5dafec55c';SPAN_TREE='fbe1b245bf57e3ad6b9fce4f860ccd1c51fa1395';SPAN_PINS={'README.md':'39cb6a36bbe251787ac50cb7125d027fb2690fb77d0286821acba76f6dfd852f','span.py':'bdcdce5ea0b0b3cf3789e7b4371915dba0aad4c0a2d4677baac7bdebb41faa07','test_span.py':'934e96d70b7f97593a0737d3423383978c1abed760d5711145507ccb95569acb'}
PINS={'README.md':'6e8c8822c3d633c6119044696cc8010102a95dcc74e632815dd8d947d3bc9e23','adapter.py':'615055dfb1a21f6e814577c1e7dc33da65cac442ed0d53b8247e731bf46a4ec5','test_adapter.py':'fcb82899353983bb69bbaf07d5e7af0bbad905c64daf920148ac5437ff709ce3'}
NEW='.github/workflows/duo-e02-continuous-canvas-generated-v2.yml';MESSAGE='Verify actual E02 continuous Canvas note with strict generated native source v2 [duo-e02-continuous-canvas-generated-v2]'
EXTRA={'ci/archive-live-generated-v5-draft/generated.py':'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802','ci/strict-swift-filelist-draft/filelist.py':'920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d','ci/modular-compile-final-audit-draft/audit.py':'17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927','ci/modular-compile-gate-draft/gate.py':'032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def old(repo,parent):
    raw=git(repo,'show',parent+':'+OLD);need(sha(raw)==OLD_SHA and (repo/OLD).read_bytes()==raw,'exact reviewed E02 original generator drift');m=types.ModuleType('reviewed_old_e02_512');m.__file__=str(repo/OLD)
    # Only isolated history extension in original validation; original file stays identical.
    text=raw.decode();a="n+2+8<=256,'bounded depth256 insufficient'";need(text.count(a)==1,'original history anchor');text=text.replace(a,"n+2+8<=512,'bounded depth512 insufficient'");exec(compile(text,m.__file__,'exec'),m.__dict__);return m

def render(repo,parent):
    repo=Path(repo).resolve();m=old(repo,parent);text=m.render(repo,parent);_,pins,anc,trees,_,_,_=m.validate(repo,parent);need(not m.entry(repo,parent,NEW),'new exact workflow already exists')
    need(re.fullmatch(r'[0-9a-f]{40}',FREEZE) and git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==FREEZE_TREE,'actual E02 generated source freeze');git(repo,'merge-base','--is-ancestor',FREEZE,parent);need(m.entry(repo,parent,ADAPTER)==m.entry(repo,FREEZE,ADAPTER),'exact frozen generated source inventory');m.merge(pins,m.folder(repo,parent,ADAPTER,PINS));m.merge(pins,EXTRA)
    need(re.fullmatch(r'[0-9a-f]{40}',SPAN_FREEZE) and git(repo,'rev-parse',SPAN_FREEZE+'^{tree}').decode().strip()==SPAN_TREE,'actual E02 span source freeze');git(repo,'merge-base','--is-ancestor',SPAN_FREEZE,parent);need(m.entry(repo,parent,SPAN)==m.entry(repo,SPAN_FREEZE,SPAN),'exact frozen span source inventory');m.merge(pins,m.folder(repo,parent,SPAN,SPAN_PINS))
    own={n:sha(m.blob(repo,parent,FOLDER+'/'+n)) for n in ('README.md','generate.py','test_wiring.py')};need(m.blob(repo,parent,FOLDER+'/generate.py')==Path(__file__).read_bytes(),'exact committed new generator');m.merge(pins,m.folder(repo,parent,FOLDER,own));trees|=set(pins)|{ADAPTER,SPAN,FOLDER}
    for path,digest in pins.items():need(sha(m.blob(repo,parent,path))==digest,'exact complete source pin '+path)
    n=int(git(repo,'rev-list','--count',FREEZE+'..'+parent));need(n+2+8<=512,'bounded depth512 insufficient');need(FREEZE not in anc,'generated freeze must be distinct');ns=int(git(repo,'rev-list','--count',SPAN_FREEZE+'..'+parent));need(ns+2+8<=512 and SPAN_FREEZE not in anc and SPAN_FREEZE!=FREEZE,'bounded distinct span source freeze')
    for a,b,count in ((m.NEW,NEW,3),(m.MESSAGE,MESSAGE,2),('e02-native.','e02v2-native.',1),('e02-transfer-','e02v2-transfer-',4),('e02-failed-','e02v2-failed-',3),('e02-continuous-canvas-${{ github.run_id }}','e02-continuous-canvas-v2-${{ github.run_id }}',1),('--depth=256','--depth=512',1),('E02 CIPHERTEXT','E02 V2 CIPHERTEXT',2),('E02 NATIVE OUTCOME','E02 V2 NATIVE OUTCOME',1)):
        text=m.replace(text,a,b,count)
    anchor="          cat > ../trees <<'TREE_PINS'\n";rows=sorted((m.entry(repo,parent,p) for p in trees),key=lambda row:row.split('\t',1)[1]);need(all(rows),'actual exact tree rows');new=[f'git merge-base --is-ancestor {FREEZE} HEAD',f'test "$(git rev-list --count {FREEZE}..HEAD)" = "{n+1}"',f'test "$(git rev-parse {FREEZE}^{{tree}})" = {FREEZE_TREE}',f'git merge-base --is-ancestor {SPAN_FREEZE} HEAD',f'test "$(git rev-list --count {SPAN_FREEZE}..HEAD)" = "{ns+1}"',f'test "$(git rev-parse {SPAN_FREEZE}^{{tree}})" = {SPAN_TREE}',"cat > ../trees <<'TREE_PINS'",*rows,'TREE_PINS','for p in '+' '.join(sorted(trees))+'; do git ls-tree HEAD -- "$p"; done | LC_ALL=C sort -k4,4 | cmp - ../trees',"cat > ../inputs <<'INPUTS'",*[h+'  '+p for p,h in sorted(pins.items())],'INPUTS','shasum -a 256 -c ../inputs',f'grep -Fq "VERSION=\'E02-CANVAS-2\'" {ADAPTER}/adapter.py']
    text=m.section(text,anchor,'          phase=REGRESSIONS\n',''.join('          '+line+'\n' for line in new))
    oldclean='          run_regression CLEAN git-status ';need(text.count(oldclean)==1,'exact clean phase');text=text.replace(oldclean,f'          run_regression E02-GENERATED e02-generated-scope-draft/test_adapter.py python3 -I -B {ADAPTER}/test_adapter.py "$PWD" "$GITHUB_SHA" -q\n          run_regression E02-SPAN e02-generated-span-draft/test_span.py python3 -I -B {SPAN}/test_span.py "$PWD" "$GITHUB_SHA" -q\n'+oldclean)
    a='          phase=NATIVE\n';need(text.count(a)==1,'exact native boundary');text=text.replace(a,a+f'          python3 -I -B {SPAN}/span.py shell run.sh > "$temp/e02v2-run.sh" 3>&-\n          python3 -I -B {SPAN}/span.py shell seal.sh > "$temp/e02v2-seal.sh" 3>&-\n          bash -n "$temp/e02v2-run.sh"\n          bash -n "$temp/e02v2-seal.sh"\n')
    text=m.replace(text,'bash ci/e02-continuous-host-draft/run.sh "$GITHUB_SHA"','bash "$temp/e02v2-run.sh" "$GITHUB_SHA"');text=m.replace(text,'bash ci/e02-continuous-host-draft/seal.sh "$result"','bash "$temp/e02v2-seal.sh" "$result"')
    text=m.replace(text,'name: E02 actual curated continuous Canvas note reflow cold reopen','name: E02 actual curated Canvas note strict generated native source v2');text=m.replace(text,'Exact E02 actual note and ciphertext','Exact E02 actual note generated native scope and ciphertext')
    need(text.count('actions/upload-artifact@')==1 and text.count('bash "$temp/e02v2-run.sh" "$GITHUB_SHA"')==1 and text.count('bash "$temp/e02v2-seal.sh" "$result"')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text,'one actual source route/cipher-only');return text

def verify(repo,parent,head):
    repo=Path(repo).resolve();m=old(repo,parent);want=render(repo,parent).encode();m.exact(head);need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity');need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and m.entry(repo,head,NEW).startswith('100644 blob ') and m.blob(repo,head,NEW)==want,'one exact activation path/bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');x=p.parse_args()
    if x.verify_head:verify(x.repo,x.parent,x.verify_head);print('E02 V2 WORKFLOW SCOPE ONLY OK')
    else:print(render(x.repo,x.parent),end='')
