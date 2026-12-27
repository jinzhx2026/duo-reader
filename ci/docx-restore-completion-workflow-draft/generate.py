"""Dormant exact actual long joint successor, only correction source scope."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/docx-restore-completion-workflow-draft';FILES=('README.md','generate.py','test_wiring.py')
ACT='8fe7590adc0fdedff1262916dce9e0383658c656';ACT_TREE='6347e90362c23739736b94400430a459b7a144ba';ACT_PARENT='b42f58de9f03b8a5d802a0e72053e09c3d72f5ac'
OLD='.github/workflows/duo-docx-anchor-joint-restore-d09.yml';OLD_SHA='28b0dfdf472a04954ced300f52ad132740ad60cba4f411d2970b50c819e8fc92';OLD_MESSAGE='Verify actual long DOCX nonzero restoration within original joint visibility deadline [duo-docx-anchor-joint-restore]'
NEW='.github/workflows/duo-docx-restore-completion-d09.yml';MESSAGE='Verify actual long DOCX corrected restoration completion with original joint gate [duo-docx-restore-completion]';OLD_NS='d09-docx-anchor-joint-restore-';NS='d09-docx-restore-completion-'
SOURCE='ci/docx-restore-completion-native-draft';FIX='ci/docx-restore-completion-draft';FREEZE='d4ad69e9a4e819c64f57d266dfdf945adfbf9f4d';TREE='d196650fe33c68868eb94f6ace4bec0645eb23ed';FIX_REF='dfc33abc57c266d007bf0152577f257875720064';FIX_TREE='3e2ff871e9f8b80299dcd4f3c473ff3caefd8ac2'
PACKAGES={SOURCE:(FREEZE,'419f913279081d1513469c297c327af9ad29175c',{'README.md':'c8c54aad9efbf433c1a8a4dbe3b3d9e83ae1ec90b38bcaed8dc18405fe5d6ef8','run.py':'9392c17a48137bb40c51c39189920a78871fd5c04802188e278afdf2e0244b5e','scope.py':'528e16278147dd16b5cc1e7aa72cb367128052e0e87134ea460641a50d86aefc','test_native.py':'859eb107e8c84b0acfa5e7d8c89046e0c45c1c61342734ade2ee5de5ed2f7de4'}),FIX:(FIX_REF,'cefcda1bdc7d478dd9e5a19fe71f10e1ac384e14',{'README.md':'3bba826876ab99f6b93528a0c22765765449a199cc0d3ee25f0b9780019543b6','fix.py':'21a9f8235ebfd3aad27b12e8a457dd883666cd0124d753cbf293794c46363440','test_source.py':'4c725773767528d9224d5490c0a40c278fab0f72a3ebc9fa2a2dae832c1db0e2','GeometryChecks.swift':'657d2e976afad3979422865f89a92360cc69dd5ffa2ca4762a1e30e08bd315a0'})}
OLD_RUN='ci/docx-anchor-joint-restore-draft/run.py';BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml');DEPTH=1024;RESERVE=8
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(*a):return sp.check_output(['git','--no-replace-objects',*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(ref,p):return git('ls-tree',ref,'--',p).decode().strip()
def blob(ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(ref,p)),'exact regular path');return git('show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact template anchor '+a[:70]);return t.replace(a,b)
def source(parent):
 need(re.fullmatch('[a-f0-9]{40}',parent) and git('rev-parse',parent+'^{commit}').decode().strip()==parent and git('rev-parse','--is-shallow-repository').strip()==b'false','full exact parent')
 need(not row(parent,NEW) and not git('log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'unique new path')
 need(git('show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git('show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git('diff','--no-renames','--name-status',ACT_PARENT,ACT).decode().strip()=='A\t'+OLD,'actual prior activation')
 need(not git('diff','--name-status',BASE,parent,'--',*PRODUCT),'formal product unchanged')
 raw=blob(ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(parent,OLD),'exact actual template');t=raw.decode()
 a="          cat > ../inputs <<'END'\n";pins={}
 for line in t.split(a,1)[1].split('\n          END',1)[0].splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(ACT,m[2]))==sha(blob(parent,m[2]))==m[1],'exact original actual pins');pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git('rev-list','--count',r+'..'+ACT)),'actual old count');refs[r]=git('rev-parse',r+'^{tree}').decode().strip()
 treepins=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==113 and len(refs)==19 and treepins==refs,'old exact refs/pins')
 for folder,(ref,tree,rows) in PACKAGES.items():
  need(row(parent,folder)==row(ref,folder)=='040000 tree '+tree+'\t'+folder,'exact frozen package')
  for n,h in rows.items():
   p=folder+'/'+n;need(p not in pins and sha(blob(ref,p))==sha(blob(parent,p))==h,'exact new source');pins[p]=h
 pins[OLD]=OLD_SHA
 for r,h in {ACT:ACT_TREE,FREEZE:TREE,FIX_REF:FIX_TREE}.items():need(r not in refs,'unique ancestry');refs[r]=h
 own=git('ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact own package')
 for p in own:pins[p]=sha(blob(parent,p))
 need(blob(parent,DIR+'/generate.py')==Path(__file__).read_bytes() and len(pins)==125 and len(refs)==22,'exact pin scope')
 chain=git('rev-list','--first-parent','--max-count='+str(DEPTH-1),parent).decode().splitlines();counts={}
 for r,h in refs.items():
  need(r in chain and git('rev-parse',r+'^{tree}').decode().strip()==h,'exact immutable ancestor');git('merge-base','--is-ancestor',r,parent);n=chain.index(r)+1;need(int(git('rev-list','--count',r+'..'+parent))+1==n,'first parent count');counts[r]=n
 need(max(counts.values())+RESERVE<DEPTH,'bounded history reserve')
 return t,pins,refs,counts,git('rev-parse',parent+':ci').decode().strip(),git('rev-parse',ACT+':ci').decode().strip(),parent
GATE='''          python3 -I -B - "$result" 3>&- <<'PY_COMPLETION_SCOPE' || result=fail
          import sys
          from pathlib import Path
          sys.path.insert(0,"ci/docx-restore-completion-native-draft")
          import scope
          sys.path.insert(0,"ci/d09")
          import d09
          log=d09.evidence_file(Path("citation-proof/run.log"),8<<20).decode(errors="strict")
          scope.classify(log,sys.argv[1])
          PY_COMPLETION_SCOPE
'''
def transform(t,pins,refs,counts,ci,oldci,parent):
 a="          cat > ../inputs <<'END'\n";b='          END\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          # BEGIN PINNED BASELINE ANCESTRY');end=head.index('          # END PINNED BASELINE ANCESTRY')
 # Preserve prior authenticated failure-note hash guard in old ancestry block.
 notes=''.join(line+'\n' for line in head[start:end].splitlines() if 'git show ' in line and 'shasum' in line)
 guards='          # BEGIN PINNED BASELINE ANCESTRY\n'+''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse --verify HEAD~{counts[r]})" = "{r}"\n          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())+notes
 head=head[:start]+guards+head[end:];head=once(head,OLD,NEW);head=once(head,OLD_MESSAGE,MESSAGE,2);head=once(head,ACT_PARENT,parent,3)
 head=once(head,'name: D09 actual long DOCX original deadline joint restoration','name: D09 actual long DOCX restoration completion correction')
 tail=once(tail,OLD,NEW,3);tail=once(tail,'          test "$(git rev-parse HEAD:ci)" = "'+oldci+'"','          test "$(git rev-parse HEAD:ci)" = "'+ci+'"')
 mark="          printf 'DOCX_ANCHOR_LONG_REGRESSIONS OK\\n' >&3"
 tail=once(tail,mark,'          run_regression DOCX-COMPLETION '+FIX+'/test_source.py python3 -B '+FIX+'/test_source.py --repo "$PWD" -v\n          run_regression DOCX-COMPLETION-NATIVE '+SOURCE+'/test_native.py python3 -B '+SOURCE+'/test_native.py "$PWD" -v\n'+mark)
 tail=once(tail,OLD_RUN+' 3>&- || result=fail',SOURCE+'/run.py 3>&- || result=fail');tail=once(tail,'          phase=SEAL\n',GATE+'          phase=SEAL\n');tail=once(tail,OLD_NS,NS)
 text=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 need(text.count('--depth=1024 ')==1 and text.count('actions/upload-artifact@')==1 and text.count(SOURCE+'/run.py 3>&-')==1 and 'timeout-minutes: 180' in text and 'workflow_dispatch' not in text,'one exact case')
 return text
def render(parent):return transform(*source(parent))
def verify(parent,head):
 need(git('show','-s','--format=%P',head).decode().strip()==parent and git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child')
 need(git('diff','--no-renames','--name-status',parent,head).decode().strip()=='A\t'+NEW and row(head,NEW).startswith('100644 blob ') and blob(head,NEW)==render(parent).encode(),'exact workflow only')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.parent,a.verify_head);print('DOCX COMPLETION SCOPE ONLY OK')
 else:sys.stdout.write(render(a.parent))
