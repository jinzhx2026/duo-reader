"""Exact V6 Duo pose outer rebind; no native or workflow activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='207750b3958741bd0df1f4a4a2480ffc0af77223';TREE='01d95d29179ded9d04ba890a580d80e4eb63556d'
PREV='485c97396175a83a393fb9df8c0bab7ffebbdc7e';PREV_TREE='2be42f0175015997178daaa29d3e71a5284344ef'
SOURCE_FREEZE='93f6b67d9a9ee9bfeea0448705e29f5cc62c6638';SOURCE_TREE='b78802e9d6a3792751d0732aeaa7aa5832ab04bb'
OLD='.github/workflows/duo-native-pose-mapping-metal-v5-d09.yml';OLD_SHA='e2df20636d07bce0d1dd515d9828457f9757dbb4238c1640f6fdb63c83e9ad96'
OLD_MESSAGE='Observe actual native Duo pose with exact repeated Metal missing-tool prefix remedy [duo-native-pose-mapping-metal-v5]'
NEW='.github/workflows/duo-native-pose-mapping-io-v6-d09.yml';MESSAGE='Observe actual native Duo pose with one bounded 40-second IO enumeration [duo-native-pose-mapping-io-v6]'
DIR='ci/duo-pose-io-v6-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/duo-pose-query-window-v6-draft';OLD_SOURCE='ci/duo-pose-metal-prefix-v5-draft';OUTER='ci/duo-pose-metal-v5-workflow-draft'
SOURCE_SHA={'README.md':'a2a297ffac0b0d82842cb2c9de59954235c0ed5b5e144a04ca44adac2989fe6c','run.py':'215106d4476a08e9fd0cd62fe360b69ddd64bb37bf1dc7ba5566169dc442980e','diagnostic.py':'f5a215cc9560daac91942876aea22baa487ff6b1e72a036faebb86593d7ea04a','test_window.py':'c523d7ecdc3058b84b1c975b410d941e021e113f63a1c896a10ec97710b0fbb1'}
SOURCE_FILES=tuple(SOURCE_SHA)
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DRAFTS=('ci/duo-pose-mapping-preflight-draft','ci/duo-pose-mapping-diagnostic-draft','ci/duo-pose-mapping-workflow-draft','ci/duo-pose-mapping-reallocate-draft','ci/duo-pose-runtime-install-draft','ci/duo-pose-runtime-install-workflow-draft','ci/duo-pose-afterboot-retry-draft','ci/duo-pose-afterboot-retry-workflow-draft','ci/exact-uuid-cleanup-v2-draft','ci/duo-pose-metal-toolchain-draft','ci/duo-pose-metal-v4-workflow-draft','ci/duo-pose-metal-v4-reallocate-draft',OLD_SOURCE,OUTER)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p)
 return git(repo,'show',ref+':'+p)
def once(text,a,b,n=1):need(text.count(a)==n,'exact template anchor '+a[:80]);return text.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full exact history')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'prior workflow drift or duplicate successor')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior actual V5 activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior V5 activation scope')
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(SOURCE_FREEZE,SOURCE_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact reviewed historical tree');git(repo,'merge-base','--is-ancestor',r,parent)
 git(repo,'merge-base','--is-ancestor',ACT,SOURCE_FREEZE)
 need(not row(repo,ACT,SOURCE) and row(repo,parent,SOURCE)==row(repo,SOURCE_FREEZE,SOURCE),'exact V6 source freeze')
 for p in (*PROD,*DRAFTS):need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged pose source '+p)
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal source drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact previous V5 workflow bytes')
 text=raw.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S);need(len(blocks)==1,'exact prior input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
 need(len(pins)==80 and OLD not in pins,'exact original 80 pins');pins[OLD]=OLD_SHA
 rows=git(repo,'ls-tree','-r',SOURCE_FREEZE,'--',SOURCE).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==sorted(SOURCE+'/'+n for n in SOURCE_FILES) and all(r.startswith('100644 blob ') for r in rows),'exact new source inventory')
 for n in SOURCE_FILES:
  p=SOURCE+'/'+n;need(p not in pins,'new source overlap');need(sha(blob(repo,SOURCE_FREEZE,p))==SOURCE_SHA[n],'exact V6 reviewed source hash');pins[p]=SOURCE_SHA[n]
 rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact new outer inventory')
 for n in FILES:
  p=DIR+'/'+n;need(p not in pins,'new package overlap');pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',text)
 need(len(oldrefs)==25 and len({r for _,r in oldrefs})==25,'exact prior ancestry inventory')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact prior first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,SOURCE_FREEZE]
 need(len(set(refs))==28,'exact distinct ancestry additions')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
 text=once(text,PREV,parent,3)
 text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE,2)
 text=once(text,'name: D09 native Duo pose with strict repeated Metal missing-tool prefix V5 (diagnostic only)','name: D09 native Duo pose with one bounded 40-second IO enumeration V6 (diagnostic only)')
 text=text.replace('duo-pose-metal-v5-transfer-','duo-pose-io-v6-transfer-').replace('duo-pose-metal-v5.XXXXXXXX','duo-pose-io-v6.XXXXXXXX')
 text=once(text,'name: d09-duo-native-pose-mapping-metal-v5-','name: d09-duo-native-pose-mapping-io-v6-')
 start=text.index('          test "$(git rev-parse --verify HEAD~');end=text.index('          test "$(git rev-parse e0afca',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(SOURCE_FREEZE,SOURCE_TREE)):guards+=f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n'
 for line in text[start:end].splitlines():
  if re.match(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = ',line):guards+=line+'\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 text=text[:start]+guards+text[end:]
 text=once(text,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 # Keep exact V5 tests; only add V6 source checks and switch its single native entry.
 check='          python3 -B '+OLD_SOURCE+'/test_prefix.py "$PWD" -q 3>&-\n'
 text=once(text,check,check+'          python3 -I -B '+SOURCE+'/run.py check 3>&-\n'+'          python3 -B '+SOURCE+'/test_window.py "$PWD" -q 3>&-\n')
 text=once(text,OLD_SOURCE+'/run.py run 3>&-',SOURCE+'/run.py run 3>&-')
 text=once(text,'"kind":"duo-native-pose-mapping-metal-prefix-v5"','"kind":"duo-native-pose-mapping-query-window-v6"')
 need(len(pins)==88 and text.count(SOURCE+'/run.py run 3>&-')==1 and 'timeout-minutes: 66' in text and '--depth=512' in text and 'export TMPDIR="$temp"' in text and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'host_hardened.py 3>&-' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text and 'downloadComponent' not in text,'exact V6 fail-only route')
 oldtail=raw.decode().split('          phase=POSE_SOURCE\n',1)[1]
 expected=oldtail.replace('duo-pose-metal-v5-transfer-','duo-pose-io-v6-transfer-').replace('name: d09-duo-native-pose-mapping-metal-v5-','name: d09-duo-native-pose-mapping-io-v6-').replace(check,check+'          python3 -I -B '+SOURCE+'/run.py check 3>&-\n'+'          python3 -B '+SOURCE+'/test_window.py "$PWD" -q 3>&-\n').replace(OLD_SOURCE+'/run.py run 3>&-',SOURCE+'/run.py run 3>&-').replace('"kind":"duo-native-pose-mapping-metal-prefix-v5"','"kind":"duo-native-pose-mapping-query-window-v6"')
 need(text.split('          phase=POSE_SOURCE\n',1)[1]==expected,'no native/source/private/cleanup gate drift')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact single workflow child bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POSE_IO_V6_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
