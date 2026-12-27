"""Exact previous unallocated Duo pose mapping outer rebind; no native."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='1017b163c29f480be527ff2037b3e6c89b840745';TREE='b4560c1215dad05d7959e0c514e4bc3bffc8de21';PREV='587db59d12b6b19fb42a38baaf4e0c2dd4c66c84'
INTER='1330d05dc4cbc3d63e81a86f839b38b64736ebd6';INTER_TREE='928c52c181cf0e163036487a1fdc38f0cc992df9'
ANCHOR='e76bcc85b3da95b699cd3c037d0e49ee4b19e6b0';ANCHOR_TREE='200fafbb87f776b82349dc6439c29e89c5cfbd9e'
OLD='.github/workflows/duo-native-pose-mapping-preflight-d09.yml';OLD_SHA='c2460d7d88debccdd4f801530342e184e6060af144c6d4438490244ede398d71'
OLD_MESSAGE='Observe actual native Duo closed opened closed pose and panel mapping [duo-native-pose-mapping-preflight]'
NEW='.github/workflows/duo-native-pose-mapping-reallocate-d09.yml';MESSAGE='Observe actual native Duo closed opened closed pose and panel mapping in fresh allocation [duo-native-pose-mapping-reallocate]'
DIR='ci/duo-pose-mapping-reallocate-draft';FILES=('README.md','generate.py','test_generate.py')
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DRAFTS=('ci/duo-pose-mapping-preflight-draft','ci/duo-pose-mapping-workflow-draft','ci/exact-uuid-cleanup-v2-draft')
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
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'previous/new pose workflow drift or prior successor')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact prior unallocated activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact old activation scope')
 for ref,tree in ((ACT,TREE),(INTER,INTER_TREE),(ANCHOR,ANCHOR_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact reviewed historical tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 git(repo,'merge-base','--is-ancestor',ACT,INTER);git(repo,'merge-base','--is-ancestor',INTER,ANCHOR)
 for p in (*PROD,*DRAFTS):need(row(repo,parent,p)==row(repo,ACT,p),'exact unchanged pose source tree '+p)
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)),'exact prior workflow bytes');text=raw.decode();pins={}
 block=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S)[1]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,parent,m[2]))==m[1],'exact prior pin');pins[m[2]]=m[1]
 need(len(pins)==38,'exact prior input inventory');pins[OLD]=OLD_SHA
 rows=git(repo,'ls-tree','-r',parent,'--',DIR).decode().splitlines()
 need(sorted(r.split('\t')[1] for r in rows)==[DIR+'/'+n for n in FILES] and all(r.startswith('100644 blob ') for r in rows),'exact successor inventory')
 for n in FILES:p=DIR+'/'+n;pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 refs=re.findall(r'HEAD~\d+\)" = "([a-f0-9]{40})"',text);need(len(refs)==9 and len(set(refs))==9,'exact prior ancestor inventory');refs.extend((ACT,INTER,ANCHOR))
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
 text=once(text,PREV,parent,3);text=once(text,OLD,NEW,4);text=once(text,OLD_MESSAGE,MESSAGE,2)
 text=once(text,'name: D09 native Duo closed opened closed pose and panel mapping (diagnostic only)','name: D09 native Duo closed opened closed pose and panel mapping fresh allocation (diagnostic only)')
 text=text.replace('duo-pose-mapping-transfer-','duo-pose-mapping-reallocate-transfer-').replace('duo-pose-mapping.XXXXXXXX','duo-pose-mapping-reallocate.XXXXXXXX')
 text=once(text,'name: d09-duo-native-pose-mapping-preflight-','name: d09-duo-native-pose-mapping-reallocate-')
 start=text.index('          test "$(git rev-parse --verify HEAD~');end=text.index('          test "$(git rev-parse e0afca',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for r,t in ((ACT,TREE),(INTER,INTER_TREE),(ANCHOR,ANCHOR_TREE)):guards+=f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n'
 # Preserve existing other exact tree guards, new ci identity and new message.
 oldguards=text[start:end]
 for line in oldguards.splitlines():
  if re.match(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = ',line):guards+=line+'\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 text=text[:start]+guards+text[end:]
 text=once(text,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 need(text.count('ci/duo-pose-mapping-preflight-draft/run.py run 3>&-')==1 and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'host_hardened.py 3>&-' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text,'same diagnostic-only route')
 # Exact native/check/transport behavior; only disposable run path and public artifact alias differ.
 tail=raw.decode().split('          phase=POSE_SOURCE\n',1)[1]
 newtail=text.split('          phase=POSE_SOURCE\n',1)[1]
 need(newtail==tail.replace('duo-pose-mapping-transfer-','duo-pose-mapping-reallocate-transfer-').replace('name: d09-duo-native-pose-mapping-preflight-','name: d09-duo-native-pose-mapping-reallocate-'),'no native/source/transport gate drift')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact child scope/bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POSE_MAPPING_REALLOCATION_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
