"""Dormant D06 exact old/new extracted Swift host, actual prior private transfer."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/d06-current-authorization-host-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
EXEC='ci/d06-current-authorization-host-draft';OLD_EXEC='ci/d04-purge-leaf-host-execution-draft'
NEW='.github/workflows/duo-d06-extracted-current-authorization-host-v1.yml';MESSAGE='Verify exact D06 extracted old and current authorization Swift scope [duo-d06-extracted-current-authorization-host-v1]'
OLD='.github/workflows/duo-d04-extracted-purge-leaf-host-v1.yml';OLD_SHA='c47dcb415faa85774c34163a1f59bce5ac77d61480f5b76319e73b119191f269'
OLD_MESSAGE='Verify exact extracted D04 purge leaf Swift host regression [duo-d04-extracted-purge-leaf-host-v1]'
ACT='a863e5a48a1856b3845cbb356f601d45fe31edba';TREE='919e0e454d42c19620d54b19f48707adaa91fe5f'
PREV='5c4d1d65d41b037e122e8151772c125425bcd37c';PREV_TREE='ebd748053bb4ddde374964e5d5e1c39e0f7f665e'
SOURCE='fdafc078fed6e1336721f932617e8aae893d29aa';SOURCE_TREE='72cc7da65006e3f11b05d238b624172be4426e32'
HOST='6dfa3c8dd33702323d0022964471707db919ddb4';HOST_TREE='4d7a86b1443cb32b28f22226a09e633dcedd3c2f'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
FREEZES={ACT:TREE,PREV:PREV_TREE,SOURCE:SOURCE_TREE,HOST:HOST_TREE}
SOURCES=(
 ('ci/d06-current-authorization-draft',SOURCE,{'README.md':'e886a9822fc3751af03f24eb9ece09ba707edd039376541da4401fce5723b272','AuthorizationProjectionChecks.swift':'1f075d77bdbb176a92bebac9f814b1ade84a2b7efb65c80dc5ccb5375a95a42a','test_source.py':'0d8aea43a67222246cf211b89f4cfe08090155a7727590461bce857fa33cd1fa','authorization-projection.patch':'819d79e860f93ea61e10bf7c5ede3dc59c37d6e2539b89d40a1cdb41a7b0c631'}),
 (EXEC,HOST,{'README.md':'2e2495b3860f54e2639babc1fe7b7c784d3116792622c657db668d2fce0f9fbf','AuthorizationHostCheck.swift':'dda4e7e41120245f8e64eff3016da87981d73d9412610e7bd0235da175006d78','invoke.py':'f84f03ab91976dbff7dbc322e1122c9adc8a6f43fea5d88b029f6002df39d86b','receipt.py':'61c6816ccb3300405f9193c02cf4caab51921c425d6eeb12012d089b57f6ca6f','test_execution.py':'6eec5d0e39025b1aff9b605515d8b42ae9d054dded5c28a98222dc868e0bd47e'}))
PAIRS=((OLD_EXEC,EXEC),('d04-purge-leaf-host-transfer-','d06-current-authorization-host-transfer-'),('d04-purge-leaf-host-failed-','d06-current-authorization-host-failed-'),('name: d04-extracted-purge-leaf-host-v1-','name: d06-extracted-current-authorization-host-v1-'),('D04-EXTRACTED-PURGE-HOST-1','D06-EXTRACTED-CURRENT-AUTHORIZATION-HOST-1'),('D04_EXTRACTED_PURGE_HOST','D06_EXTRACTED_AUTHORIZATION_HOST'),('D04 EXTRACTED PURGE HOST SOURCE ONLY OK','D06 EXTRACTED AUTHORIZATION HOST SOURCE ONLY OK'))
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
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior actual D04 activation')
 for ref,tree in FREEZES.items():
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source/activation tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 for p in PROD:need(row(repo,parent,p)==row(repo,BASE,p),'no formal product drift '+p)
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA==sha(blob(repo,parent,OLD)) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD),'exact prior actual D04 workflow')
 old=raw.decode();start=old.index('          git cat-file -e ');pin_start=old.index("          cat > ../inputs <<'END'\n",start)
 guard=old[start:pin_start];m=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END\n",old,re.S);need(m is not None,'exact prior pin block')
 pins={}
 for line in m[1].splitlines():
  x=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(x and x[2] not in pins and sha(blob(repo,ACT,x[2]))==sha(blob(repo,parent,x[2]))==x[1],'exact prior input pin');pins[x[2]]=x[1]
 need(len(pins)==184 and OLD not in pins,'exact prior D04 pin inventory');pins[OLD]=OLD_SHA
 def add(p,h,ref):
  need((p not in pins or pins[p]==h) and sha(blob(repo,ref,p))==sha(blob(repo,parent,p))==h,'exact new input '+p);pins[p]=h
 for folder,ref,hs in SOURCES:
  need(row(repo,parent,folder)==row(repo,ref,folder) and set(git(repo,'ls-tree','-r','--name-only',ref,'--',folder).decode().splitlines())=={folder+'/'+n for n in hs},'exact source package '+folder)
  for n,h in hs.items():add(folder+'/'+n,h,ref)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for p in own:pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes() and len(pins)==197,'exact committed generator and inventory')
 prior_refs=re.findall(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}\n          git merge-base --is-ancestor \1 HEAD\n          test "\$\(git rev-list --count \1\.\.HEAD\)" = "([0-9]+)"\n',guard)
 need(len(prior_refs)==35 and len({r for r,_ in prior_refs})==35,'exact prior ancestry inventory')
 for r,n in prior_refs:need(int(git(repo,'rev-list','--count',r+'..'+ACT))==int(n),'exact prior ancestor count')
 oldtrees=dict(re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"\n',guard))
 need(len(oldtrees)==15,'exact prior tree inventory')
 for r,t in oldtrees.items():need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact prior tree')
 trees=dict(oldtrees)
 for r,t in FREEZES.items():need(r not in trees or trees[r]==t,'compatible exact historical tree');trees[r]=t
 refs=list(dict.fromkeys([r for r,_ in prior_refs]+list(FREEZES)));counts={}
 for r in refs:git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<512,'bounded512 reserve')
 prefix=old[:start];prefix=once(prefix,PREV,parent,2);prefix=once(prefix,OLD,NEW,3);prefix=once(prefix,OLD_MESSAGE,MESSAGE,2)
 prefix=once(prefix,'name: D04 exact extracted Swift purge leaf host regression','name: D06 exact extracted current authorization Swift host')
 prefix=once(prefix,'Exact D04 extracted purge leaf and private diagnostic','Exact D06 old and new authorization scope and private diagnostic')
 prefix=once(prefix,'timeout-minutes: 25','timeout-minutes: 30')
 prefix=once(prefix,'d04-purge-leaf-host.XXXXXXXX','d06-current-authorization-host.XXXXXXXX')
 prefix=once(prefix,'d04-purge-leaf-host-transfer-','d06-current-authorization-host-transfer-')
 prefix,n=re.subn(r'          test "\$\(git rev-parse HEAD:ci\)" = "[a-f0-9]{40}"\n','          test "$(git rev-parse HEAD:ci)" = "'+git(repo,'rev-parse',parent+':ci').decode().strip()+'"\n',prefix);need(n==1,'exact current ci tree guard')
 guards=''.join('          git cat-file -e '+r+'^{commit}\n          git merge-base --is-ancestor '+r+' HEAD\n          test "$(git rev-list --count '+r+'..HEAD)" = "'+str(n)+'"\n' for r,n in counts.items())
 guards+=''.join('          test "$(git rev-parse '+r+'^{tree})" = "'+t+'"\n' for r,t in trees.items())
 body="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+"          END\n"
 tail=old[m.end():]
 for a,b in PAIRS:tail=tail.replace(a,b)
 tail=once(tail,'          test ! -e "$RUNNER_TEMP/d06-current-authorization-host-failed-$GITHUB_RUN_ID"\n','          [[ "$GITHUB_RUN_ID" =~ ^[1-9][0-9]{0,19}$ ]]\n          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"\n          test ! -e "$runner_temp/d06-current-authorization-host-failed-$GITHUB_RUN_ID" && test ! -L "$runner_temp/d06-current-authorization-host-failed-$GITHUB_RUN_ID"\n')
 tail=once(tail,'          transfer="$RUNNER_TEMP/d06-current-authorization-host-transfer-$GITHUB_RUN_ID"\n          test ! -L "$transfer"\n','          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"\n          transfer="$runner_temp/d06-current-authorization-host-transfer-$GITHUB_RUN_ID"\n          marker="$runner_temp/d06-current-authorization-host-failed-$GITHUB_RUN_ID"\n          test ! -L "$transfer" && test ! -L "$marker"\n')
 tail=once(tail,'          rm -f -- "$RUNNER_TEMP/d06-current-authorization-host-failed-$GITHUB_RUN_ID"\n','          rm -f -- "$marker"\n')
 text=prefix+guards+body+tail
 need(text.count(EXEC+'/invoke.py --repo')==1 and text.count('python3 -B '+EXEC+'/test_execution.py "$PWD" -q 3>&-')==1 and OLD_EXEC+'/invoke.py --repo' not in text and OLD_EXEC+'/test_execution.py "$PWD"' not in text,'sole exact new host execution/preflight')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact sole workflow child')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('D06 EXTRACTED AUTHORIZATION HOST SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
