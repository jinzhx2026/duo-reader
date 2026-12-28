"""Exact dormant DOCX search path outer, no sign/upload/native."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/docx-renamed-searchpath-outer-draft';SOURCE='ci/docx-renamed-with-searchpath-draft'
FREEZE='ac6ab53c138dc31805d4d9f4640ddb394a837c2e';TREE='2f8d2acf8caaa6ddd55dfd29c0031f2ca6722dd1';FOLDER_TREE='4d03b18f95d5ce0e2dd4d17522520c624c30d18e'
OLD_SOURCE='ci/docx-xctest-searchpath-draft';OLD_OUTER='ci/docx-xctest-searchpath-outer-draft';OLD_OUTER_TREE='47b88d14c549a5e333c8644930cb935c5bf9007b'
ACT='b88a75205f0b3428f4be8b347888adf50d58574e';ACT_TREE='290c43575326e13567dfbc7e2cedb44049a98638';PARENT='5d5f349fd361111dc54e97bf979dc102f73f5a31';PARENT_TREE='f30b31e4cb23435cad5b8e2ad58d8af90f586d62'
OLD='.github/workflows/duo-docx-xctest-searchpath-v1.yml';OLD_SHA='107c975948973369ec7239dbffe4712ad05d4de381bfe3e5f9eaa6a8ecb2737c';OLD_MESSAGE='Discover exact effective XCTest Swift import path [duo-docx-xctest-searchpath-v1]'
NEW='.github/workflows/duo-docx-renamed-searchpath-v1.yml';MESSAGE='Typecheck exact renamed DOCX driver with verified XCTest include [duo-docx-renamed-searchpath-v1]'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml');DEPTH=1024
STATIC='DOCX RENAMED EXACT SOURCE AND OFFLINE TESTS VERIFIED';SDK='DOCX RENAMED EXACT SDK ADMITTED'
DOC='d2a76b186016f0bd32ede5d92fe9a742e3167901';DOC_TREE='5f2b886a726b5ff6b5bd31e9bf916d2b65750a73';NOTE='docs/testing/DUO_273_PARALLEL_CHECKPOINT_20261228_1235.md';NOTE_SHA='d35d8edf3b79981b38ad0a23b6ed9fdb50a51b9f69bccffde82745e79d48d76e'
HIST_RUN='ci/docx-anchor-native-draft/run.sh';HIST='8fe7590adc0fdedff1262916dce9e0383658c656';HIST_RUN_SHA='0433bc6adc6843c9944d0feeda478d8a6a80e839190ac0be3b53909d3770eeb4'
FILES=('README.md','generate.py','execute.py','test_generate.py')
PINS={'README.md':'a68f8da11c2e1534500c4843e743dab5fd7ef75f79824c31f75fe7de2bccfb15','probe.py':'b613f5a858d32d90839d6e12376c0a2bc8feedd3a82f8240cbca9bbd56f0894a','test_probe.py':'e8e191fdf7867955f48976081083d461ae20b32274e159495255b622f43c48d9'}
OWN={'README.md': 'da6a58528d4ae241c866dcc7ba18f99676e8d8786928414039dbbfad3d7e14a3', 'execute.py': '04d0af8d70147823e1f9803bcda2bcf3dc44f51a1aee7154cfae36e23cc04543', 'test_generate.py': '3d6035e288d4d294ff208a82f8d11130d923c9ca51589548214d30f08edd4adb'}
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
 note=blob(repo,DOC,NOTE);need(sha(note)==NOTE_SHA and b'52236473877' in note and b'reported=1' in note and b'compatible=1' in note,'exact actual assertion terminal public evidence')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact actual prior YAML')
 t=raw.decode();block=t.split("          cat > \"$work/inputs\" <<'PINS'\n",1)[1].split('\n          PINS',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact inherited pin');pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git(repo,'rev-list','--count',r+'..'+ACT)) and f'git merge-base --is-ancestor {r} HEAD' in t,'exact inherited count');refs[r]=git(repo,'rev-parse',r+'^{tree}').decode().strip()
 trees=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==37 and len(refs)==20 and trees==refs,'exact previous input/ancestry inventory')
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
 need(len(pins)==45 and len(refs)==24,'exact input and ancestor inventory')
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip(),git(repo,'rev-parse',parent+'^{tree}').decode().strip()
def transform(t,pins,refs,counts,ci,oldci,parent_tree,parent):
 a="          cat > \"$work/inputs\" <<'PINS'\n";b='          PINS\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          git cat-file -e ');end=head.index('          test "$(git show 6b5739b5507c65f61b8d229c3eeec6f239895315:',start)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 guards+=f'          test "$(git show {DOC}:{NOTE} | shasum -a 256 | cut -d\' \' -f1)" = "{NOTE_SHA}"\n'
 guards+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 head=head[:start]+guards+head[end:]
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2)
 head=once(head,"github.event.before == '"+PARENT+"'","github.event.before == '"+parent+"'")
 head=once(head,'          test "$(git show -s --format=%P HEAD)" = "'+PARENT+'"','          test "$(git show -s --format=%P HEAD)" = "'+parent+'"')
 head=once(head,'          test "$(git rev-parse HEAD^^{tree})" = "'+PARENT_TREE+'"','          test "$(git rev-parse HEAD^^{tree})" = "'+parent_tree+'"')
 head=once(head,'name: Exact XCTest effective Swift import path discovery V1','name: Exact full renamed DOCX XCTest source typecheck V1')
 head=once(head,'Exact no-sign no-upload effective test settings and conditional comparison','Exact full renamed source typecheck after verified same-host path')
 head=once(head,'DOCX SEARCHPATH %s BLOCKED','DOCX RENAMED %s BLOCKED')
 head=once(head,'docx-xctest-searchpath.XXXXXXXX','docx-renamed-searchpath.XXXXXXXX')
 head=once(head,'DOCX SEARCHPATH EPHEMERAL SCRATCH RETAINED','DOCX RENAMED EPHEMERAL SCRATCH RETAINED')
 head=once(head,'DOCX SEARCHPATH CLEANUP NOT CONFIRMED SCRATCH RETAINED','DOCX RENAMED CLEANUP NOT CONFIRMED SCRATCH RETAINED')
 head=once(head,'          set -euo pipefail\n','          set -euo pipefail\n          deadline="$(python3 -I -B -c \'import time; print(time.monotonic()+720)\')"\n')
 head=once(head,'python3 -I -B - "$GITHUB_SHA"','python3 -I -B - "$GITHUB_SHA" "$deadline"')
 head=once(head,'          import os,signal,subprocess as sp,sys','          import os,signal,subprocess as sp,sys,math,time\n          deadline=float(sys.argv[2]); remaining=deadline-time.monotonic()\n          if not math.isfinite(deadline) or not 708<=remaining<=720: raise SystemExit(1)')
 tail=once(tail,OLD_OUTER+'/execute.py',DIR+'/execute.py',2)
 tail=once(tail,'"$PWD" >&3','"$PWD" --deadline "$deadline" >&3',2)
 text=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 need('--depth=1024' in text and 'timeout-minutes: 12' in text and text.count(DIR+'/execute.py --source')==1 and text.count(DIR+'/execute.py --layers')==1,'one exact bounded source and diagnostic')
 return text
def render(repo,parent):return transform(*inputs(repo,parent),parent)
def verify(repo,parent,head):
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct successor')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent).encode(),'exact sole workflow addition')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DOCX RENAMED OUTER SCOPE OK')
 else:sys.stdout.write(render(a.repo,a.parent))
