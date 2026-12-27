"""Dormant exact actual V1 compile failure -> V2 Metal-only source outer."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
ACT='380c9279ce78fbba899494cd7942c79bf095ea46';ACT_TREE='63fab4977a5052c52a71ff3d5a38d48f56416a45'
PREV='e7ff38937565bb6d95fc597177ab397e3248f9aa'
OLD='.github/workflows/duo-f02-f03-minimal-app-compile-v1.yml';OLD_SHA='5aed8a311f49cf93cbb36b8ba7b60be024ea75b95225aaf5b6cdcc054b0cd998'
OLD_MESSAGE='Compile exact minimal F02 F03 App Share XCTest only [duo-f02-f03-minimal-app-compile-v1]'
FREEZE='d7b583f56f7e54321ae425dd9cf407f32ec5c1bb';TREE='af6bd66ad26a24da60773d915b56f9740bc0003f'
DOC='27baebd6605c325a182a0a03f8bc9f586892ccdb';DOC_TREE='c20003451e7dcd008e1c404772a077d15cf57c00'
NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='8102443dc316be94803441691f00811d461819dd3ae754f4e7bbca2cc2ed74e0'
RUN='52075026391'
V4='7751f0aae46023e1e939c38a228b8c9d0ad16fb9';V4_TREE='0ed0d31096b0fc05246bc182d25ef60551c69f40'
V4_ACT='9e8ebf4fb7c2f5012867b586e356771e0607cc39';V4_ACT_TREE='532cfc5e16ac2723fc0f4c54be64cd839718978a'
V5='ci/duo-pose-metal-prefix-v5-draft/run.py';V5_SHA='f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86'
SOURCE='ci/f02-f03-minimal-app-compile-v2-draft';DIR='ci/f02-f03-minimal-app-compile-v2-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
PINS={'README.md':'c76cedba8d7e6d5393e4b470c78d008559e2f77c5208b28f6e0407b8ed531676','invoke.py':'c57db5ed96cf2509410fcc667795aad9bb8d68089e332ae84c4c153f88c948d4','receipt.py':'900f6bd4155dbbf08261956fd9e711e362c0dc47a621ab246f045a56e1f9e259','scope.py':'45e4cff3ffc1910035430fa915436092059aa1de1117aab963483328ccee6a0a','test_execution.py':'b5801927063909bce168be51ba29a8dc7e31939af3bc241678f4161f509d2daa'}
OBSERVED="error: error: cannot execute tool 'metal' due to missing Metal Toolchain; use: xcodebuild -downloadComponent MetalToolchain\n"
NEW='.github/workflows/duo-f02-f03-minimal-app-compile-v2.yml'
MESSAGE='Compile exact minimal F02 F03 App Share XCTest with observed Metal prefix V2 [duo-f02-f03-minimal-app-compile-v2]'
NAMESPACE='f02-f03-minimal-app-compile-v2';MARKER='F02_F03_MINIMAL_APP_COMPILE_V2';STATIC='F02 F03 MINIMAL APP COMPILE V2 SOURCE ONLY OK';SCHEMA='F02-F03-MINIMAL-APP-COMPILE-2'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p)
 return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'exact prior template anchor '+a[:80]);return s.replace(a,b)
def freeze(repo,parent,ref,tree):
 need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source freeze');git(repo,'merge-base','--is-ancestor',ref,parent)
def package(repo,parent,folder,names,ref=None):
 paths=git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines()
 need(set(paths)=={folder+'/'+n for n in names},'exact package inventory')
 if ref:need(row(repo,parent,folder)==row(repo,ref,folder),'immutable source tree')
 return {p:sha(blob(repo,parent,p)) for p in paths}
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact complete parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'prior actual source unchanged, new path unique')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior actual blocked V1 activation')
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal product unchanged')
 extra_refs={ACT:ACT_TREE,FREEZE:TREE,DOC:DOC_TREE,V4:V4_TREE,V4_ACT:V4_ACT_TREE}
 for r,t in extra_refs.items():freeze(repo,parent,r,t)
 doc=blob(repo,DOC,NOTE);need(sha(doc)==NOTE_SHA and RUN.encode() in doc and ACT.encode() in doc,'public run/activation queue provenance')
 readme=blob(repo,FREEZE,SOURCE+'/README.md').decode();need(RUN in readme and ACT in readme and 'blocked after exact source/toolchain' in readme and len(OBSERVED.encode())==124 and '    '+OBSERVED in readme,'exact documented observed Metal pattern')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and blob(repo,parent,OLD)==raw,'exact old workflow bytes')
 text=raw.decode();a="          cat > ../inputs <<'END'\n";b='          END\n'
 need(text.count(a)==text.count(b)==1,'exact prior pin block')
 head,tail=text.split(a,1);body,tail=tail.split(b,1);pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'unchanged exact prior pin');pins[m[2]]=m[1]
 need(len(pins)==22,'exact old 22-pin inventory')
 new=package(repo,parent,SOURCE,PINS,FREEZE);need(new=={SOURCE+'/'+n:d for n,d in PINS.items()},'exact official V2 source')
 own=package(repo,parent,DIR,FILES);need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed outer')
 for group in ({OLD:OLD_SHA,V5:V5_SHA},new,own):
  need(not set(group)&set(pins),'duplicate added source pin')
  for p,h in group.items():need(sha(blob(repo,parent,p))==h,'exact added support');pins[p]=h
 start=head.index('          git cat-file -e ');end=head.index('          test "$(git show ',start)
 lines=head[start:end].splitlines();old_refs={};old_trees={};i=0
 while i<len(lines) and lines[i].startswith('          git cat-file -e '):
  m=re.fullmatch(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}',lines[i]);need(m and i+2<len(lines),'old ancestor guard')
  r=m[1];need(r not in old_refs and lines[i+1]==f'          git merge-base --is-ancestor {r} HEAD','exact old ancestor')
  n=re.fullmatch(r'          test "\$\(git rev-list --count '+r+r'\.\.HEAD\)" = "([0-9]+)"',lines[i+2])
  need(n and int(n[1])==int(git(repo,'rev-list','--count',r+'..'+ACT)),'exact prior ancestry count');old_refs[r]=int(n[1]);i+=3
 for line in lines[i:]:
  m=re.fullmatch(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"',line);need(m and m[1] in old_refs and m[1] not in old_trees,'exact old tree guard')
  old_trees[m[1]]=m[2];freeze(repo,parent,m[1],m[2])
 need(len(old_refs)==len(old_trees)==7,'exact seven prior ancestors')
 refs=dict(old_trees);need(not set(refs)&set(extra_refs),'new ancestors distinct');refs.update(extra_refs)
 counts={r:int(git(repo,'rev-list','--count',r+'..'+parent))+1 for r in refs};need(max(counts.values())+8<512,'bounded512 reserve')
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n' for r in refs)
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in refs.items())
 guards+=f'          test "$(git show {DOC}:{NOTE} | shasum -a 256 | cut -d\' \' -f1)" = "{NOTE_SHA}"\n'
 guards+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 head=head[:start]+guards+head[end:]
 oldci=git(repo,'rev-parse',ACT+':ci').decode().strip()
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"')
 need(head.count(OLD)+tail.count(OLD)==3,'exact old activation path refs')
 head=head.replace(OLD,NEW);tail=tail.replace(OLD,NEW)
 head=once(head,OLD_MESSAGE,MESSAGE,2);head=once(head,PREV,parent,2)
 head=once(head,'name: F02 F03 minimal App Share XCTest compile only','name: F02 F03 minimal App Share XCTest compile only Metal prefix V2')
 head=once(head,'Exact minimal App Share XCTest compilation and private diagnostic','Exact minimal compilation V2 and private diagnostic')
 # Replace namespace outside immutable input pin paths only.
 head=once(head,'f02-f03-minimal-app-compile-v1',NAMESPACE,2)
 changes=(('ci/f02-f03-minimal-app-compile-draft/test_execution.py',SOURCE+'/test_execution.py',1),('ci/f02-f03-minimal-app-compile-draft/invoke.py --repo',SOURCE+'/invoke.py --repo',1),('F02-F03-MINIMAL-APP-COMPILE-1',SCHEMA,2),('F02_F03_MINIMAL_APP_COMPILE',MARKER,1),('F02 F03 MINIMAL APP COMPILE SOURCE ONLY OK','F02 F03 MINIMAL APP COMPILE V2 SOURCE ONLY OK',1),('f02-f03-minimal-app-compile-v1',NAMESPACE,6))
 for x,y,n in changes:tail=once(tail,x,y,n)
 text=head+a+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+b+tail
 anchor='          shasum -a 256 -c ../inputs\n'
 text=once(text,anchor,anchor+f'          grep -Fq "SCHEMA=\'{SCHEMA}\'" {SOURCE}/invoke.py\n')
 oldtail=raw.decode().split('          phase=SOURCE_STATIC\n',1)[1];want=oldtail
 for x,y,n in changes:want=once(want,x,y,n)
 need(text.split('          phase=SOURCE_STATIC\n',1)[1]==want,'unchanged exact compile/encryption/transfer tail except V2 source/schema/aliases')
 need(len(pins)==32 and len(counts)==12 and text.count('actions/upload-artifact@')==1 and text.count(SOURCE+'/invoke.py --repo')==1 and 'timeout-minutes: 60' in text and '--depth=512' in text and 'workflow_dispatch' not in text and 'secrets.' not in text and 'simctl' not in tail,'exact one compile-only route')
 return text,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child activation')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact one path bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F02_F03_MINIMAL_APP_COMPILE_V2_WORKFLOW_SCOPE_ONLY_OK')
 else:print(render(a.repo,a.parent)[0],end='')
