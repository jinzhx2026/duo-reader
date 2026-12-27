"""Dormant F04 two extracted Swift host variants, exact successful prior V2 transfer."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/f04-live-citation-host-depth1024-draft';FILES=('README.md','generate.py','test_generate.py')
EXEC='ci/f04-live-citation-host-execution-draft';OLD_EXEC='ci/f02-f03-host-execution-v2-draft'
NEW='.github/workflows/duo-f04-extracted-live-citation-host-depth1024-v2.yml';MESSAGE='Verify exact extracted F04 old and candidate live citation Swift host regressions depth1024 [duo-f04-extracted-live-citation-host-depth1024-v2]'
OLD='.github/workflows/duo-f02-f03-exact-host-regression-v2.yml';OLD_SHA='c9a24d65ce147dddf9618e86ce87a4901beb19ce8be9a50d1190b10a4f352d20'
OLD_MESSAGE='Verify exact F02 F03 Swift host regressions with observed Xcode RC SDK identity [duo-f02-f03-exact-host-regression-v2]'
ACT='0b9ce71593640b277b335b33a74f38ff71419ee7';TREE='f08a2920f9f598d7ba6f5e5c10c6a7ee7a34f2ae'
PREV='450ee51a9513b314f5f258800f0358cf60280361';PREV_TREE='239cb636f9f2a19ff8f0fb4e44faec27d2b7fb37'
OLD_OUTER='055de4c1bc54ffd101314c1bf634f220f055e99c';OLD_OUTER_TREE='4f9e2f17ffd084600d268cfdfca2231a6227b79d'
SOURCE='cea731705116328dee810ca895457f51ba23f981';SOURCE_TREE='2f1a07eca6030abd9ef1c188c0ff50e73857b09a'
FIXTURE='8a1f523dd7b8caffcb8710b728f519372d70e77f';FIXTURE_TREE='41006795c7ba49aa7cbb78fa8b3d44c338c079d9'
HOST='aed341446bbbdbaf1470623366c7548f71439d65';HOST_TREE='58a793cc91c483404894de8fb18aa93b90a8fdc7'
PRIOR_F04_OUTER='a02a658031d4faeff2cc598f6c1825891b90b883';PRIOR_F04_OUTER_TREE='9a2c4a66e8417cbfa233c4ccdd684f905a4630ad'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
FREEZES={ACT:TREE,PREV:PREV_TREE,OLD_OUTER:OLD_OUTER_TREE,SOURCE:SOURCE_TREE,FIXTURE:FIXTURE_TREE,HOST:HOST_TREE,PRIOR_F04_OUTER:PRIOR_F04_OUTER_TREE}
SOURCES=(
 ('ci/f04-live-citation-host-outer-draft',PRIOR_F04_OUTER,{'README.md':'10e345c6cf7756a875e01af9d553d589326daa585ceb9bf2e962b990a39f76aa','generate.py':'9040ff0f645fde7ccc18a7470ed9c51f0fb99cc784cdcb7c2848ac70cb84cf96','test_generate.py':'f4ca3ce8f899211f84353e7f4e96c7d947ce58d1e73d184ae1e380cf0ba54e8c'}),
 ('ci/f04-live-citation-recheck-draft',SOURCE,{'README.md':'af10950131b8346d8f2d2e5adc462085b3176942175f9a4d78b6cc7c71e5ab9a','live-citation-recheck.patch':'951da7b61da7ff24413fd0b06aadac801bed2f81b37e83aab69e64cd4bc18b79','test_source.py':'7c5ce62d8c4225e701604e767bc49bedb804a234b42cb8c897581626134513b5'}),
 ('ci/f04-live-citation-host-draft',FIXTURE,{'README.md':'5cb7e88f947fdb23bcb9dbe4ec5c1e773dc8f07d5297006c0fdb26081d968ee6','F04Checks.swift':'0a1cccf3e8717c93062f9522b369bb787464e63ecd16c716fb2e86b3a931607f','SyntheticParser.swift':'4446438873fea1b8069db62e98af192e558a9e55c1e3edc39074317988a5c20f','prepare.py':'0f815639883123dfd6045a7a29af7d0105b39a3d88fa475e3efaeca32f468c14','test_source.py':'3db8226d662193926ad0439e1c79e36f020b2cceced18519b201536d46d47f35'}),
 (EXEC,HOST,{'README.md':'b3c27f0e4ac09d6f87a1a077e640b1720e56834c7b10b50409b4eb526cb6fc0e','invoke.py':'795d710df4ac591c231fcd7ebf5d03f1d98ecb4c0e6675dc290be78a394a1df2','receipt.py':'98c2780b0d7109e8d57ff8803ce56ae27f3c54aa8a8025a5533e872c08f700f1','test_execution.py':'4fff75bfb0da4a4e1377d2f907a69c69e0f406d86106a7731f5cf0798f33c393'}))
PAIRS=((OLD_EXEC,EXEC),('f02-f03-host-v2-transfer-','f04-live-citation-host-depth1024-transfer-'),('f02-f03-host-v2-failed-','f04-live-citation-host-depth1024-failed-'),('name: f02-f03-exact-host-regression-v2-','name: f04-extracted-live-citation-host-depth1024-v2-'),('F02-F03-EXACT-HOST-REGRESSION-2','F04-LIVE-CITATION-EXTRACTED-HOST-1'),('F02_F03_HOST_REGRESSION_V2','F04_EXTRACTED_CITATION_HOST'),('F02 F03 EXACT HOST REGRESSION V2 SOURCE ONLY OK','F04 EXTRACTED CITATION HOST SOURCE ONLY OK'))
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
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for p in own:pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes() and len(pins)==182,'exact committed generator and inventory')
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
 need(max(counts.values())+8<1024,'bounded1024 reserve')
 prefix=once(old[:start],'--depth=512','--depth=1024');prefix=once(prefix,PREV,parent,2);prefix=once(prefix,OLD,NEW,3);prefix=once(prefix,OLD_MESSAGE,MESSAGE,2)
 prefix=once(prefix,'name: F02 F03 exact Apple Swift host regressions V2','name: F04 exact extracted old and candidate Swift citation host regressions depth1024')
 prefix=once(prefix,'Exact F02 F03 Swift host regressions V2 and private diagnostic','Exact F04 extracted citation workers and private diagnostic')
 prefix=once(prefix,'  group: duo-d09-root-273\n','  group: duo-f04-independent-host-273\n')
 prefix=once(prefix,'timeout-minutes: 40','timeout-minutes: 30')
 prefix=once(prefix,'f02-f03-host-v2.XXXXXXXX','f04-live-citation-host-depth1024.XXXXXXXX')
 prefix=once(prefix,'f02-f03-host-v2-transfer-','f04-live-citation-host-depth1024-transfer-')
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
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F04 EXTRACTED CITATION HOST SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
