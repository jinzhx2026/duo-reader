"""Dormant D04 one extracted Swift host, exact successful prior V2 transfer."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/d04-purge-leaf-host-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
EXEC='ci/d04-purge-leaf-host-execution-draft';OLD_EXEC='ci/f02-f03-host-execution-v2-draft'
NEW='.github/workflows/duo-d04-extracted-purge-leaf-host-v1.yml';MESSAGE='Verify exact extracted D04 purge leaf Swift host regression [duo-d04-extracted-purge-leaf-host-v1]'
OLD='.github/workflows/duo-f02-f03-exact-host-regression-v2.yml';OLD_SHA='c9a24d65ce147dddf9618e86ce87a4901beb19ce8be9a50d1190b10a4f352d20'
OLD_MESSAGE='Verify exact F02 F03 Swift host regressions with observed Xcode RC SDK identity [duo-f02-f03-exact-host-regression-v2]'
ACT='0b9ce71593640b277b335b33a74f38ff71419ee7';TREE='f08a2920f9f598d7ba6f5e5c10c6a7ee7a34f2ae'
PREV='450ee51a9513b314f5f258800f0358cf60280361';PREV_TREE='239cb636f9f2a19ff8f0fb4e44faec27d2b7fb37'
OLD_OUTER='055de4c1bc54ffd101314c1bf634f220f055e99c';OLD_OUTER_TREE='4f9e2f17ffd084600d268cfdfca2231a6227b79d'
SOURCE='f9111e032d1734ff9175d69ae90ecb6b086a7171';SOURCE_TREE='058705dda895f79dec58fc388b2428ca6f88b626'
HOST='0131c34ffbb8811bf32e5c628b414e7758a44ba4';HOST_TREE='32237d18c7a7fbe3d5130ebcd2fb62e5dab0cf98'
D10='226cae75d6d1144993e5d08d6ae1812d5e6ab1ea';D10_TREE='8d56ac14549d661157cc9c097b18ba10463f800d'
RECIPE='f1a3c634fd5dc1916ee4752101e70877455eb17a';RECIPE_TREE='dd2592ec4d4fc1fff1e6c806ae14bb1088786100'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
FREEZES={ACT:TREE,PREV:PREV_TREE,OLD_OUTER:OLD_OUTER_TREE,SOURCE:SOURCE_TREE,HOST:HOST_TREE,D10:D10_TREE,RECIPE:RECIPE_TREE}
SOURCES=(
 ('ci/d04-purge-leaf-draft',SOURCE,{'README.md':'d933e7d7328740f4d339a29c16e86eed2b2cf29fb8993498826535f02244fd8b','hashes.json':'d65b11cfb1cc47739f3eeceaeddd1dda6c9c9a4a79e4d1b018eda92ab72770f2','purge-leaf.patch':'a3556a9d0b707bf07cbf727803018bde075d7b2b5c84730055d5f78839055719','test_source.py':'3f35ef8aa217048407e28ee1c2625ffe7877a3d232117bbf83eb1875c28ff6ed'}),
 ('ci/d04-purge-leaf-host-draft',PREV,{'PurgeHarness.swift.in':'f97dfb3eb3d26f6bc7ae29c36f336c1a8c4a8283dd74a65e1b9a052bdd4758ec','README.md':'a2ceeeaa0f1f74b8ac0023e0181cd6002b2a8c9dcd5d47400b844d0092e5d5ed','prepare.py':'0b88fd53e5ecf8bdd6a9ea28fc8607dea4baaefd245f93161358734d168427a6','test_contract.py':'0296f02057ab2e915c875b26e79b2842fe0b315ee4ce0b5e3cd748d54803d76c'}),
 (EXEC,HOST,{'README.md':'9a4dd8be4d04f49c0a364fabe9e74a40edf05110bc76bbb7d5b73f8819dd7533','invoke.py':'fd09ed51e0d13bc45473a2da3147d0104cae5495daabcd44fdd1db7c51ba98a1','receipt.py':'fc8d46e7d574b074916349daed9506726ba42792f0a119346bc66e69ca773ea4','test_execution.py':'3fd35cb0cea54cbc4fd260388b3be3b9ca22863a2c3e37ebeff61017c006c9f9'}),
 ('ci/d10-history-boundary-draft',D10,{'README.md':'3f31c6c6a094238e42afa022243e6f52a74d8301400edc2474fca7626d73a1ba','check.py':'00376dc6d82a17d099f10e5c367cffb9d34a3ef180ab55d8cbc82803e0833f50','history-boundary.patch':'5b976685bfa26a73368e9a5b742ca07de64f5fb83a49902ad6432e9ffc1e5168','test_check.py':'6102a5284089a3756d814a68a54eda12930ca705cb675dae0213bdd57916a615'}))
MANIFEST='ci/consolidated-42-integration-draft/manifest.json';MANIFEST_SHA='b7b423c3c30486bc68a96bc35efd6d3538af48a593e9cfe2d17a4b830fdf4ca6'
PAIRS=((OLD_EXEC,EXEC),('f02-f03-host-v2-transfer-','d04-purge-leaf-host-transfer-'),('f02-f03-host-v2-failed-','d04-purge-leaf-host-failed-'),('name: f02-f03-exact-host-regression-v2-','name: d04-extracted-purge-leaf-host-v1-'),('F02-F03-EXACT-HOST-REGRESSION-2','D04-EXTRACTED-PURGE-HOST-1'),('F02_F03_HOST_REGRESSION_V2','D04_EXTRACTED_PURGE_HOST'),('F02 F03 EXACT HOST REGRESSION V2 SOURCE ONLY OK','D04 EXTRACTED PURGE HOST SOURCE ONLY OK'))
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
 pins={}
 for line in m[1].splitlines():
  x=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(x and x[2] not in pins and sha(blob(repo,ACT,x[2]))==sha(blob(repo,parent,x[2]))==x[1],'exact prior input pin');pins[x[2]]=x[1]
 need(len(pins)==163 and OLD not in pins,'exact prior V2 pin inventory');pins[OLD]=OLD_SHA
 def add(p,h,ref):
  need((p not in pins or pins[p]==h) and sha(blob(repo,ref,p))==sha(blob(repo,parent,p))==h,'exact new input '+p);pins[p]=h
 for folder,ref,hs in SOURCES:
  need(row(repo,parent,folder)==row(repo,ref,folder) and set(git(repo,'ls-tree','-r','--name-only',ref,'--',folder).decode().splitlines())=={folder+'/'+n for n in hs},'exact source package '+folder)
  for n,h in hs.items():add(folder+'/'+n,h,ref)
 add(MANIFEST,MANIFEST_SHA,RECIPE)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for p in own:pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes() and len(pins)==184,'exact committed generator and inventory')
 prior_refs=re.findall(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}\n          git merge-base --is-ancestor \1 HEAD\n          test "\$\(git rev-list --count \1\.\.HEAD\)" = "([0-9]+)"\n',guard)
 need(len(prior_refs)==29 and len({r for r,_ in prior_refs})==29,'exact prior ancestry inventory')
 for r,n in prior_refs:need(int(git(repo,'rev-list','--count',r+'..'+ACT))==int(n),'exact prior ancestor count')
 oldtrees=dict(re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"\n',guard))
 need(len(oldtrees)==9,'exact prior tree inventory')
 for r,t in oldtrees.items():need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact prior tree')
 trees=dict(oldtrees)
 for r,t in FREEZES.items():need(r not in trees or trees[r]==t,'compatible exact historical tree');trees[r]=t
 refs=list(dict.fromkeys([r for r,_ in prior_refs]+list(FREEZES)));counts={}
 for r in refs:git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<512,'bounded512 reserve')
 prefix=old[:start];prefix=once(prefix,PREV,parent,2);prefix=once(prefix,OLD,NEW,3);prefix=once(prefix,OLD_MESSAGE,MESSAGE,2)
 prefix=once(prefix,'name: F02 F03 exact Apple Swift host regressions V2','name: D04 exact extracted Swift purge leaf host regression')
 prefix=once(prefix,'Exact F02 F03 Swift host regressions V2 and private diagnostic','Exact D04 extracted purge leaf and private diagnostic')
 prefix=once(prefix,'timeout-minutes: 40','timeout-minutes: 25')
 prefix=once(prefix,'f02-f03-host-v2.XXXXXXXX','d04-purge-leaf-host.XXXXXXXX')
 prefix=once(prefix,'f02-f03-host-v2-transfer-','d04-purge-leaf-host-transfer-')
 prefix,n=re.subn(r'          test "\$\(git rev-parse HEAD:ci\)" = "[a-f0-9]{40}"\n','          test "$(git rev-parse HEAD:ci)" = "'+git(repo,'rev-parse',parent+':ci').decode().strip()+'"\n',prefix);need(n==1,'exact current ci tree guard')
 guards=''.join('          git cat-file -e '+r+'^{commit}\n          git merge-base --is-ancestor '+r+' HEAD\n          test "$(git rev-list --count '+r+'..HEAD)" = "'+str(n)+'"\n' for r,n in counts.items())
 guards+=''.join('          test "$(git rev-parse '+r+'^{tree})" = "'+t+'"\n' for r,t in trees.items())
 body="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+"          END\n"
 tail=old[m.end():]
 for a,b in PAIRS:tail=tail.replace(a,b)
 text=prefix+guards+body+tail
 need(text.count(EXEC+'/invoke.py --repo')==1 and text.count('python3 -B '+EXEC+'/test_execution.py "$PWD" -q 3>&-')==1 and OLD_EXEC+'/invoke.py --repo' not in text and OLD_EXEC+'/test_execution.py "$PWD"' not in text,'sole exact new host execution/preflight')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact sole workflow child')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('D04 EXTRACTED PURGE HOST SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
