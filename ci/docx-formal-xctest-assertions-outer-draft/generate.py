"""Exact dormant DOCX assertion namespace outer, no sign/upload/native."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/docx-formal-xctest-assertions-outer-draft';SOURCE='ci/docx-formal-xctest-assertions-draft'
FREEZE='fb56b901737e46cb025fb8991ad2921340a34fd8';TREE='0d6d90f22a5405b5d7efbbda281a337b0e495c6b';FOLDER_TREE='c0d7f2419d3f603e685db20cc694722ce061df43'
OLD_SOURCE='ci/docx-formal-xctest-lines-draft';OLD_OUTER='ci/docx-formal-xctest-lines-outer-draft';OLD_OUTER_TREE='5312826be843cd90f73f05aacdcfb3b46962af94'
ACT='67200479f13fc18cedd5efee424b423bb02fb54e';ACT_TREE='ffc6bcc5d7cfca6249c513d5fbdcd29c5f11415b';PARENT='f821136ba2e7f30f6ac5dce52825c84aa1ebcd0a';PARENT_TREE='6ac0fccd5f60d60cd884d66ce05c05fdb5557db5'
OLD='.github/workflows/duo-docx-formal-xctest-lines-v2.yml';OLD_SHA='be4b20f3f984b155121b14a956349fd272542ea6a10669610b31dfd81cd04c7a';OLD_MESSAGE='Reapply exact DOCX diagnostic localization on standard public Mac [duo-docx-formal-xctest-lines-v2]'
NEW='.github/workflows/duo-docx-formal-xctest-assertions-v1.yml';MESSAGE='Diagnose exact standalone XCTest assertion namespace [duo-docx-formal-xctest-assertions-v1]'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml');DEPTH=1024
STATIC='DOCX ASSERTION EXACT SOURCE AND OFFLINE TESTS VERIFIED';SDK='DOCX ASSERTION EXACT SDK ADMITTED'
DOC='b9dea682c8bf1439e1382b6195a6649c88aea734';DOC_TREE='a2da7b57fdeb36a8f2c849dc8f1c8a696052a35f';NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='e592513fb654281a691dd1b1c0dc2f27aa11e981a412737b2a19981621f30994'
HIST_RUN='ci/docx-anchor-native-draft/run.sh';HIST='8fe7590adc0fdedff1262916dce9e0383658c656';HIST_RUN_SHA='0433bc6adc6843c9944d0feeda478d8a6a80e839190ac0be3b53909d3770eeb4'
FILES=('README.md','generate.py','execute.py','test_generate.py')
PINS={'README.md':'473dce5648242783996534351c7175102184357bc238402784728cf36c3e30f8','probe.py':'1a5d9acffb92b715db59dfd9296554aae42f966495114ff090e1848f5e7f8110','test_probe.py':'3df3dbc380344f7a782fe1240d3177af7824e119050393758c0244946608e087'}
OWN={'README.md': 'f38ecbbcdb66d958c65dcf5f0ff31111bd46dafc0f259410235e20d4330cb583', 'execute.py': '1ae6d267e1ce58c12f987699150a78599f3f1a713a38668c745f7f8aa2811e95', 'test_generate.py': '78855e42b4a82ccd546d39febe08bba10d9b661e5b9e84b32f1d5583e41db2dd'}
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
 note=blob(repo,DOC,NOTE);need(sha(note)==NOTE_SHA and b'52231731617' in note and '39 个公开源码诊断位置'.encode() in note,'exact actual V2 public terminal evidence')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact actual prior YAML')
 t=raw.decode();block=t.split("          cat > \"$work/inputs\" <<'PINS'\n",1)[1].split('\n          PINS',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact inherited pin');pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git(repo,'rev-list','--count',r+'..'+ACT)) and f'git merge-base --is-ancestor {r} HEAD' in t,'exact inherited count');refs[r]=git(repo,'rev-parse',r+'^{tree}').decode().strip()
 trees=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==20 and len(refs)==12 and trees==refs,'exact previous input/ancestry inventory')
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
 need(OLD not in pins and HIST_RUN not in pins and sha(blob(repo,parent,HIST_RUN))==sha(blob(repo,HIST,HIST_RUN))==HIST_RUN_SHA,'exact inherited path/actual hosted context');pins[OLD]=OLD_SHA;pins[HIST_RUN]=HIST_RUN_SHA
 return t,pins,refs,counts
def inputs(repo,parent):
 t,pins,refs,counts=prior(repo,parent);own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact own source inventory')
 for p in own:
  h=sha(blob(repo,parent,p));n=Path(p).name;need(p not in pins and (n=='generate.py' or h==OWN[n]),'exact own outer pin');pins[p]=h
 need(len(pins)==29 and len(refs)==16,'exact input and ancestor inventory')
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip(),git(repo,'rev-parse',parent+'^{tree}').decode().strip()
def transform(t,pins,refs,counts,ci,oldci,parent_tree,parent):
 a="          cat > \"$work/inputs\" <<'PINS'\n";b='          PINS\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          git cat-file -e ');end=head.index('          git ls-tree -r HEAD -- '+OLD_SOURCE,start)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 guards+=f'          test "$(git show {DOC}:{NOTE} | shasum -a 256 | cut -d\' \' -f1)" = "{NOTE_SHA}"\n'
 guards+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 head=head[:start]+guards+head[end:]
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2)
 head=once(head,"github.event.before == '"+PARENT+"'","github.event.before == '"+parent+"'")
 head=once(head,'          test "$(git show -s --format=%P HEAD)" = "'+PARENT+'"','          test "$(git show -s --format=%P HEAD)" = "'+parent+'"')
 head=once(head,'          test "$(git rev-parse HEAD^^{tree})" = "'+PARENT_TREE+'"','          test "$(git rev-parse HEAD^^{tree})" = "'+parent_tree+'"')
 head=once(head,'name: Exact standalone DOCX XCTest diagnostic line localization V2','name: Exact standalone XCTest assertion namespace V1')
 head=once(head,'Exact no-sign no-upload standalone error localization','Exact no-sign no-upload assertion namespace probes')
 head=once(head,'DOCX LINE %s BLOCKED','DOCX ASSERTION %s BLOCKED')
 head=once(head,'docx-xctest-lines.XXXXXXXX','docx-xctest-assertions.XXXXXXXX')
 head=once(head,"          trap 'cd /; rm -rf -- \"$work\"' EXIT","          complete=0\n          trap 'if [[ \"$complete\" == 1 ]]; then printf \"DOCX ASSERTION EPHEMERAL SCRATCH RETAINED\\n\" >&3; else printf \"DOCX ASSERTION CLEANUP NOT CONFIRMED SCRATCH RETAINED\\n\" >&3; fi' EXIT")
 old_fetch="          except sp.TimeoutExpired:\n              os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=5);raise SystemExit(1)"
 direct='def stop_direct(p):\n # No group signal or descendant-cleanup claim. Direct child is unreaped\n # and freshly observed twice; uncertainty, exited/ESRCH or no API blocks.\n try:\n  flags=os.WEXITED|os.WNOHANG|os.WNOWAIT\n  def live():\n   x=os.waitid(os.P_PID,p.pid,flags)\n   return x is None or x.si_pid==0\n  if type(p.pid) is int and p.pid>0 and live():\n   if os.getpgid(p.pid)==p.pid and os.getsid(p.pid)==p.pid and live():\n    try:p.kill()\n    except ProcessLookupError:pass\n except (AttributeError,OSError,ValueError,TypeError,NotImplementedError):pass\n # Only the known direct child is reaped, within the old five-second reserve.\n # Never claim descendants gone; caller always blocks rather than progressing.\n try:p.wait(timeout=5)\n except (sp.TimeoutExpired,OSError):pass\n'
 helper=''.join('          '+line+'\n' for line in direct.rstrip('\n').splitlines())
 head=once(head,'          p=sp.Popen([',helper+'          p=sp.Popen([')
 head=once(head,old_fetch,"          except sp.TimeoutExpired:\n              stop_direct(p);raise SystemExit(1)")
 tail=once(tail,OLD_OUTER+'/execute.py',DIR+'/execute.py',2)
 tail=once(tail,'          python3 -I -B '+DIR+'/execute.py --layers "$PWD" >&3\n','          python3 -I -B '+DIR+'/execute.py --layers "$PWD" >&3\n          complete=1\n')
 text=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 need('--depth=1024' in text and 'timeout-minutes: 12' in text and text.count(DIR+'/execute.py --source')==1 and text.count(DIR+'/execute.py --layers')==1,'one exact bounded source and diagnostic')
 return text
def render(repo,parent):return transform(*inputs(repo,parent),parent)
def verify(repo,parent,head):
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct successor')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent).encode(),'exact sole workflow addition')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DOCX ASSERTION OUTER SCOPE OK')
 else:sys.stdout.write(render(a.repo,a.parent))
