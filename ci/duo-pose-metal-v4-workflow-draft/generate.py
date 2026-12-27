"""Unique exact Duo Metal compiler remedy v4 outer, no native."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='d428928c758b8cdac95a9593de473a4637b30d48';TREE='556bba848003a2148abe34c97e4c059467c84035';PREV='4032576a8d23b897032360fac059c38f5e61d1d3'
FREEZE='7751f0aae46023e1e939c38a228b8c9d0ad16fb9';FREEZE_TREE='0ed0d31096b0fc05246bc182d25ef60551c69f40'
OLD='.github/workflows/duo-native-pose-mapping-afterboot-retry-d09.yml';OLD_SHA='e2216d39cf9fe99d3b43c331cc26ce1027c1a606fc3104be864809e72417a7cb'
OLD_MESSAGE='Observe actual native Duo pose with one strict after-boot inventory timeout retry [duo-native-pose-mapping-afterboot-retry]'
NEW='.github/workflows/duo-native-pose-mapping-metal-v4-d09.yml';MESSAGE='Observe actual native Duo pose after conditional exact Metal compiler component remediation [duo-native-pose-mapping-metal-v4]'
DIR='ci/duo-pose-metal-v4-workflow-draft';SOURCE='ci/duo-pose-metal-toolchain-draft';FILES=('README.md','generate.py','test_generate.py')
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DRAFTS=('ci/duo-pose-mapping-preflight-draft','ci/duo-pose-runtime-install-draft','ci/duo-pose-runtime-install-workflow-draft','ci/duo-pose-mapping-diagnostic-draft', 'ci/exact-uuid-cleanup-v2-draft','ci/duo-pose-afterboot-retry-draft','ci/duo-pose-afterboot-retry-workflow-draft')
# Root binds only exact official sibling freeze; an unbound draft cannot render.
PINS={'ci/duo-pose-metal-toolchain-draft/README.md': '9bcea6409e510f32b5ec706a9abade78b785aeaa360497e8a0e2f550e26dfaff', 'ci/duo-pose-metal-toolchain-draft/diagnostic.py': '83fceb74fd34aceaaf9528e8ead3118b52cf4e057146fb027a7fefac1544dbf1', 'ci/duo-pose-metal-toolchain-draft/run.py': '337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05', 'ci/duo-pose-metal-toolchain-draft/test_metal.py': 'b6df5aad0ade675aed1594ffe69e844e137f4e4f255dab4b06d88564ac311740'}
JOB_MINUTES=66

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
 need(re.fullmatch(r'[a-f0-9]{40}',FREEZE) and re.fullmatch(r'[a-f0-9]{40}',FREEZE_TREE) and PINS,'official v4 source not yet bound')
 need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full exact history')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'prior/current activation drift')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior Metal-build failure activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior activation scope')
 for ref,tree in ((ACT,TREE),(FREEZE,FREEZE_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact reviewed historical tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 git(repo,'merge-base','--is-ancestor',ACT,FREEZE)
 for p in (*PROD,*DRAFTS):need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged pose source tree '+p)
 need(row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'exact official v4 source tree')
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact prior workflow bytes');text=raw.decode();pins={}
 block=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S)[1]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
 need(len(pins)==60,'exact prior input inventory');pins[OLD]=OLD_SHA
 for p,h in PINS.items():need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact v4 source pin '+p);pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())==set(PINS),'exact new source inventory')
 rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact outer inventory')
 for n in FILES:p=DIR+'/'+n;pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 refs=re.findall(r'HEAD~\d+\)" = "([a-f0-9]{40})"',text);need(len(refs)==17 and len(set(refs))==17,'exact prior ancestor inventory');refs.extend((ACT,FREEZE));need(len(set(refs))==19,'distinct added ancestors')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
 text=once(text,PREV,parent,3);text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE,2)
 text=once(text,'name: D09 native Duo pose with one strict after-boot inventory retry (diagnostic only)','name: D09 native Duo pose with conditional Metal compiler remedy V4 (diagnostic only)')
 text=once(text,'timeout-minutes: 53',f'timeout-minutes: {JOB_MINUTES}')
 text=text.replace('duo-pose-afterboot-retry-transfer-','duo-pose-metal-v4-transfer-').replace('duo-pose-afterboot-retry.XXXXXXXX','duo-pose-metal-v4.XXXXXXXX')
 text=once(text,'          trap \'cd /; rm -rf -- "$temp"\' EXIT\n          cd "$temp"','          temp=$(cd "$temp" && pwd -P)\n          test -d "$temp" && test ! -L "$temp"\n          chmod 700 "$temp"\n          export TMPDIR="$temp"\n          trap \'cd /; rm -rf -- "$temp"\' EXIT\n          cd "$temp"\n          test "$(pwd -P)" = "$TMPDIR"')
 text=once(text,'name: d09-duo-native-pose-mapping-afterboot-retry-','name: d09-duo-native-pose-mapping-metal-v4-')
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
  t=once(t,'          test -z "$(git status --short --untracked-files=all)"',f'          python3 -I -B {SOURCE}/run.py check 3>&-\n          python3 -B {SOURCE}/test_metal.py "$PWD" -q 3>&-\n          test -z "$(git status --short --untracked-files=all)"')
  t=once(t,'ci/duo-pose-afterboot-retry-draft/run.py run 3>&-',SOURCE+'/run.py run 3>&-')
  t=once(t,'"kind":"duo-native-pose-mapping-afterboot-retry-v3"','"kind":"duo-native-pose-mapping-metal-toolchain-v4","metalInitialStatus":"unknown","metalInstallAttempted":None,"metalPostStatus":"unknown","metalReady":False')
  return t
 start=text.index('          phase=POSE_SOURCE\n');text=text[:start]+tail_transform(text[start:])
 need(text.count(SOURCE+'/run.py run 3>&-')==1 and 'export TMPDIR="$temp"' in text and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'host_hardened.py 3>&-' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text and 'downloadComponent' not in text,'same diagnostic-only route with strict v4 remedy')
 oldtail=raw.decode().split('          phase=POSE_SOURCE\n',1)[1].replace('duo-pose-afterboot-retry-transfer-','duo-pose-metal-v4-transfer-').replace('name: d09-duo-native-pose-mapping-afterboot-retry-','name: d09-duo-native-pose-mapping-metal-v4-')
 need(text.split('          phase=POSE_SOURCE\n',1)[1]==tail_transform(oldtail),'unrelated native/transport gate drift')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact child scope/bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POSE_METAL_V4_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
