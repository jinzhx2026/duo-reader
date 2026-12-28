"""Exact dormant DOCX search path outer, no sign/upload/native."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/docx-xctest-searchpath-outer-draft';SOURCE='ci/docx-xctest-searchpath-draft'
FREEZE='2093ce7d49fa96cd19a998ffdcbfea2fc61714cc';TREE='8bbe2c8a0aff410b76b4abde095ebc9c1e55ebcb';FOLDER_TREE='c633d100d437b759f4b8862f09e6ff4ae06c769d'
OLD_SOURCE='ci/docx-formal-xctest-assertions-draft';OLD_OUTER='ci/docx-formal-xctest-assertions-outer-draft';OLD_OUTER_TREE='0b908bbf3ffee22a14247fa958c536bcbea09df6'
ACT='58ea9b8f2f5b8d9340d68fe45a81f6f86f12c0e6';ACT_TREE='0ffba2b03510722d0b2aa783673969c9aca0f920';PARENT='986c4868a70b2c26a0300234baf1a434f9b3ccbe';PARENT_TREE='d29a73f842146576473e931ae66f2efeb02ba4a1'
OLD='.github/workflows/duo-docx-formal-xctest-assertions-v1.yml';OLD_SHA='7db53db7e94f7829123d8bf5d07981328498e0512a3129ca278471a7cc6a84c7';OLD_MESSAGE='Diagnose exact standalone XCTest assertion namespace [duo-docx-formal-xctest-assertions-v1]'
NEW='.github/workflows/duo-docx-xctest-searchpath-v1.yml';MESSAGE='Discover exact effective XCTest Swift import path [duo-docx-xctest-searchpath-v1]'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml');DEPTH=1024
STATIC='DOCX SEARCHPATH EXACT SOURCE AND OFFLINE TESTS VERIFIED';SDK='DOCX SEARCHPATH EXACT SDK ADMITTED'
DOC='6b5739b5507c65f61b8d229c3eeec6f239895315';DOC_TREE='3b53595aa308c4995cda0015e0fb30c14da7d197';NOTE='docs/testing/DUO_273_PARALLEL_CHECKPOINT_20261228_1235.md';NOTE_SHA='bd42f2252fdbaea79ccbb7f55b8803b133b59954ea2d8b1ed654617f3ebdba46'
HIST_RUN='ci/docx-anchor-native-draft/run.sh';HIST='8fe7590adc0fdedff1262916dce9e0383658c656';HIST_RUN_SHA='0433bc6adc6843c9944d0feeda478d8a6a80e839190ac0be3b53909d3770eeb4'
FILES=('README.md','generate.py','execute.py','test_generate.py')
PINS={'README.md':'7753f2c2632628fe5978a1197ce7ff9670e996e7298fe21a19df902a7fb04e73','probe.py':'c2421d5386e973ebe58d0829f68d542cf25e77231e61685d74d2afb57e30ee5a','test_probe.py':'d2d9aaf3214c1808588f0ca195c41125ac690380192adf68d33f9fcc39ccac43'}
OWN={'README.md': 'aa6a46a41b60a060d81b4bed4da34e450246a1309e6d2cc55dbe4b1e1bc554e9', 'execute.py': '3c39529d656b4371febf619211584f561c616c6327559e4cd4387b17dc16b6bf', 'test_generate.py': 'f2e90522f1a9e286b4ac5cd1409dc71ffa088dd005e164992ba6caa73ab27b40'}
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
 note=blob(repo,DOC,NOTE);need(sha(note)==NOTE_SHA and b'52234286708' in note and b'missing-symbol' in note and b'member-not-found' in note,'exact actual assertion terminal public evidence')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact actual prior YAML')
 t=raw.decode();block=t.split("          cat > \"$work/inputs\" <<'PINS'\n",1)[1].split('\n          PINS',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact inherited pin');pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git(repo,'rev-list','--count',r+'..'+ACT)) and f'git merge-base --is-ancestor {r} HEAD' in t,'exact inherited count');refs[r]=git(repo,'rev-parse',r+'^{tree}').decode().strip()
 trees=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==29 and len(refs)==16 and trees==refs,'exact previous input/ancestry inventory')
 for r,h in ((ACT,ACT_TREE),(PARENT,PARENT_TREE),(DOC,DOC_TREE),(FREEZE,TREE)):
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
 need(OLD not in pins and pins.get(HIST_RUN)==HIST_RUN_SHA and sha(blob(repo,HIST,HIST_RUN))==HIST_RUN_SHA,'exact inherited actual hosted context');pins[OLD]=OLD_SHA
 return t,pins,refs,counts
def inputs(repo,parent):
 t,pins,refs,counts=prior(repo,parent);own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact own source inventory')
 for p in own:
  h=sha(blob(repo,parent,p));n=Path(p).name;need(p not in pins and (n=='generate.py' or h==OWN[n]),'exact own outer pin');pins[p]=h
 need(len(pins)==37 and len(refs)==20,'exact input and ancestor inventory')
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip(),git(repo,'rev-parse',parent+'^{tree}').decode().strip()
def transform(t,pins,refs,counts,ci,oldci,parent_tree,parent):
 a="          cat > \"$work/inputs\" <<'PINS'\n";b='          PINS\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          git cat-file -e ');end=head.index('          test "$(git show b9dea682c8bf1439e1382b6195a6649c88aea734:',start)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 guards+=f'          test "$(git show {DOC}:{NOTE} | shasum -a 256 | cut -d\' \' -f1)" = "{NOTE_SHA}"\n'
 guards+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 head=head[:start]+guards+head[end:]
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2)
 head=once(head,"github.event.before == '"+PARENT+"'","github.event.before == '"+parent+"'")
 head=once(head,'          test "$(git show -s --format=%P HEAD)" = "'+PARENT+'"','          test "$(git show -s --format=%P HEAD)" = "'+parent+'"')
 head=once(head,'          test "$(git rev-parse HEAD^^{tree})" = "'+PARENT_TREE+'"','          test "$(git rev-parse HEAD^^{tree})" = "'+parent_tree+'"')
 head=once(head,'name: Exact standalone XCTest assertion namespace V1','name: Exact XCTest effective Swift import path discovery V1')
 head=once(head,'Exact no-sign no-upload assertion namespace probes','Exact no-sign no-upload effective test settings and conditional comparison')
 head=once(head,'DOCX ASSERTION %s BLOCKED','DOCX SEARCHPATH %s BLOCKED')
 head=once(head,'docx-xctest-assertions.XXXXXXXX','docx-xctest-searchpath.XXXXXXXX')
 head=once(head,'DOCX ASSERTION EPHEMERAL SCRATCH RETAINED','DOCX SEARCHPATH EPHEMERAL SCRATCH RETAINED')
 head=once(head,'DOCX ASSERTION CLEANUP NOT CONFIRMED SCRATCH RETAINED','DOCX SEARCHPATH CLEANUP NOT CONFIRMED SCRATCH RETAINED')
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
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DOCX SEARCHPATH OUTER SCOPE OK')
 else:sys.stdout.write(render(a.repo,a.parent))
