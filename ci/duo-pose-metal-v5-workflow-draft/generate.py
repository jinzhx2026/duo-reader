"""Exact V5 Duo pose outer rebind; no native or workflow activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='9e8ebf4fb7c2f5012867b586e356771e0607cc39';TREE='532cfc5e16ac2723fc0f4c54be64cd839718978a'
PREV='709feb228915e7b6c53c322e4101ac102c563b5b';PREV_TREE='e24d73c65f51f24ddba77b1644c713f8b6216e41'
SOURCE_FREEZE='68ea69846222a7edf5a37ee611438b54caa545ec';SOURCE_TREE='2b7d394ec6fe0976af4365b70fc7a6394f3a81b1'
OLD='.github/workflows/duo-native-pose-mapping-metal-v4-reallocate-d09.yml';OLD_SHA='8b90c605dd66ddf6af91ec8ddfd1bb89060f93441bb3f3be00da52f872212c32'
OLD_MESSAGE='Observe actual native Duo pose after exact Metal V4 remediation in fresh allocation [duo-native-pose-mapping-metal-v4-reallocate]'
NEW='.github/workflows/duo-native-pose-mapping-metal-v5-d09.yml';MESSAGE='Observe actual native Duo pose with exact repeated Metal missing-tool prefix remedy [duo-native-pose-mapping-metal-v5]'
DIR='ci/duo-pose-metal-v5-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/duo-pose-metal-prefix-v5-draft';OLD_SOURCE='ci/duo-pose-metal-toolchain-draft';OUTER='ci/duo-pose-metal-v4-workflow-draft'
SOURCE_SHA={'README.md':'bf9cfdc300a2a3e337a3ac150f9ba6b8f6e654e9f357ab0a4624041ad1f8e3e6','run.py':'f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86','diagnostic.py':'5ff36f6e51fce5d81dc4c721a7b03b3d54151cd903da706e25485d7dcc76cbbb','test_prefix.py':'d3c745715fda01efb82aa692a98895d37b5e9684412ea44bfa446781371ecc2b'}
SOURCE_FILES=tuple(SOURCE_SHA)
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DRAFTS=('ci/duo-pose-mapping-preflight-draft','ci/duo-pose-mapping-diagnostic-draft','ci/duo-pose-mapping-workflow-draft','ci/duo-pose-mapping-reallocate-draft','ci/duo-pose-runtime-install-draft','ci/duo-pose-runtime-install-workflow-draft','ci/duo-pose-afterboot-retry-draft','ci/duo-pose-afterboot-retry-workflow-draft','ci/exact-uuid-cleanup-v2-draft',OLD_SOURCE,OUTER,'ci/duo-pose-metal-v4-reallocate-draft')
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
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior actual V4 activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior V4 activation scope')
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(SOURCE_FREEZE,SOURCE_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact reviewed historical tree');git(repo,'merge-base','--is-ancestor',r,parent)
 git(repo,'merge-base','--is-ancestor',ACT,SOURCE_FREEZE)
 need(not row(repo,ACT,SOURCE) and row(repo,parent,SOURCE)==row(repo,SOURCE_FREEZE,SOURCE),'exact V5 source freeze')
 for p in (*PROD,*DRAFTS):need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged pose source '+p)
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal source drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact previous V4 workflow bytes')
 text=raw.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S);need(len(blocks)==1,'exact prior input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
 need(len(pins)==72 and OLD not in pins,'exact original 72 pins');pins[OLD]=OLD_SHA
 rows=git(repo,'ls-tree','-r',SOURCE_FREEZE,'--',SOURCE).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==sorted(SOURCE+'/'+n for n in SOURCE_FILES) and all(r.startswith('100644 blob ') for r in rows),'exact new source inventory')
 for n in SOURCE_FILES:
  p=SOURCE+'/'+n;need(p not in pins,'new source overlap');need(sha(blob(repo,SOURCE_FREEZE,p))==SOURCE_SHA[n],'exact V5 reviewed source hash');pins[p]=SOURCE_SHA[n]
 rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact new outer inventory')
 for n in FILES:
  p=DIR+'/'+n;need(p not in pins,'new package overlap');pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',text)
 need(len(oldrefs)==22 and len({r for _,r in oldrefs})==22,'exact prior ancestry inventory')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact prior first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,SOURCE_FREEZE]
 need(len(set(refs))==25,'exact distinct ancestry additions')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
 text=once(text,PREV,parent,3)
 text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE,2)
 text=once(text,'name: D09 native Duo pose with exact Metal V4 fresh allocation (diagnostic only)','name: D09 native Duo pose with strict repeated Metal missing-tool prefix V5 (diagnostic only)')
 text=text.replace('duo-pose-metal-v4-reallocate-transfer-','duo-pose-metal-v5-transfer-').replace('duo-pose-metal-v4-reallocate.XXXXXXXX','duo-pose-metal-v5.XXXXXXXX')
 text=once(text,'name: d09-duo-native-pose-mapping-metal-v4-reallocate-','name: d09-duo-native-pose-mapping-metal-v5-')
 start=text.index('          test "$(git rev-parse --verify HEAD~');end=text.index('          test "$(git rev-parse e0afca',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for r,t in ((ACT,TREE),(PREV,PREV_TREE),(SOURCE_FREEZE,SOURCE_TREE)):guards+=f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n'
 for line in text[start:end].splitlines():
  if re.match(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = ',line):guards+=line+'\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 text=text[:start]+guards+text[end:]
 text=once(text,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 # Keep exact V4 tests; only add V5 source checks and switch its single native entry.
 check='          python3 -B '+OLD_SOURCE+'/test_metal.py "$PWD" -q 3>&-\n'
 text=once(text,check,check+'          python3 -I -B '+SOURCE+'/run.py check 3>&-\n'+'          python3 -B '+SOURCE+'/test_prefix.py "$PWD" -q 3>&-\n')
 text=once(text,OLD_SOURCE+'/run.py run 3>&-',SOURCE+'/run.py run 3>&-')
 text=once(text,'"kind":"duo-native-pose-mapping-metal-toolchain-v4"','"kind":"duo-native-pose-mapping-metal-prefix-v5"')
 need(len(pins)==80 and text.count(SOURCE+'/run.py run 3>&-')==1 and 'timeout-minutes: 66' in text and '--depth=512' in text and 'export TMPDIR="$temp"' in text and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'host_hardened.py 3>&-' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text and 'downloadComponent' not in text,'exact V5 fail-only route')
 oldtail=raw.decode().split('          phase=POSE_SOURCE\n',1)[1]
 expected=oldtail.replace('duo-pose-metal-v4-reallocate-transfer-','duo-pose-metal-v5-transfer-').replace('name: d09-duo-native-pose-mapping-metal-v4-reallocate-','name: d09-duo-native-pose-mapping-metal-v5-').replace(check,check+'          python3 -I -B '+SOURCE+'/run.py check 3>&-\n'+'          python3 -B '+SOURCE+'/test_prefix.py "$PWD" -q 3>&-\n').replace(OLD_SOURCE+'/run.py run 3>&-',SOURCE+'/run.py run 3>&-').replace('"kind":"duo-native-pose-mapping-metal-toolchain-v4"','"kind":"duo-native-pose-mapping-metal-prefix-v5"')
 need(text.split('          phase=POSE_SOURCE\n',1)[1]==expected,'no native/source/private/cleanup gate drift')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact single workflow child bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POSE_METAL_V5_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
