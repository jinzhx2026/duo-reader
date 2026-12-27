"""Dormant exact actual V1 blocked -> V2 additive private phase evidence outer."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR='ci/f02-f03-migration-preflight-v2-outer-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/f02-f03-migration-preflight-v2-draft';FREEZE='e2440e664c46a64a5d679dd989ee54a1b113bdc3';TREE='e97b300626030aa90fae883e4842ff40da1a052b'
ACT='beee5974d71c48299162588867da3da72fe1fab3';ACT_TREE='5e9428c8c00f0e28dda87b686075dd3de0443fc1';PREV='4e4e0c9cf5f94114c53d27ec2825f4b3fb01c694';PREV_TREE='e4eb6d6db0792508e1778162505beca2f2cff579'
OLD='.github/workflows/duo-f02-f03-real-files-migration-state-v1.yml';OLD_SHA='f182c9dfea3b15cdaffb6575886bc8757c139fd911d68b7386b4037c31eb6f5d'
OLD_MESSAGE='Observe genuine Files same-container F02 F03 migration state [duo-f02-f03-real-files-migration-state-v1]'
NEW='.github/workflows/duo-f02-f03-real-files-migration-state-v2.yml'
MESSAGE='Observe genuine Files F02 F03 migration with exact pre-create phase evidence V2 [duo-f02-f03-real-files-migration-state-v2]'
NAMESPACE='f02-f03-real-files-migration-state-v2';MARKER='F02_F03_FILES_MIGRATION_STATE_ONLY_V2';STATIC='F02 F03 FILES MIGRATION V2 SOURCE ONLY OK'
SCHEMA='F02-F03-FILES-MIGRATION-NATIVE-STATE-1';SCOPE='actual-ordinary-phone-files-migration-structural-state-only-no-optical'
RUN='52088013452';JOB='161059907913';BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
PINS={'README.md':'59a6fbab2090cbf2ddb003a5b738bc60ea2643762a00d8ee428478dc0b0441e4','diagnostic.py':'d8a27ad7bfee20c4938762c512a9429fe0c1167c12ca636aadbb43abbb6e528b','preflight.py':'243ce1ec5f2f8f8bfcb884952e7d84a65348975a03db0d96af9fb4575f9b86fb','receipt.py':'8ef9f8257b54481c0517c507bb054df6a64548e56b3d25edbc9aa46533e6a4c4','support.py':'b085cd47932eee7b74b6e28cae1455ed5a7bd98e997bcff9f0c0d86b629f20f2','test_preflight.py':'e27f4649e4f1e941f3c6448975e0bb7b4baf57e01c8040324b1079b727083986'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular source '+p);return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact V1 template anchor '+a[:80]);return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'unique new path and unchanged actual V1 workflow')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact actual V1 activation')
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'no formal product drift')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and blob(repo,parent,OLD)==raw,'exact actual V1 workflow')
 text=raw.decode();a="          cat > ../inputs <<'END'\n";z='          END\n'
 head,tail=text.split(a,1);body,tail=tail.split(z,1);pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact historical V1 input');pins[m[2]]=m[1]
 need(len(pins)==61,'exact historical V1 source inventory');pins[OLD]=OLD_SHA
 need(row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE) and set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in PINS},'exact additive source package inventory')
 for n,h in PINS.items():need(sha(blob(repo,FREEZE,SOURCE+'/'+n))==sha(blob(repo,parent,SOURCE+'/'+n))==h,'exact successor source');pins[SOURCE+'/'+n]=h
 doc=blob(repo,FREEZE,SOURCE+'/README.md')
 need(RUN.encode() in doc and JOB.encode() in doc and ACT.encode() in doc and b'creationAttempted=false' in doc and b'buildLog=[]' in doc and b'No existing V1 runtime installation was allowed' in doc,'exact frozen actual blocked-run provenance')
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact own tracked source')
 for path in own:pins[path]=sha(blob(repo,parent,path))
 need(len(pins)==71,'exact extended source inventory')
 start=head.index('          git cat-file -e ');end=head.index('          test "$(git show ',start)
 refs=dict(re.findall(r'git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"',head[start:end]));need(len(refs)==17,'exact original ancestry tree guards')
 refs.update({ACT:ACT_TREE,PREV:PREV_TREE,FREEZE:TREE});counts={}
 for r,t in refs.items():need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact immutable history');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<512,'bounded512 reserve')
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n' for r in refs)
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in refs.items())
 guards+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 head=head[:start]+guards+head[end:]
 head=once(head,"github.event.before == '"+PREV+"'","github.event.before == '"+parent+"'");head=once(head,"          base="+PREV+"\n","          base="+parent+"\n");head=once(head,OLD_MESSAGE,MESSAGE,2);head=once(head,OLD,NEW,3)
 oldci=git(repo,'rev-parse',ACT+':ci').decode().strip()
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"')
 head=once(head,'name: F02 F03 genuine Files migration state-only diagnostic','name: F02 F03 genuine Files migration state-only diagnostic V2 pre-create phase evidence')
 head=once(head,'Genuine Files migration state-only and private diagnostic','Genuine Files migration V2 and private pre-create diagnostic')
 head=once(head,'f02-f03-real-files-migration-state-v1.XXXXXXXX',NAMESPACE+'.XXXXXXXX')
 head=once(head,'f02-f03-real-files-migration-state-v1-transfer-',NAMESPACE+'-transfer-')
 # Existing source checks, encryptor/transport, intentional red and exact
 # state-only envelope retained; add one source-only successor suite.
 tail=once(tail,'          test -z "$(git status --short --untracked-files=all)"\n',f'          python3 -B {SOURCE}/test_preflight.py "$PWD" -q 3>&-\n          test -z "$(git status --short --untracked-files=all)"\n')
 tail=once(tail,'F02 F03 FILES MIGRATION SOURCE ONLY OK',STATIC)
 tail=once(tail,'phase=FILES_MIGRATION_STATE','phase=FILES_MIGRATION_STATE_V2')
 tail=once(tail,"/'ci/f02-f03-files-migration-native-draft\'","/'"+SOURCE+"'")
 tail=once(tail,'          import lifecycle\n          raise SystemExit(lifecycle.diagnostic(repo,build,out,run,commit))','          import diagnostic\n          raise SystemExit(diagnostic.diagnostic(repo,build,out,run,commit))')
 # Complete is never possible without additive phase evidence; blocked fallback
 # remains the exact original envelope.
 anchor="          print('structural-complete' if r['diagnosticCompleted'] else 'blocked')"
 tail=once(tail,anchor,"          assert 'setupLedger' in r or (not r['diagnosticCompleted'] and r.get('blocker')=='UnexpectedInvocationExit')\n"+anchor)
 tail=once(tail,'F02_F03_FILES_MIGRATION_STATE_ONLY',MARKER)
 tail=once(tail,'f02-f03-real-files-migration-state-v1-',NAMESPACE+'-',3)
 result=head+a+''.join(f'          {h}  {n}\n' for n,h in sorted(pins.items()))+z+tail
 need(result.count('actions/upload-artifact@')==1 and result.count('diagnostic.diagnostic(')==1 and 'workflow_dispatch' not in result and 'secrets.' not in result and 'downloadPlatform' not in tail,'single exact successor state-only route; no runtime provision')
 return result,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact sole activation workflow path')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F02_F03_FILES_MIGRATION_STATE_ONLY_V2_WORKFLOW_SCOPE_OK')
 else:print(render(a.repo,a.parent)[0],end='')
