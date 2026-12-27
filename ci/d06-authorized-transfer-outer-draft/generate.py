"""Dormant D06 one candidate-only transfer Swift host, exact successful selected36 compile provenance."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/d06-authorized-transfer-outer-draft';FILES=('README.md','generate.py','test_generate.py')
EXEC='ci/d06-authorized-transfer-execution-draft';OLD_EXEC='ci/f02-f03-host-execution-v2-draft'
NEW='.github/workflows/duo-d06-current-authorization-transfer-host-v1.yml';MESSAGE='Verify exact current D06 authorization transfer Swift host boundaries [duo-d06-current-authorization-transfer-host-v1]'
OLD='.github/workflows/duo-f02-f03-exact-host-regression-v2.yml';OLD_SHA='c9a24d65ce147dddf9618e86ce87a4901beb19ce8be9a50d1190b10a4f352d20'
OLD_MESSAGE='Verify exact F02 F03 Swift host regressions with observed Xcode RC SDK identity [duo-f02-f03-exact-host-regression-v2]'
ACT='0b9ce71593640b277b335b33a74f38ff71419ee7';TREE='f08a2920f9f598d7ba6f5e5c10c6a7ee7a34f2ae'
PREV='450ee51a9513b314f5f258800f0358cf60280361';PREV_TREE='239cb636f9f2a19ff8f0fb4e44faec27d2b7fb37'
SELECTED='79523b11180041ffaadcdb7b52a444a700226812';SELECTED_TREE='f3977b8ff6d90bd003c10eab9f5b573137f721b7'
SELECTED_WF='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024.yml';SELECTED_SHA='edfead0d5c03c4d7d06bc2d9f2efc7b3b894a03c66fd23153815702957f9fc8a'
DOC='38556b6b1240dc225e1bee7a3f69cba8a87c1e51';DOC_TREE='ccab4f2d012dda7a0a0a55c9b800f4e9fdf0e815';NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='2ba5a189f6e8a13ebe915d7a4be1aab574f7332e4ff1c774d4381fd12695ea73'
FIXTURE='c23723e39b98dc0a8dfab1aefa88d09f37440857';FIXTURE_TREE='aab3f518b1e240928161191af5d9e69475c5ba85'
HOST='e4814d4bd0d19d40cd13a7cd780a2602070e6a17';HOST_TREE='23ddfb7c42add8b33231aaee323ea0067f0c2e4a'
ADAPTER='6dfa3c8dd33702323d0022964471707db919ddb4';ADAPTER_TREE='4d7a86b1443cb32b28f22226a09e633dcedd3c2f'
ADAPTER_PATH='ci/d06-current-authorization-host-draft/invoke.py';ADAPTER_SHA='f84f03ab91976dbff7dbc322e1122c9adc8a6f43fea5d88b029f6002df39d86b'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
FREEZES={ACT:TREE,PREV:PREV_TREE,SELECTED:SELECTED_TREE,DOC:DOC_TREE,FIXTURE:FIXTURE_TREE,HOST:HOST_TREE,ADAPTER:ADAPTER_TREE}
SOURCES=(
 ('ci/d06-authorized-transfer-negative-draft',FIXTURE,{'README.md':'65b760bd25ef8a840392d4ce25d84a6af77f8a0c15b29e75ab9677991c5ddc97','TransferChecks.swift.in':'ae0f39d7c9f655607b7ee4ff31e70776f97a9b159df3da2c26b54037d3fc0ece','prepare.py':'68af9d3f0cfdbbbb6935a45cc30fad275844601c8624e83a0c8c10c915b9a1f7','test_source.py':'e2a353b04f340b6504f263f219a033e181377d1d60c832634f3dac04d2f64deb'}),
 (EXEC,HOST,{'README.md':'a94501378348a4cf7020aac2ef9b3171c83f1c20513d859e1b8d68949c6fca49','invoke.py':'619c69c243d9bc7207bf714274ba3d57b95bbb3db71e4f6b5f78b9bba62c612f','receipt.py':'e5ffcc6b0695ec33621ccb427aa9f521908f3dbc920f0821086de58e30c943f7','test_execution.py':'36f83d34d1d2438f1042bf0f44eea5c621e90744dd45e6dd6286ff867e6e5fd9'}))
PAIRS=((OLD_EXEC,EXEC),('f02-f03-host-v2-transfer-','d06-current-authorization-transfer-host-transfer-'),('f02-f03-host-v2-failed-','d06-current-authorization-transfer-host-failed-'),('name: f02-f03-exact-host-regression-v2-','name: d06-current-authorization-transfer-host-v1-'),('F02-F03-EXACT-HOST-REGRESSION-2','D06-CURRENT-AUTHORIZATION-TRANSFER-HOST-1'),('F02_F03_HOST_REGRESSION_V2','D06_CURRENT_AUTHORIZATION_TRANSFER_HOST'),('F02 F03 EXACT HOST REGRESSION V2 SOURCE ONLY OK','D06 CURRENT AUTHORIZATION TRANSFER HOST SOURCE ONLY OK'))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p)
 return git(repo,'show',ref+':'+p)
def once(s,a,b,count=1):
 need(s.count(a)==count,'exact template anchor '+a[:80]);return s.replace(a,b)
def reserve(parent_distance):
 need(type(parent_distance) is int and parent_distance>=0 and parent_distance+1+8<1024,'bounded1024 activation plus strict reserve')
def render(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',HOST+'..'+parent,'--',NEW),'new unique workflow')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior V2 activation')
 for ref,tree in FREEZES.items():
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source/activation tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 for p in PROD:need(row(repo,parent,p)==row(repo,BASE,p),'no formal product drift '+p)
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD),'exact prior V2 actual workflow')
 old=raw.decode();start=old.index('          git cat-file -e ');pin_start=old.index("          cat > ../inputs <<'END'\n",start)
 guard=old[start:pin_start];m=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END\n",old,re.S);need(m is not None,'exact prior pin block')
 selected=blob(repo,SELECTED,SELECTED_WF);need(sha(selected)==SELECTED_SHA==sha(blob(repo,parent,SELECTED_WF)),'exact actual selected36 workflow')
 note=blob(repo,DOC,NOTE);need(sha(note)==NOTE_SHA and b'52099995241' in note and SELECTED.encode() in note and b'actualAppCompile=true, actualNativeTest=false' in note,'exact actual selected36 compile-only record')
 pins={}
 def add(p,h,ref):
  need((p not in pins or pins[p]==h) and sha(blob(repo,ref,p))==sha(blob(repo,parent,p))==h,'exact source input '+p);pins[p]=h
 def inherited(workflow,ref,nr,nt,np):
  block=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END\n",workflow,re.S);need(block is not None,'inherited source pin block')
  items={}
  for line in block[1].splitlines():
   x=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
   need(x and x[2] not in items,'exact inherited input pin');items[x[2]]=x[1];add(x[2],x[1],ref)
  need(len(items)==np,'exact inherited pin count')
  refs=re.findall(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}\n          git merge-base --is-ancestor \1 HEAD\n          test "\$\(git rev-list --count \1\.\.HEAD\)" = "([0-9]+)"\n',workflow)
  need(len(refs)==nr and len({r for r,_ in refs})==nr,'exact inherited ancestry inventory')
  for r,n in refs:need(int(git(repo,'rev-list','--count',r+'..'+ref))==int(n),'exact actual historical ancestor count')
  trees=dict(re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"\n',workflow))
  need(len(trees)==nt,'exact inherited tree count')
  for r,t in trees.items():need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact historical tree')
  return [r for r,_ in refs],trees
 r1,t1=inherited(old,ACT,29,9,163);r2,t2=inherited(selected.decode(),SELECTED,50,50,194)
 add(OLD,OLD_SHA,ACT);add(SELECTED_WF,SELECTED_SHA,SELECTED);add(ADAPTER_PATH,ADAPTER_SHA,ADAPTER)
 for folder,ref,hs in SOURCES:
  need(row(repo,parent,folder)==row(repo,ref,folder) and set(git(repo,'ls-tree','-r','--name-only',ref,'--',folder).decode().splitlines())=={folder+'/'+n for n in hs},'exact source package '+folder)
  for n,h in hs.items():add(folder+'/'+n,h,ref)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for p in own:pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes() and len(pins)==236,'exact committed generator and 236 pins')
 trees={}
 for supplied in (t1,t2,FREEZES):
  for r,t in supplied.items():need(r not in trees or trees[r]==t,'compatible exact historical tree');trees[r]=t
 refs=list(dict.fromkeys(r1+r2+list(FREEZES)));counts={}
 for r in refs:git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 reserve(max(counts.values())-1)
 prefix=once(old[:start],'--depth=512','--depth=1024');prefix=once(prefix,PREV,parent,2);prefix=once(prefix,OLD,NEW,3);prefix=once(prefix,OLD_MESSAGE,MESSAGE,2)
 prefix=once(prefix,'name: F02 F03 exact Apple Swift host regressions V2','name: D06 exact current authorization transfer Swift host regression')
 prefix=once(prefix,'Exact F02 F03 Swift host regressions V2 and private diagnostic','Exact D06 current authorization transfer and private diagnostic')
 prefix=once(prefix,'  group: duo-d09-root-273\n','  group: duo-f04-independent-host-273\n')
 prefix=once(prefix,'timeout-minutes: 40','timeout-minutes: 25')
 prefix=once(prefix,'f02-f03-host-v2.XXXXXXXX','d06-current-authorization-transfer-host.XXXXXXXX')
 prefix=once(prefix,'f02-f03-host-v2-transfer-','d06-current-authorization-transfer-host-transfer-')
 prefix,n=re.subn(r'          test "\$\(git rev-parse HEAD:ci\)" = "[a-f0-9]{40}"\n','          test "$(git rev-parse HEAD:ci)" = "'+git(repo,'rev-parse',parent+':ci').decode().strip()+'"\n',prefix);need(n==1,'exact current ci tree guard')
 guards=''.join('          git cat-file -e '+r+'^{commit}\n          git merge-base --is-ancestor '+r+' HEAD\n          test "$(git rev-list --count '+r+'..HEAD)" = "'+str(n)+'"\n' for r,n in counts.items())
 guards+=''.join('          test "$(git rev-parse '+r+'^{tree})" = "'+t+'"\n' for r,t in trees.items())
 body="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+"          END\n"
 tail=old[m.end():]
 for a,b in PAIRS:tail=tail.replace(a,b)
 tail=once(tail,"          [[ -s \"$transfer/diagnostics.age\" && -f \"$transfer/diagnostics.age\" && ! -L \"$transfer/diagnostics.age\" ]]\n","          [[ -s \"$transfer/diagnostics.age\" && -f \"$transfer/diagnostics.age\" && ! -L \"$transfer/diagnostics.age\" ]]\n          test \"$(wc -c < \"$transfer/diagnostics.age\" | tr -d ' ')\" -le 2097152\n")
 text=prefix+guards+body+tail
 need(text.count(EXEC+'/invoke.py --repo')==1 and text.count('python3 -B '+EXEC+'/test_execution.py "$PWD" -q 3>&-')==1 and OLD_EXEC+'/invoke.py --repo' not in text and OLD_EXEC+'/test_execution.py "$PWD"' not in text,'sole exact new host execution/preflight')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact sole workflow child')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('D06 CURRENT AUTHORIZATION TRANSFER HOST SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
