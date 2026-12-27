"""Dormant exact E06 R1 compile-only outer, no native UI."""
import argparse,hashlib,os,re,subprocess as sp,sys,types
from pathlib import Path
DIR='ci/e06-r1-compile-only-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/e06-r1-compile-only-draft';R1='ci/e06-r1-passive-layout-draft'
FREEZE='e4814d4bd0d19d40cd13a7cd780a2602070e6a17';TREE='23ddfb7c42add8b33231aaee323ea0067f0c2e4a'
R1_FREEZE='c23723e39b98dc0a8dfab1aefa88d09f37440857';R1_TREE='aab3f518b1e240928161191af5d9e69475c5ba85'
ACT='07633a7727c959952d7b7ff09bd3235ea3782c51';ACT_TREE='a25df57282e5cd63f427d17f96f1632e5a8b8407';OLD_PARENT='b4c541907208512c46d2cf8b7443b64dff3ca5bd'
OLD='.github/workflows/duo-f02-f03-minimal-app-compile-v2.yml';OLD_SHA='b99a0b4e54c3fae2e438d2b1c87c4d63500914818b76e11b196a2990b53bd707'
OLD_MESSAGE='Compile exact minimal F02 F03 App Share XCTest with observed Metal prefix V2 [duo-f02-f03-minimal-app-compile-v2]'
OLD_SOURCE='ci/f02-f03-minimal-app-compile-v2-draft'
E06_GEN='ci/e06-chapter-37-workflow-draft/generate.py';E06_GEN_SHA='659c01554b612a246a19e8eb87158d3596cfdb9a34c422214ac7b9ed3fb3152d'
E06_FREEZE='07b1b32f821f7617f26c8b3838a6f0d2cfb10da6';E06_TREE='f4aff50f178dcf511b278244257260db70023484'
NEW='.github/workflows/duo-e06-r1-diagnostic-compile-only-v1.yml'
MESSAGE='Compile exact E06 R1 simulator layout diagnostics only [duo-e06-r1-diagnostic-compile-only-v1]'
NAMESPACE='e06-r1-diagnostic-compile-only-v1';SCHEMA='E06-R1-DIAGNOSTIC-COMPILE-1';MARKER='E06_R1_DIAGNOSTIC_COMPILE_V1';STATIC='E06 R1 DIAGNOSTIC COMPILE SOURCE ONLY OK'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
PINS={'README.md':'b237bff468b7a928be69bf81b0b28532d26a3709a97eed6d4df6bcbb4fa5b338','invoke.py':'fb0688c930cf618740b260d2b39196e345be61e25e1068242e34d120e990ca2a','receipt.py':'adfa99728cd7801f7a98f9a6c650ff4e821f93626a4ac6005f69bede53f9d08e','scope.py':'b30598df2f320e0568467c809017df1b22c35872c2dcab03cca5e790286d4cc4','test_execution.py':'7b37d881c846df1359343c306562bc8657583278af98d5362b2fe8b08556b260'}
R1_PINS={'E06R1LayoutProbe.swift':'979a937b4792efe5222bb9529210e6d895ca80168231799fac30dd8fbe04b172','README.md':'c159c3c13dcdc513881c7395d72cacc205e1f47d26b625d7e7a1e4b752f86156','prepare.py':'9099d605d9055a1b2f5c426137951c913834554a4962964b44378703c820d505','test_observation.py':'b76ebd91f7781a401054610d1ec80d9c770d974901f632c28bd98ca682e722b4','test_source.py':'a1252b3d5291191e5ab2d571e0cc6e205000752a93b6f113d16810273a3eb13c','verify_observation.py':'0ca141568d722c5e24ecc79d0b5326d55978bc2d848d1f639471158421eb2c40'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact tracked source '+p);return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact full source checkout')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',R1_FREEZE+'..'+parent,'--',NEW),'fresh distinct workflow')
 refs={ACT:ACT_TREE,FREEZE:TREE,R1_FREEZE:R1_TREE,E06_FREEZE:E06_TREE}
 for ref,h in refs.items():
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==h,'exact freeze');git(repo,'merge-base','--is-ancestor',ref,parent)
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==OLD_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',OLD_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior real compile activation')
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal source unchanged')
 old=blob(repo,ACT,OLD);need(sha(old)==OLD_SHA and blob(repo,parent,OLD)==old,'exact actual transport template')
 t=old.decode();a="          cat > ../inputs <<'END'\n";b='          END\n';head,tail=t.split(a,1);body,tail=tail.split(b,1)
 pins={}
 def add(p,h,ref):
  need(sha(blob(repo,parent,p))==sha(blob(repo,ref,p))==h and (p not in pins or pins[p]==h),'exact closure pin '+p);pins[p]=h
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m is not None and m[2] not in pins,'exact prior transport pin');add(m[2],m[1],ACT)
 need(len(pins)==32,'exact prior transport pins')
 # Exact frozen E06 source closure renderer used only for pins/ancestry. No
 # old E06 compile, fixtures, workflow or source suite are executed.
 raw=blob(repo,parent,E06_GEN);need(sha(raw)==E06_GEN_SHA and raw==blob(repo,E06_FREEZE,E06_GEN),'exact E06 closure generator')
 derived=once(raw.decode(),'DEPTH=512','DEPTH=1024');need(derived.replace('DEPTH=1024','DEPTH=512')==raw.decode(),'only inherited depth ceiling changes')
 m=types.ModuleType('r1_prior_e06_closure');m.__file__=str(repo/E06_GEN);exec(compile(derived,m.__file__,'exec'),m.__dict__)
 cwd=Path.cwd();os.chdir(repo)
 try:_,epins,evalues=m.render(parent)
 finally:os.chdir(cwd)
 need(len(epins)==136,'exact E06 prior transitive source closure')
 for p,h in epins.items():add(p,h,parent)
 add(OLD,OLD_SHA,ACT);add(E06_GEN,E06_GEN_SHA,E06_FREEZE)
 for folder,ref,wanted in ((SOURCE,FREEZE,PINS),(R1,R1_FREEZE,R1_PINS)):
  need(row(repo,parent,folder)==row(repo,ref,folder) and set(git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines())=={folder+'/'+n for n in wanted},'exact package scope')
  for n,h in wanted.items():add(folder+'/'+n,h,ref)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact outer source package')
 for p in own:add(p,sha(blob(repo,parent,p)),parent)
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 start=head.index('          git cat-file -e ');end=head.index('          test "$(git show ',start)
 oldrefs=dict(re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"',head[start:end]))
 oldcounts=dict(re.findall(r'          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"',head[start:end]))
 need(len(oldrefs)==len(oldcounts)==12 and set(oldrefs)==set(oldcounts),'exact prior transport ancestry inventory')
 for ref,h in oldrefs.items():
  need(int(oldcounts[ref])==int(git(repo,'rev-list','--count',ref+'..'+ACT)),'actual prior guard count');refs[ref]=h
 for ref in evalues:refs[ref]=git(repo,'rev-parse',ref+'^{tree}').decode().strip()
 counts={}
 for ref,h in refs.items():
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==h,'exact inherited tree');git(repo,'merge-base','--is-ancestor',ref,parent)
  counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1
 need(max(counts.values())>512 and max(counts.values())+8<1024,'proved 512 insufficient and bounded1024 reserve')
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 for folder,ref in ((SOURCE,FREEZE),(R1,R1_FREEZE)):guards+=f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {ref} -- {folder})\n'
 head=head[:start]+guards
 oldci=git(repo,'rev-parse',ACT+':ci').decode().strip()
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"')
 head=once(head,'  group: duo-d09-root-273\n','  group: duo-f04-independent-host-273\n')
 head=once(head,'--depth=512','--depth=1024');head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2);head=once(head,OLD_PARENT,parent,2)
 head=once(head,'name: F02 F03 minimal App Share XCTest compile only Metal prefix V2','name: E06 R1 simulator diagnostic compile only')
 head=once(head,'Exact minimal compilation V2 and private diagnostic','Exact E06 R1 diagnostic compilation and private receipt')
 head=once(head,'f02-f03-minimal-app-compile-v2',NAMESPACE,2)
 changes=((OLD_SOURCE,SOURCE,3),('F02-F03-MINIMAL-APP-COMPILE-2',SCHEMA,3),('F02_F03_MINIMAL_APP_COMPILE_V2',MARKER,1),('F02 F03 MINIMAL APP COMPILE V2 SOURCE ONLY OK','E06 R1 DIAGNOSTIC COMPILE SOURCE ONLY OK',1),('f02-f03-minimal-app-compile-v2',NAMESPACE,6))
 for x,y,n in changes:tail=once(tail,x,y,n)
 text=head+a+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+b+tail
 oldtail=t.split('          phase=SOURCE_STATIC\n',1)[1];want=oldtail
 for x,y,_ in changes:want=want.replace(x,y)
 need(text.split('          phase=SOURCE_STATIC\n',1)[1]==want,'exact compile/transport route except distinct source/schema/aliases')
 need(text.count('actions/upload-artifact@')==1 and text.count(SOURCE+'/invoke.py --repo')==1 and tail.count(SOURCE+'/test_execution.py')==1 and 'timeout-minutes: 60' in text and '--depth=1024' in text and 'simctl' not in tail and 'workflow_dispatch' not in text,'one actual compile-only route')
 return text,pins,counts
def verify(repo,parent,head):
 repo=Path(repo).resolve()
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob '),'sole exact path/mode')
 # render at parent checkout (the caller owns it); do not checkout root.
 need(blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact activation bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('E06 R1 DIAGNOSTIC COMPILE SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
