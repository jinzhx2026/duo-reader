"""Exact dormant native hinge/CoreDevice bracketed outer; no native here."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='af550d65319a8bf982e41e8f8b558531ec9a44d0';TREE='530610a4405c0cb71aa986d7b1675bbd90bb2534'
PREV='a15ab891d5b9b01f6d66bb44ac514f1b3172cc21';PREV_TREE='e06138ffc745e3afef2084c8e31e82511e0c3238'
CORE_ACT='ae961225d3460f21fc542bacc1faf40c810c6ac1';CORE_TREE='82533157c1b4dfc7f75fa99e8e9091ad950386f2'
CORE_PREV='dbf73093da42a155e22149ee5e119999f1eaf67f';CORE_PREV_TREE='ecc6d00c01a10dd630b2994753ddfcabe3a4c6ee'
FREEZE='c508ccc29422fde81a0a539e0a6b0ab83a6392c5';FREEZE_TREE='ab71ba81a7f1a436a2fa8c9e9df60b678a091a8f'
OLD='.github/workflows/duo-native-pose-mapping-open-stage-v7-d09.yml';OLD_SHA='e011e7eadbda24b2d21835ebe26c778f2ebedc5c8a5d0822ab2af1135ff1679e'
OLD_MESSAGE='Observe actual native Duo pose with passive opened-marker stage diagnostics [duo-native-pose-mapping-open-stage-v7]'
CORE='.github/workflows/duo-coredevice-display-active-field-v4.yml';CORE_SHA='7ca8df4ee4545c63cf5e68828a69bee4506fe1bf2e61f4e853f175248d7b2433'
CORE_MESSAGE='Observe exact owned Duo CoreDevice display active-field schema [duo-coredevice-display-active-field-v4]'
NEW='.github/workflows/duo-native-hinge-coredevice-bracketed-v1-d09.yml';MESSAGE='Observe actual Duo native hinge and CoreDevice bracketed displays [duo-native-hinge-coredevice-bracketed-v1]'
SOURCE='ci/duo-pose-coredevice-bracketed-draft';DIR='ci/duo-pose-coredevice-bracketed-outer-draft';FILES=('README.md','generate.py','test_generate.py')
OLD_SOURCE='ci/duo-pose-open-stage-v7-draft';OUTER='ci/duo-pose-open-stage-v7-workflow-draft';RECEIVER='ci/duo-pose-open-stage-v7-receiver-draft'
SOURCE_SHA={'README.md':'3034fdb23fc930e09fda6e21c3ea0a7588f03cddd48b17e6e9636c112f7cd134','bracket.py':'4348c365d78bf35a37897279ce746b65086b4f16d1a6ae6aa5b53f19ecdcce48','diagnostic.py':'80f44dd0510b12406fb06bd85d278aa970b2759cff8443a891ef157ff27cbad9','run.py':'d1d49c282e0e8836ef105fcda018d0fefe98db6a0d2dc13edd073bf508baa6ad','test_bracket.py':'d898fef1cc635b3c116844edbd6babdd3f53d505994edaf481de71eb7edaffa2'}
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
TRIPLES=((ACT,TREE),(PREV,PREV_TREE),(CORE_ACT,CORE_TREE),(CORE_PREV,CORE_PREV_TREE),(FREEZE,FREEZE_TREE))
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p)
 return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def inspect(repo,ref,parent,text,pins,refs,trees,expected_pins,expected_refs):
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",text,re.S);need(len(blocks)==1,'exact input block')
 found={}
 for line in blocks[0].splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in found and sha(blob(repo,ref,m[2]))==sha(blob(repo,parent,m[2]))==m[1] and (m[2] not in pins or pins[m[2]]==m[1]),'exact immutable pin')
  found[m[2]]=m[1]
 need(len(found)==expected_pins,'exact prior pin inventory');pins.update(found)
 d=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',text)
 need(len(d)==expected_refs and len({r for _,r in d})==expected_refs,'exact prior ancestry inventory')
 for n,r in d:need(git(repo,'rev-parse',ref+'~'+n).decode().strip()==r,'exact prior first-parent offset');refs[r]=None
 for r,t in re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = ([a-f0-9]{40})',text):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t and (r not in trees or trees[r]==t),'exact prior tree');trees[r]=t
 return blocks[0]
def tail_transform(s):
 check='          python3 -B '+RECEIVER+'/test_receiver.py "$PWD" -q 3>&-\n'
 added=check+'          python3 -I -B '+SOURCE+'/run.py check 3>&-\n'+'          python3 -B '+SOURCE+'/test_bracket.py "$PWD" -q 3>&-\n'
 s=once(s,check,added)
 s=once(s,OLD_SOURCE+'/run.py run 3>&-',SOURCE+'/run.py run 3>&-')
 s=once(s,'"kind":"duo-native-pose-mapping-open-stage-v7"','"kind":"duo-native-hinge-coredevice-bracketed-v1"')
 s=once(s,'"nativeHingeVerified":False,"sameCaseEvidence":False','"nativeHingeVerified":False,"nativeHingeAndBracketedDisplayObservations":False,"sameCaseEvidence":False')
 s=once(s,'Pose mapping host diagnostics missing; cleanup unconfirmed.','Native hinge/CoreDevice host diagnostics missing; cleanup unconfirmed.')
 s=once(s,'DUO_POSE_MAPPING_DIAGNOSTIC_NOT_PRODUCT_PASS','DUO_NATIVE_HINGE_COREDEVICE_DIAGNOSTIC_NOT_PRODUCT_PASS')
 return s.replace('duo-pose-open-stage-v7-transfer-','duo-native-hinge-coredevice-bracketed-v1-transfer-').replace('name: d09-duo-native-pose-mapping-open-stage-v7-','name: d09-duo-native-hinge-coredevice-bracketed-v1-')
def render(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full exact history')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW) and not git(repo,'log','--format=%H',CORE_ACT+'..'+parent,'--',CORE),'prior workflow drift or duplicate successor')
 for a,p,w,msg,h in ((ACT,PREV,OLD,OLD_MESSAGE,OLD_SHA),(CORE_ACT,CORE_PREV,CORE,CORE_MESSAGE,CORE_SHA)):
  need(git(repo,'show','-s','--format=%P',a).decode().strip()==p and git(repo,'show','-s','--format=%B',a).decode().rstrip('\n')==msg and git(repo,'diff','--no-renames','--name-status',p,a,'--').decode().strip()=='A\t'+w and sha(blob(repo,a,w))==sha(blob(repo,parent,w))==h,'exact historical single-workflow activation')
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'formal source drift')
 for r,t in TRIPLES:
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact reviewed tree');git(repo,'merge-base','--is-ancestor',r,parent)
 need(git(repo,'ls-tree','-r',FREEZE,'--',SOURCE)==git(repo,'ls-tree','-r',parent,'--',SOURCE),'exact immutable new source package')
 pins={};refs={};trees={};raw=blob(repo,ACT,OLD).decode();core=blob(repo,CORE_ACT,CORE).decode()
 block=inspect(repo,ACT,parent,raw,pins,refs,trees,99,32)
 inspect(repo,CORE_ACT,parent,core,pins,refs,trees,47,15)
 need(len(pins)==137 and len(refs)==45,'exact source union')
 for w,h in ((OLD,OLD_SHA),(CORE,CORE_SHA)):need(w not in pins,'prior activation overlap');pins[w]=h
 for r,t in TRIPLES:refs[r]=None;trees[r]=t
 need(len(refs)==50,'exact ancestry union')
 for p,names in ((SOURCE,SOURCE_SHA),(DIR,FILES)):
  rows=git(repo,'ls-tree','-r',parent,'--',p).decode().splitlines()
  need(sorted(r.split('\t')[1] for r in rows)==sorted(p+'/'+n for n in names) and all(r.startswith('100644 blob ') for r in rows),'exact package inventory '+p)
  for n in names:
   q=p+'/'+n;h=sha(blob(repo,parent,q));need(q not in pins and (p!=SOURCE or h==SOURCE_SHA[n]),'exact new source pin');pins[q]=h
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 # Every historically pinned directory is an exact complete tree (not just listed files).
 for p in {p.rsplit('/',1)[0] for p in pins if p.startswith('ci/') and '-draft/' in p and p.split('/')[1] not in (SOURCE.split('/')[1],DIR.split('/')[1])}:
  witness=ACT if row(repo,ACT,p) else CORE_ACT
  need(row(repo,parent,p)==row(repo,witness,p),'unchanged prior complete draft tree '+p)
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded reserve exhausted')
 top,tail=raw.split('          phase=POSE_SOURCE\n',1)
 top=once(top,PREV,parent,3);top=once(top,OLD,NEW,4);top=once(top,OLD_MESSAGE,MESSAGE,2)
 top=once(top,'name: D09 native Duo pose with passive opened-marker stage diagnostics V7 (diagnostic only)','name: D09 native Duo hinge and bracketed CoreDevice display observations (diagnostic only)')
 top=top.replace('duo-pose-open-stage-v7-transfer-','duo-native-hinge-coredevice-bracketed-v1-transfer-').replace('duo-pose-open-stage-v7.XXXXXXXX','duo-native-hinge-coredevice-bracketed-v1.XXXXXXXX')
 start=top.index('          test "$(git rev-parse --verify HEAD~');end=top.index('          test "$(git rev-parse e0afca',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = {t}\n' for r,t in trees.items())
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 top=top[:start]+guards+top[end:]
 top=once(top,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 text=top+'          phase=POSE_SOURCE\n'+tail_transform(tail)
 need(len(pins)==147 and text.count(SOURCE+'/run.py run 3>&-')==1 and 'timeout-minutes: 66' in text and '--depth=512' in text and 'export TMPDIR="$temp"' in text and text.count('ci/d09/seal.py fail ')==1 and 'recordVideo' not in text and 'workflow_dispatch' not in text and 'downloadPlatform' not in text and 'downloadComponent' not in text,'exact fail-only route')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact one workflow child')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_NATIVE_HINGE_COREDEVICE_BRACKETED_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
