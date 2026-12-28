"""Exact dormant DOCX line localization outer, no sign/upload/native."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/docx-formal-xctest-lines-outer-draft';SOURCE='ci/docx-formal-xctest-lines-draft'
FREEZE='08901082ea9fe215801edd3a24a6b73e7101f5d1';TREE='fc9191c95cfb7802ee98df59498bd2d10da251b3';FOLDER_TREE='89a565f1a0e6ea9aa6f6106d53edf6131ab4a138'
OLD_SOURCE='ci/docx-formal-xctest-layered-draft';OLD_OUTER='ci/docx-formal-xctest-layered-outer-draft';OLD_OUTER_TREE='cced2f80a141a62efe23aa97bb60954196c1044a'
ACT='4f54873f510411655525e1f1db2971ea2b2c0bad';ACT_TREE='f815abdfab067dc8dbfa8066f34682245c890751';PARENT='508edc0068e8db6e8162fa4e860a031818e2b64e';PARENT_TREE='8f8b3814859aafcf20f296df8c4d4e57000b2cc7'
OLD='.github/workflows/duo-docx-formal-xctest-layered-v1.yml';OLD_SHA='4bd51ef960647c8940d6461967b4510f9d98893bd00d36ba68c0c77ee6be8f14';OLD_MESSAGE='Diagnose exact standalone DOCX XCTest admission layers [duo-docx-formal-xctest-layered-v1]'
NEW='.github/workflows/duo-docx-formal-xctest-lines-v1.yml';MESSAGE='Localize exact standalone DOCX XCTest source diagnostic lines [duo-docx-formal-xctest-lines-v1]'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml');DEPTH=1024
STATIC='DOCX LINE EXACT SOURCE AND OFFLINE TESTS VERIFIED';SDK='DOCX LINE EXACT SDK ADMITTED'
FILES=('README.md','generate.py','execute.py','test_generate.py')
PINS={'README.md':'c187756628dbe85bd990edafe2920de619421d8765861b271de62cd39a58f253','probe.py':'24abdd262610e1298f052161eb920f115065f241ce46a256a8113fc12318cee1','test_probe.py':'5654b4e2e74b85572fc06a454725a80713ac882d0e4cdc82692dd7452b369774'}
OWN={'README.md': 'd6a27520a4e9a9e169d3e7cf304c375bf0b85274dd9bb7ba07bc9e88282e2c90', 'execute.py': '1507f65cbea8e11b41705deb049fd40658713fc7f99b1e90f2d948f4d5858147', 'test_generate.py': 'ada16237f9a2e88c15c2e74d9be8a7c431d9467a6c9ad2cf9db60f225267c197'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,stderr=sp.DEVNULL)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular pinned path')
 return git(repo,'show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact previous workflow anchor');return t.replace(a,b)
def prior(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact complete parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'unchanged previous actual workflow and unique successor')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior actual one-file activation')
 need(not git(repo,'diff','--name-status',BASE,parent,'--',*PROD),'formal product unchanged')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact actual prior YAML')
 t=raw.decode();block=t.split("          cat > \"$work/inputs\" <<'PINS'\n",1)[1].split('\n          PINS',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact inherited pin');pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git(repo,'rev-list','--count',r+'..'+ACT)) and f'git merge-base --is-ancestor {r} HEAD' in t,'exact inherited count');refs[r]=git(repo,'rev-parse',r+'^{tree}').decode().strip()
 trees=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==12 and len(refs)==9 and trees==refs,'exact previous input/ancestry inventory')
 for r,h in ((ACT,ACT_TREE),(PARENT,PARENT_TREE),(FREEZE,TREE)):
  need(r not in refs,'unique added ancestry');refs[r]=h
 counts={}
 for r,h in refs.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==h,'exact immutable source/actual tree');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<DEPTH and max(counts.values())>512,'exact bounded natural reserve')
 need(row(repo,parent,SOURCE)=='040000 tree '+FOLDER_TREE+'\t'+SOURCE and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'exact source package')
 need(row(repo,parent,OLD_OUTER)=='040000 tree '+OLD_OUTER_TREE+'\t'+OLD_OUTER and row(repo,parent,OLD_OUTER)==row(repo,PARENT,OLD_OUTER),'unchanged actual prior outer')
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in PINS},'exact source inventory')
 for n,h in PINS.items():
  p=SOURCE+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact new source pin');pins[p]=h
 need(OLD not in pins,'exact inherited path unique');pins[OLD]=OLD_SHA
 return t,pins,refs,counts
def inputs(repo,parent):
 t,pins,refs,counts=prior(repo,parent);own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact own source inventory')
 for p in own:
  h=sha(blob(repo,parent,p));n=Path(p).name;need(p not in pins and (n=='generate.py' or h==OWN[n]),'exact own outer pin');pins[p]=h
 need(len(pins)==20 and len(refs)==12,'exact input and ancestor inventory')
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip()
def transform(t,pins,refs,counts,ci,oldci,parent):
 a="          cat > \"$work/inputs\" <<'PINS'\n";b='          PINS\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          git cat-file -e ');end=head.index('          git ls-tree -r HEAD -- '+OLD_SOURCE,start)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 guards+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 head=head[:start]+guards+head[end:]
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2)
 head=once(head,"github.event.before == '"+PARENT+"'","github.event.before == '"+parent+"'")
 head=once(head,'          test "$(git show -s --format=%P HEAD)" = "'+PARENT+'"','          test "$(git show -s --format=%P HEAD)" = "'+parent+'"')
 head=once(head,'name: Exact standalone DOCX XCTest layered admission V1','name: Exact standalone DOCX XCTest diagnostic line localization V1')
 head=once(head,'Exact no-sign no-upload standalone source and five diagnostic layers','Exact no-sign no-upload standalone error localization')
 head=once(head,'DOCX LAYERED %s BLOCKED','DOCX LINE %s BLOCKED')
 head=once(head,'docx-xctest-layered.XXXXXXXX','docx-xctest-lines.XXXXXXXX')
 tail=once(tail,OLD_OUTER+'/execute.py',DIR+'/execute.py',2)
 text=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 need('--depth=1024' in text and 'timeout-minutes: 12' in text and text.count(DIR+'/execute.py --source')==1 and text.count(DIR+'/execute.py --layers')==1,'one exact bounded source and diagnostic')
 return text
def render(repo,parent):return transform(*inputs(repo,parent),parent)
def verify(repo,parent,head):
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct successor')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent).encode(),'exact sole workflow addition')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DOCX LINE OUTER SCOPE OK')
 else:sys.stdout.write(render(a.repo,a.parent))
