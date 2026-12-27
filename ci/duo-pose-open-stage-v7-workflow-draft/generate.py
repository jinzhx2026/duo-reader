"""Exact V7 Duo pose outer rebind; no native or workflow activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='25ec8d5717f8573acca4791c749522868e675c84';TREE='cf4fa68caf81965606e60bc4613da1ed24ac643d'
PREV='f06ffe764fcd2be101104c48751d4cfc59cc0a34';PREV_TREE='060be08b3d0125b7fa7f4a04f945c2a4d5370a79'
SOURCE_FREEZE='9116a3d7e87f7b3091f9f38dbcc520900e69de1b';SOURCE_TREE='a11ff29abb4fb9aba2e0a24b85bdf7aeba96b2d9'
RECEIVER_FREEZE='2a3840b14c93e98f1b6f3fbccd4f052353c57078';RECEIVER_TREE='e0ca1b7e3d0323b652d854439c50d403783d76cd'
OLD='.github/workflows/duo-native-pose-mapping-io-v6-d09.yml';OLD_SHA='3da50ef07e7788e49f5c80661b1049988c94f6f99058420dc6f8fdbe8102624e'
OLD_MESSAGE='Observe actual native Duo pose with one bounded 40-second IO enumeration [duo-native-pose-mapping-io-v6]'
NEW='.github/workflows/duo-native-pose-mapping-open-stage-v7-d09.yml';MESSAGE='Observe actual native Duo pose with passive opened-marker stage diagnostics [duo-native-pose-mapping-open-stage-v7]'
DIR='ci/duo-pose-open-stage-v7-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/duo-pose-open-stage-v7-draft';RECEIVER='ci/duo-pose-open-stage-v7-receiver-draft';OLD_SOURCE='ci/duo-pose-query-window-v6-draft';OUTER='ci/duo-pose-io-v6-workflow-draft'
SOURCE_SHA={'README.md':'17592379160750194e4a4bf54a20759afa9159e1084a55848ed5ab37119ccdb0','run.py':'99a344e45429d1fa259f6b5a9ebc96b0a0ebd2ba3bf9c5d28e096f0f0a133ad6','DuoPoseMappingUITests.swift':'16ca97cc44a417c42a470aad8fcbc00bab26d1a6a98526b46e8e5ebbe5f33bee','test_stage.py':'802e86cf123f1a0ef350130ccdabfe672f505f5b066f66d3f8e8b53cbd3bd5cd'}
RECEIVER_SHA={'README.md':'70e213b945034bc61f4f26a13d119a658192df0ff6441214bf1b37d84d72978e','diagnostic.py':'1d4004462b37d7f1bed063bc73ae9a62a9e2f5f04cb6b3415134b4264abf7d00','test_receiver.py':'db13989f64c94ae4ff4f24562441a8250594505c951e990332b6501d830e54ba'}
SOURCE_FILES=tuple(SOURCE_SHA)
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DRAFTS=('ci/duo-pose-mapping-preflight-draft','ci/duo-pose-mapping-diagnostic-draft','ci/duo-pose-mapping-workflow-draft','ci/duo-pose-mapping-reallocate-draft','ci/duo-pose-runtime-install-draft','ci/duo-pose-runtime-install-workflow-draft','ci/duo-pose-afterboot-retry-draft','ci/duo-pose-afterboot-retry-workflow-draft','ci/exact-uuid-cleanup-v2-draft','ci/duo-pose-metal-toolchain-draft','ci/duo-pose-metal-v4-workflow-draft','ci/duo-pose-metal-v4-reallocate-draft','ci/duo-pose-metal-prefix-v5-draft','ci/duo-pose-metal-v5-workflow-draft',OLD_SOURCE,OUTER)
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
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior actual V6 activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior V6 activation scope')
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(SOURCE_FREEZE,SOURCE_TREE),(RECEIVER_FREEZE,RECEIVER_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact reviewed historical tree');git(repo,'merge-base','--is-ancestor',r,parent)
 git(repo,'merge-base','--is-ancestor',ACT,SOURCE_FREEZE);git(repo,'merge-base','--is-ancestor',SOURCE_FREEZE,RECEIVER_FREEZE)
 need(not row(repo,ACT,SOURCE) and row(repo,parent,SOURCE)==row(repo,SOURCE_FREEZE,SOURCE) and not row(repo,ACT,RECEIVER) and row(repo,parent,RECEIVER)==row(repo,RECEIVER_FREEZE,RECEIVER),'exact V7 source/receiver freezes')
 for p in (*PROD,*DRAFTS):need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged pose source '+p)
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal source drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact previous V6 workflow bytes')
 text=raw.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S);need(len(blocks)==1,'exact prior input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
 need(len(pins)==88 and OLD not in pins,'exact original 88 pins');pins[OLD]=OLD_SHA
 for folder,ref,hashes in ((SOURCE,SOURCE_FREEZE,SOURCE_SHA),(RECEIVER,RECEIVER_FREEZE,RECEIVER_SHA)):
  rows=git(repo,'ls-tree','-r',ref,'--',folder).decode().splitlines()
  need(sorted(r.split('\t')[1] for r in rows)==sorted(folder+'/'+n for n in hashes) and all(r.startswith('100644 blob ') for r in rows),'exact new package inventory')
  for n,h in hashes.items():
   p=folder+'/'+n;need(p not in pins,'new source overlap');need(sha(blob(repo,ref,p))==h,'exact V7 reviewed source/receiver hash');pins[p]=h
 rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact new outer inventory')
 for n in FILES:
  p=DIR+'/'+n;need(p not in pins,'new package overlap');pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',text)
 need(len(oldrefs)==28 and len({r for _,r in oldrefs})==28,'exact prior ancestry inventory')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact prior first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,SOURCE_FREEZE,RECEIVER_FREEZE]
 need(len(set(refs))==32,'exact distinct ancestry additions')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
 text=once(text,PREV,parent,3)
 text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE,2)
 text=once(text,'name: D09 native Duo pose with one bounded 40-second IO enumeration V6 (diagnostic only)','name: D09 native Duo pose with passive opened-marker stage diagnostics V7 (diagnostic only)')
 text=text.replace('duo-pose-io-v6-transfer-','duo-pose-open-stage-v7-transfer-').replace('duo-pose-io-v6.XXXXXXXX','duo-pose-open-stage-v7.XXXXXXXX')
 text=once(text,'name: d09-duo-native-pose-mapping-io-v6-','name: d09-duo-native-pose-mapping-open-stage-v7-')
 start=text.index('          test "$(git rev-parse --verify HEAD~');end=text.index('          test "$(git rev-parse e0afca',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(SOURCE_FREEZE,SOURCE_TREE),(RECEIVER_FREEZE,RECEIVER_TREE)):guards+=f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n'
 for line in text[start:end].splitlines():
  if re.match(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = ',line):guards+=line+'\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 text=text[:start]+guards+text[end:]
 text=once(text,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 # Retain V6 tests. Add only the exact V7 source and receiver checks.
 check='          python3 -B '+OLD_SOURCE+'/test_window.py "$PWD" -q 3>&-\n'
 added=check+'          python3 -I -B '+SOURCE+'/run.py check 3>&-\n'+'          python3 -B '+SOURCE+'/test_stage.py "$PWD" -q 3>&-\n'+'          python3 -B '+RECEIVER+'/test_receiver.py "$PWD" -q 3>&-\n'
 text=once(text,check,added)
 text=once(text,OLD_SOURCE+'/run.py run 3>&-',SOURCE+'/run.py run 3>&-')
 text=once(text,'"kind":"duo-native-pose-mapping-query-window-v6"','"kind":"duo-native-pose-mapping-open-stage-v7"')
 need(len(pins)==99 and text.count(SOURCE+'/run.py run 3>&-')==1 and 'timeout-minutes: 66' in text and '--depth=512' in text and 'export TMPDIR="$temp"' in text and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'host_hardened.py 3>&-' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text and 'downloadComponent' not in text,'exact V7 fail-only route')
 oldtail=raw.decode().split('          phase=POSE_SOURCE\n',1)[1]
 expected=oldtail.replace('duo-pose-io-v6-transfer-','duo-pose-open-stage-v7-transfer-').replace('name: d09-duo-native-pose-mapping-io-v6-','name: d09-duo-native-pose-mapping-open-stage-v7-').replace(check,added).replace(OLD_SOURCE+'/run.py run 3>&-',SOURCE+'/run.py run 3>&-').replace('"kind":"duo-native-pose-mapping-query-window-v6"','"kind":"duo-native-pose-mapping-open-stage-v7"')
 need(text.split('          phase=POSE_SOURCE\n',1)[1]==expected,'no native/source/private/cleanup gate drift')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact single workflow child bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POSE_OPEN_STAGE_V7_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
