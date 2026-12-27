"""Unique exact Duo after-boot inventory timeout remedy outer, no native."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='7d5962d20e9ff3260c387a16245b8f71bd44d2b0';TREE='7392b4e8f3d6cc57d2e4dad363722e367f3c2fd2';PREV='3f791f59cf883df2e0e811c6dc130885fc9b0254'
FREEZE='9fa185f46f262776da22faec6cbe62d9a0375069';FREEZE_TREE='c43b62f38400ceef5674100239debd16bee65011'
OLD='.github/workflows/duo-native-pose-mapping-runtime-install-d09.yml';OLD_SHA='972c504d9d72aa8fdf7ff125776fd16bb7d92f9126da96da4baf00b96e4dac13'
OLD_MESSAGE='Observe actual native Duo pose after conditional exact iOS 27.3 runtime installation [duo-native-pose-mapping-runtime-install]'
NEW='.github/workflows/duo-native-pose-mapping-afterboot-retry-d09.yml';MESSAGE='Observe actual native Duo pose with one strict after-boot inventory timeout retry [duo-native-pose-mapping-afterboot-retry]'
DIR='ci/duo-pose-afterboot-retry-workflow-draft';SOURCE='ci/duo-pose-afterboot-retry-draft';FILES=('README.md','generate.py','test_generate.py')
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DRAFTS=('ci/duo-pose-mapping-preflight-draft','ci/duo-pose-runtime-install-draft','ci/duo-pose-runtime-install-workflow-draft','ci/duo-pose-mapping-diagnostic-draft','ci/exact-uuid-cleanup-v2-draft')
PINS={SOURCE+'/README.md':'7aeb99e3f1df790d08a22d5d10fddee34758b7f97832d7c6ad7f5e3761a5a8b3',SOURCE+'/diagnostic.py':'a2d8c48bb6ceab649621eaa2ca0626c373a59e8468493550baa63ba8b4420462',SOURCE+'/run.py':'9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b',SOURCE+'/test_retry.py':'27f85719d71ed8423311a88c3e7d9654842bf7c8709024bf03010e1396b9c74b'}
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p);return git(repo,'show',ref+':'+p)
def once(text,a,b,n=1):need(text.count(a)==n,'exact template anchor '+a[:80]);return text.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full exact history')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'prior/current activation drift')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior after-boot timeout activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior activation scope')
 for ref,tree in ((ACT,TREE),(FREEZE,FREEZE_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact reviewed historical tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 git(repo,'merge-base','--is-ancestor',ACT,FREEZE)
 for p in (*PROD,*DRAFTS):need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged pose source tree '+p)
 need(row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'exact official v3 source tree')
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact prior workflow bytes');text=raw.decode();pins={}
 block=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S)[1]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
 need(len(pins)==52,'exact prior input inventory');pins[OLD]=OLD_SHA
 for p,h in PINS.items():need(p not in pins and sha(blob(repo,parent,p))==h,'exact v3 source pin '+p);pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())==set(PINS),'exact new source inventory')
 rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact outer inventory')
 for n in FILES:p=DIR+'/'+n;pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 refs=re.findall(r'HEAD~\d+\)" = "([a-f0-9]{40})"',text);need(len(refs)==15 and len(set(refs))==15,'exact prior ancestor inventory');refs.extend((ACT,FREEZE));need(len(set(refs))==17,'distinct added ancestors')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
 text=once(text,PREV,parent,3);text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE,2)
 text=once(text,'name: D09 native Duo pose with conditional exact iOS 27.3 runtime installation (diagnostic only)','name: D09 native Duo pose with one strict after-boot inventory retry (diagnostic only)')
 text=once(text,'timeout-minutes: 50','timeout-minutes: 53')
 text=text.replace('duo-pose-runtime-install-transfer-','duo-pose-afterboot-retry-transfer-').replace('duo-pose-runtime-install.XXXXXXXX','duo-pose-afterboot-retry.XXXXXXXX')
 text=once(text,'name: d09-duo-native-pose-mapping-runtime-install-','name: d09-duo-native-pose-mapping-afterboot-retry-')
 start=text.index('          test "$(git rev-parse --verify HEAD~');end=text.index('          test "$(git rev-parse e0afca',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for r,t in ((ACT,TREE),(FREEZE,FREEZE_TREE)):guards+=f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n'
 for line in text[start:end].splitlines():
  if re.match(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = ',line):guards+=line+'\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 text=text[:start]+guards+text[end:]
 text=once(text,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 def tail_transform(t):
  t=once(t,'          test -z "$(git status --short --untracked-files=all)"',f'          python3 -I -B {SOURCE}/run.py check 3>&-\n          python3 -B {SOURCE}/test_retry.py "$PWD" -q 3>&-\n          test -z "$(git status --short --untracked-files=all)"')
  t=once(t,'ci/duo-pose-runtime-install-draft/run.py run 3>&-',SOURCE+'/run.py run 3>&-')
  t=once(t,'"kind":"duo-native-pose-mapping-runtime-install-v2"','"kind":"duo-native-pose-mapping-afterboot-retry-v3","afterBootInventoryAttempts":None,"afterBootInventoryRetryAttempted":None,"afterBootInventoryTimeouts":None,"afterBootInventoryReady":False')
  return t
 start=text.index('          phase=POSE_SOURCE\n');text=text[:start]+tail_transform(text[start:])
 need(text.count(SOURCE+'/run.py run 3>&-')==1 and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'host_hardened.py 3>&-' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text,'same diagnostic-only route with strict v3 remedy')
 oldtail=raw.decode().split('          phase=POSE_SOURCE\n',1)[1].replace('duo-pose-runtime-install-transfer-','duo-pose-afterboot-retry-transfer-').replace('name: d09-duo-native-pose-mapping-runtime-install-','name: d09-duo-native-pose-mapping-afterboot-retry-')
 need(text.split('          phase=POSE_SOURCE\n',1)[1]==tail_transform(oldtail),'unrelated native/transport gate drift')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact child scope/bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POSE_AFTERBOOT_RETRY_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
