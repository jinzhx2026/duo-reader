"""Unique exact Duo runtime-install remedy outer, no native invocation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='7fa3cc8999096c47b6a5f7b9b2cf65f7a4e1fc22';TREE='ea14127e39ec1069354ccd2d8b19e0baa0614029';PREV='4eed5bdb67f447523c55947261c0bfe6d89e33f0'
RECEIVER='12420626aeac95ab474eab73bca33363e1ddb399';RECEIVER_TREE='ad5867a41a787b8b0041070ce609647ba12ea6f0'
FREEZE='a6351de1e69a93fae2b8ef6fded8af04e3927257';FREEZE_TREE='a7709e73cd6e0f9d279a5c4c1462f043480f76f3'
OLD='.github/workflows/duo-native-pose-mapping-reallocate-d09.yml';OLD_SHA='59506044d6c2a2a4a7020221c0fcbd9eb00d87f958ad6eaf7b84dd274e7eab23'
OLD_MESSAGE='Observe actual native Duo closed opened closed pose and panel mapping in fresh allocation [duo-native-pose-mapping-reallocate]'
NEW='.github/workflows/duo-native-pose-mapping-runtime-install-d09.yml';MESSAGE='Observe actual native Duo pose after conditional exact iOS 27.3 runtime installation [duo-native-pose-mapping-runtime-install]'
DIR='ci/duo-pose-runtime-install-workflow-draft';SOURCE='ci/duo-pose-runtime-install-draft';FILES=('README.md','generate.py','test_generate.py')
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DRAFTS=('ci/duo-pose-mapping-preflight-draft','ci/duo-pose-mapping-workflow-draft','ci/duo-pose-mapping-reallocate-draft','ci/exact-uuid-cleanup-v2-draft')
PINS={SOURCE+'/README.md':'844bdf02c9dfb18e6bd9bccb0eb80f1df278de1bfc8f666417fc691c8b87fbf0',SOURCE+'/diagnostic.py':'5044c931f6072cfd64505d8ae0c71ab0a6516598c5466f5f05a4cffdba2bea26',SOURCE+'/run.py':'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649',SOURCE+'/test_runtime.py':'1b3ad18089adb260f60ee7ddc562860fe859cf55f555fa34dbea7430f47b9096','ci/duo-pose-mapping-diagnostic-draft/diagnostic.py':'ca7ad66d0ad36ba87c154f58035aa0cf22cb746b33cf026474e25d8e1382b24a','ci/duo-pose-mapping-diagnostic-draft/test_diagnostic.py':'77a41e45143dde920212ee0512986f7d40fdb965b64450b2dc0a12efd95e61dd'}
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
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior no-runtime activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior activation scope')
 for ref,tree in ((ACT,TREE),(RECEIVER,RECEIVER_TREE),(FREEZE,FREEZE_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact reviewed historical tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 git(repo,'merge-base','--is-ancestor',ACT,FREEZE)
 for p in (*PROD,*DRAFTS):need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged pose source tree '+p)
 need(row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE) and row(repo,parent,'ci/duo-pose-mapping-diagnostic-draft')==row(repo,RECEIVER,'ci/duo-pose-mapping-diagnostic-draft'),'exact official new/receiver source tree')
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact prior workflow bytes');text=raw.decode();pins={}
 block=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S)[1]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
 need(len(pins)==42,'exact prior input inventory');pins[OLD]=OLD_SHA
 for p,h in PINS.items():need(p not in pins and sha(blob(repo,parent,p))==h,'exact variant/receiver pin '+p);pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={p for p in PINS if p.startswith(SOURCE+'/')},'exact new source inventory')
 rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact outer inventory')
 for n in FILES:p=DIR+'/'+n;pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 refs=re.findall(r'HEAD~\d+\)" = "([a-f0-9]{40})"',text);need(len(refs)==12 and len(set(refs))==12,'exact prior ancestor inventory');refs.extend((ACT,RECEIVER,FREEZE));need(len(set(refs))==15,'distinct added ancestors')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
 text=once(text,PREV,parent,3);text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE,2)
 text=once(text,'name: D09 native Duo closed opened closed pose and panel mapping fresh allocation (diagnostic only)','name: D09 native Duo pose with conditional exact iOS 27.3 runtime installation (diagnostic only)')
 text=once(text,'timeout-minutes: 40','timeout-minutes: 50')
 text=text.replace('duo-pose-mapping-reallocate-transfer-','duo-pose-runtime-install-transfer-').replace('duo-pose-mapping-reallocate.XXXXXXXX','duo-pose-runtime-install.XXXXXXXX')
 text=once(text,'name: d09-duo-native-pose-mapping-reallocate-','name: d09-duo-native-pose-mapping-runtime-install-')
 start=text.index('          test "$(git rev-parse --verify HEAD~');end=text.index('          test "$(git rev-parse e0afca',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for r,t in ((ACT,TREE),(RECEIVER,RECEIVER_TREE),(FREEZE,FREEZE_TREE)):guards+=f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n'
 for line in text[start:end].splitlines():
  if re.match(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = ',line):guards+=line+'\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 text=text[:start]+guards+text[end:]
 text=once(text,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 def tail_transform(t):
  t=once(t,'          test -z "$(git status --short --untracked-files=all)"',f'          python3 -I -B {SOURCE}/run.py check 3>&-\n          python3 -B {SOURCE}/test_runtime.py "$PWD" -q 3>&-\n          test -z "$(git status --short --untracked-files=all)"')
  t=once(t,'ci/duo-pose-mapping-preflight-draft/run.py run 3>&-',SOURCE+'/run.py run 3>&-')
  t=once(t,'"kind":"duo-native-pose-mapping-preflight-v1"','"kind":"duo-native-pose-mapping-runtime-install-v2","runtimeInitialStatus":"unknown","runtimePostStatus":"unknown","runtimeInstallAttempted":None,"runtimeReady":False')
  return t
 start=text.index('          phase=POSE_SOURCE\n');text=text[:start]+tail_transform(text[start:])
 need(text.count(SOURCE+'/run.py run 3>&-')==1 and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'host_hardened.py 3>&-' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text,'same diagnostic-only route with exact runtime variant')
 oldtail=raw.decode().split('          phase=POSE_SOURCE\n',1)[1].replace('duo-pose-mapping-reallocate-transfer-','duo-pose-runtime-install-transfer-').replace('name: d09-duo-native-pose-mapping-reallocate-','name: d09-duo-native-pose-mapping-runtime-install-')
 newtail=text.split('          phase=POSE_SOURCE\n',1)[1];need(newtail==tail_transform(oldtail),'no unrelated native/transfer gate drift')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact child scope/bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POSE_RUNTIME_INSTALL_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
