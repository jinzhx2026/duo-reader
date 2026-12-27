"""Dormant exact E06 pure contrast host; bounded private transfer."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/e06-chapter-exact-identity-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
EXEC='ci/e06-chapter-exact-identity-execution-draft';CAND='ci/e06-chapter-exact-identity-draft'
OLD_EXEC='ci/f02-f03-host-execution-v2-draft'
NEW='.github/workflows/duo-e06-chapter-exact-identity-host-v1.yml'
MESSAGE='Verify exact E06 old canonical alias and new identity Swift hosts [duo-e06-chapter-exact-identity-host-v1]'
OLD='.github/workflows/duo-f02-f03-exact-host-regression-v2.yml';OLD_SHA='c9a24d65ce147dddf9618e86ce87a4901beb19ce8be9a50d1190b10a4f352d20'
OLD_MESSAGE='Verify exact F02 F03 Swift host regressions with observed Xcode RC SDK identity [duo-f02-f03-exact-host-regression-v2]'
ACT='0b9ce71593640b277b335b33a74f38ff71419ee7';ACT_TREE='f08a2920f9f598d7ba6f5e5c10c6a7ee7a34f2ae';OLD_PARENT='450ee51a9513b314f5f258800f0358cf60280361'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';BASE_TREE='bee549ee1df1ceaa7c6ca7d27088e8b2815ab907'
CAND_FREEZE='5cc7b57286f74135ba33aef0ff781da502c9c5c3';CAND_TREE='966b6848b4309bafc808a0318039529df475ab1d'
# Exact official tracked host sender source freeze.
HOST='b04d2219c05aee280cdb3ec64ab8a039b2e85641';HOST_TREE='c976279907f3ff4a98a5d28332716bea3a8dd911'
TOOL='768fd688631335f88d94c93edb14aa2e116ff529';TOOL_TREE='f8fc51bbe168398ff8458357111fd77a73e197ee'
RECEIVER='a6351de1e69a93fae2b8ef6fded8af04e3927257';RECEIVER_TREE='a7709e73cd6e0f9d279a5c4c1462f043480f76f3'
FREEZES={ACT:ACT_TREE,BASE:BASE_TREE,CAND_FREEZE:CAND_TREE,HOST:HOST_TREE,TOOL:TOOL_TREE,RECEIVER:RECEIVER_TREE}
SOURCES={
 'ci/chapter-suggestions-draft/ChapterSuggestions.swift':('6e72849c5d8dd0e43623c5fe0d159c261a73b3be10f1c7ac01e7678a64e19715',CAND_FREEZE),
 'ci/chapter-suggestions-utf16-boundaries-draft/ChapterSuggestionPresentation.swift':('555f32e4ee340c90933e6146c8f86c7acd7f596667a041bdd1a33f4b8e860db8',CAND_FREEZE),
 CAND+'/ChapterSuggestions.swift':('c49ed4d936732165563b6626e86f25c4b23e0f68139a5d2213753316b17be054',CAND_FREEZE),
 CAND+'/ExactIdentityChecks.swift':('b8b517f7b3c08332eaa9d15c1f120f62339a7effa9d7da7a9204eee3cdce4cfe',CAND_FREEZE),
 CAND+'/README.md':('594cbcec321d332ada026c2e99408bbe55d53a47171e3a2c8c276eb007d6d7c3',CAND_FREEZE),
 CAND+'/test_source.py':('d55594bbd27eb4ce7909d73668e605df062695c0fb7ee599aa8df67d7c344960',CAND_FREEZE),
 EXEC+'/OldAliasObservation.swift':('9216aa250e72d27ca0dd7a0937e6ea4ecf48629b7effeb7c25779b02e9ff61c0',HOST),
 EXEC+'/README.md':('e0d214058350e82165027af44b3b689a3575f9312275893899b3d61fc5a8bbe9',HOST),
 EXEC+'/invoke.py':('901a4c6cf11b9ba98464ff769a87cb85f38ee7d9861d06309abdbb9c3e211336',HOST),
 EXEC+'/receipt.py':('7d2185640c4ae3a439a417dd07f6cfc7316a88d32337f03f714069a87083119a',HOST),
 EXEC+'/test_execution.py':('792bd98fb7bdb5f7c519da634c794cf531bf1d35926e48df5009474b38a856e7',HOST),
 OLD_EXEC+'/invoke.py':('e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d',TOOL),
 'ci/exact-uuid-cleanup-v2-draft/cleanup.py':('1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',TOOL),
 'ci/combined39-b-early-receiver-draft/verify.py':('d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b',RECEIVER),
 'ci/archive-live-generated-v5-draft/cipher_sha.py':('bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c',ACT),
 OLD:(OLD_SHA,ACT),
}
PAIRS=((OLD_EXEC,EXEC),('f02-f03-host-v2-transfer-','e06-chapter-identity-host-transfer-'),('f02-f03-host-v2-failed-','e06-chapter-identity-host-failed-'),('name: f02-f03-exact-host-regression-v2-','name: e06-chapter-exact-identity-host-v1-'),('F02-F03-EXACT-HOST-REGRESSION-2','E06-CHAPTER-EXACT-IDENTITY-HOST-1'),('F02_F03_HOST_REGRESSION_V2','E06_CHAPTER_IDENTITY_HOST_V1'),('F02 F03 EXACT HOST REGRESSION V2 SOURCE ONLY OK','E06 CHAPTER IDENTITY HOST V1 SOURCE ONLY OK'))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular input '+p)
 return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve()
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact full parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',CAND_FREEZE+'..'+parent,'--',NEW),'fresh exact workflow')
 for ref,t in FREEZES.items():
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact source/activation tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==OLD_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',OLD_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact prior transport activation')
 for p in ('DuoReader','Config','Share','DuoReaderUITests','project.yml'):need(row(repo,parent,p)==row(repo,BASE,p),'formal product unchanged '+p)
 pins={}
 for p,(h,ref) in SOURCES.items():
  need(sha(blob(repo,parent,p))==sha(blob(repo,ref,p))==h,'exact source pin '+p);pins[p]=h
 for folder,ref in ((CAND,CAND_FREEZE),(EXEC,HOST)):
  need(row(repo,parent,folder)==row(repo,ref,folder) and set(git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines())=={p for p in pins if p.startswith(folder+'/')},'exact package inventory '+folder)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+f for f in FILES},'exact outer package')
 for p in own:
  raw=blob(repo,parent,p);pins[p]=sha(raw)
 need(len(pins)==19 and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed renderer')
 raw=blob(repo,ACT,OLD);old=raw.decode()
 start=old.index('          git cat-file -e ');m=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END\n",old,re.S);need(m is not None and len(m[1].splitlines())==163,'exact prior template pins')
 counts={}
 for ref in FREEZES:
  counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1
 need(max(counts.values())+2<=512,'bounded512 actual ancestry')
 prefix=old[:start];prefix=once(prefix,OLD_PARENT,parent,2);prefix=once(prefix,OLD,NEW,3);prefix=once(prefix,OLD_MESSAGE,MESSAGE,2)
 prefix=once(prefix,'name: F02 F03 exact Apple Swift host regressions V2','name: E06 exact old and new chapter identity Swift hosts')
 prefix=once(prefix,'Exact F02 F03 Swift host regressions V2 and private diagnostic','Exact E06 identity contrast and private diagnostic')
 prefix=once(prefix,'timeout-minutes: 40','timeout-minutes: 25')
 prefix=once(prefix,'f02-f03-host-v2.XXXXXXXX','e06-chapter-identity-host.XXXXXXXX')
 prefix=once(prefix,'f02-f03-host-v2-transfer-','e06-chapter-identity-host-transfer-')
 prefix,n=re.subn(r'          test "\$\(git rev-parse HEAD:ci\)" = "[a-f0-9]{40}"\n','          test "$(git rev-parse HEAD:ci)" = "'+git(repo,'rev-parse',parent+':ci').decode().strip()+'"\n',prefix);need(n==1,'exact parent ci tree')
 guards=''.join('          git cat-file -e '+ref+'^{commit}\n          git merge-base --is-ancestor '+ref+' HEAD\n          test "$(git rev-list --count '+ref+'..HEAD)" = "'+str(n)+'"\n          test "$(git rev-parse '+ref+'^{tree})" = "'+FREEZES[ref]+'"\n' for ref,n in counts.items())
 body="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+"          END\n"
 tail=old[m.end():]
 for a,b in PAIRS:tail=tail.replace(a,b)
 text=prefix+guards+body+tail
 need(text.count(EXEC+'/invoke.py --repo')==1 and text.count('python3 -B '+EXEC+'/test_execution.py "$PWD" -q 3>&-')==1 and OLD_EXEC+'/invoke.py --repo' not in text and 'simctl' not in text and 'build-for-testing' not in text and 'workflow_dispatch' not in text and text.count('actions/upload-artifact@')==1,'sole exact two-host contrast lane')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact sole workflow child')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('E06 CHAPTER IDENTITY HOST SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
