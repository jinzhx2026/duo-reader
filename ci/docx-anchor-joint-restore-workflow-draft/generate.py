"""Dormant exact long DOCX joint restoration successor to actual failed V2."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/docx-anchor-joint-restore-workflow-draft';FILES=('README.md','generate.py','test_wiring.py')
SOURCE='ci/docx-anchor-joint-restore-draft';FREEZE='fd5c62ba43f6da90272f051486e7181e5f6ab694';TREE='16254050932f3f5034783f7d9f07f54898b4fbbd';FOLDER='58185a0ab2d4dbd1b0790144c714b4cfff612263'
ACT='4aa692301e70d4169c569963324a4852dd2e34fd';ACT_TREE='95c464d567cd9917415ed23f172c9fe2fd125be4';ACT_PARENT='506febca8653f8f37acae94d6dfea663066b4d1c'
OLD='.github/workflows/duo-docx-anchor-toolchain-v2-d09.yml';OLD_SHA='4f0a9d6b1e9445854d2483d514e62684682e475341f41917590b215d5576ca6b'
OLD_MESSAGE='Verify actual long DOCX nonzero restoration with exact 27.3 Metal runtime prerequisites V2 [duo-docx-anchor-toolchain-v2]'
NOTE_REF='2cfab82c08b4e05a08db7d6e7ae045a689de6195';NOTE_TREE='c2cdeeb7839f1e6be24f4d4de72f6c0919ca8e44';NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='24607d68bf70be114c3940e1f1a36607228c6df8c8f420eb1428330ea70d5db5'
NEW='.github/workflows/duo-docx-anchor-joint-restore-d09.yml';MESSAGE='Verify actual long DOCX nonzero restoration within original joint visibility deadline [duo-docx-anchor-joint-restore]'
OLD_NS='d09-docx-anchor-toolchain-v2-';NS='d09-docx-anchor-joint-restore-'
OLD_RUN='ci/docx-anchor-semantic-workflow-draft/run.py';PREREQ='ci/docx-anchor-toolchain-v2-draft/setup.py'
CASE='DuoReaderUITests/DOCXRootTests/testExportDOCXAndReopen';BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DEPTH=1024;RESERVE=8
PINS={'README.md':'f1781a38eb4507784e9e8e2160058f542944e76d16da7294d03a499495514751','restore.py':'060995865fd1f8bb93825aeef830c70aa648706a6ce957321f9b3bd779a09e64','run.py':'c6446d1c9209fe343cf24af6f489ff76301cb9775075b3f914d4a65d1fc26ac6','test_restore.py':'5e5e58a787eca7615ee98c0dc6d64d06accab04d3ff6f96b5cd98ed9c9e6cfab'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(*a):return sp.check_output(['git','--no-replace-objects',*a],timeout=120)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def row(ref,p):return git('ls-tree',ref,'--',p).decode().strip()
def blob(ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(ref,p)),'exact regular input '+p)
 return git('show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact actual template anchor '+a[:80]);return t.replace(a,b)
def source(parent):
 need(re.fullmatch('[0-9a-f]{40}',parent) and git('rev-parse',parent+'^{commit}').decode().strip()==parent and git('rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(parent,NEW) and not git('log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'unchanged old route/new path unique')
 need(git('show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git('show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git('diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact actual failed activation')
 need(not git('diff','--name-status',BASE,parent,'--',*PRODUCT),'unchanged formal product')
 raw=blob(ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(parent,OLD),'exact actual V2 workflow')
 t=raw.decode();a="          cat > ../inputs <<'END'\n";block=t.split(a,1)[1].split('\n          END',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(ACT,m[2]))==sha(blob(parent,m[2]))==m[1],'exact original actual pin')
  pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git('rev-list','--count',r+'..'+ACT)) and f'git merge-base --is-ancestor {r} HEAD' in t,'exact actual history count')
  refs[r]=git('rev-parse',r+'^{tree}').decode().strip()
 treepins=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==105 and len(refs)==16 and len(treepins)==9 and all(refs.get(r)==h for r,h in treepins.items()),'exact actual original pin/ref inventory')
 note=blob(NOTE_REF,NOTE)
 need(sha(note)==NOTE_SHA and all(x.encode() in note for x in ('52112111983','4aa69230','XCTAssertFalse(seen(0))','02-import.end','旧60秒绝对时限')),'exact recorded actual failed receipt classification')
 need(row(parent,SOURCE)==row(FREEZE,SOURCE)=='040000 tree '+FOLDER+'\t'+SOURCE,'exact new source package')
 for n,h in PINS.items():
  p=SOURCE+'/'+n;need(p not in pins and sha(blob(FREEZE,p))==sha(blob(parent,p))==h,'exact joint source pin');pins[p]=h
 need(OLD not in pins,'unique actual activation pin');pins[OLD]=OLD_SHA
 for r,h in {ACT:ACT_TREE,FREEZE:TREE,NOTE_REF:NOTE_TREE}.items():
  need(r not in refs,'unique new ancestry ref');refs[r]=h
 own=git('ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact dormant outer inventory')
 for p in own:
  need(p not in pins,'unique own pin');pins[p]=sha(blob(parent,p))
 need(blob(parent,DIR+'/generate.py')==Path(__file__).read_bytes() and len(pins)==113 and len(refs)==19,'exact committed outer/pin/ref scope')
 chain=git('rev-list','--first-parent','--max-count='+str(DEPTH-1),parent).decode().splitlines();counts={}
 for r,h in refs.items():
  need(r in chain and git('rev-parse',r+'^{tree}').decode().strip()==h,'exact immutable ancestor')
  git('merge-base','--is-ancestor',r,parent);n=chain.index(r)+1
  need(int(git('rev-list','--count',r+'..'+parent))+1==n,'exact first-parent count');counts[r]=n
 need(max(counts.values())+RESERVE<DEPTH,'bounded1024 history reserve insufficient')
 return t,pins,refs,counts,git('rev-parse',parent+':ci').decode().strip(),git('rev-parse',ACT+':ci').decode().strip(),parent
def transform(t,pins,refs,counts,ci,oldci,parent):
 a="          cat > ../inputs <<'END'\n";b='          END\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          # BEGIN PINNED BASELINE ANCESTRY');end=head.index('          # END PINNED BASELINE ANCESTRY')
 guards='          # BEGIN PINNED BASELINE ANCESTRY\n'+''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse --verify HEAD~{counts[r]})" = "{r}"\n          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 guards+=f'          test "$(git show {NOTE_REF}:{NOTE} | shasum -a 256 | cut -d\' \' -f1)" = "{NOTE_SHA}"\n'
 head=head[:start]+guards+head[end:]
 head=once(head,OLD,NEW,1);head=once(head,OLD_MESSAGE,MESSAGE,2)
 head=once(head,"github.event.before == '"+ACT_PARENT+"'","github.event.before == '"+parent+"'")
 head=once(head,'          base='+ACT_PARENT+'\n','          base='+parent+'\n')
 head=once(head,'          test "$(git show -s --format=%P HEAD)" = "'+ACT_PARENT+'"','          test "$(git show -s --format=%P HEAD)" = "'+parent+'"')
 head=once(head,'name: D09 actual long DOCX nonzero restoration exact 27.3 prerequisites V2','name: D09 actual long DOCX original deadline joint restoration')
 tail=once(tail,OLD,NEW,3);tail=once(tail,'          test "$(git rev-parse HEAD:ci)" = "'+oldci+'"','          test "$(git rev-parse HEAD:ci)" = "'+ci+'"')
 mark="          printf 'DOCX_ANCHOR_LONG_REGRESSIONS OK\\n' >&3"
 tail=once(tail,mark,'          run_regression DOCX-JOINT-RESTORE '+SOURCE+'/test_restore.py python3 -I -B '+SOURCE+'/test_restore.py "$PWD" -v\n'+mark)
 tail=once(tail,OLD_RUN+' 3>&- || result=fail',SOURCE+'/run.py 3>&- || result=fail')
 tail=once(tail,OLD_NS,NS)
 text=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 need(text.count('--depth=1024 ')==1 and text.count('actions/upload-artifact@')==1 and text.count(SOURCE+'/run.py 3>&-')==1 and 'timeout-minutes: 180' in text and 'workflow_dispatch' not in text,'exact single original long native job')
 return text
def render(parent):return transform(*source(parent))
def verify(parent,head):
 need(re.fullmatch('[0-9a-f]{40}',head) and git('show','-s','--format=%P',head).decode().strip()==parent and git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation child')
 need(git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(head,NEW).startswith('100644 blob ') and blob(head,NEW)==render(parent).encode(),'exact one workflow path and bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.parent,a.verify_head);print('DOCX JOINT RESTORE SCOPE ONLY OK')
 else:sys.stdout.write(render(a.parent))
