"""Dormant selected36 compile-only outer from the actual successful F02 V2 transport."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
SOURCE='ci/combined36-f02-f03-e06-d06-compile-draft';DIR='ci/combined36-f02-f03-e06-d06-workflow-draft'
FREEZE='a522d0bb53fda4976f5fdeb8994340ca93160c0d';TREE='643e40f345a40e8b6767b772cd7531941754506c';FOLDER_TREE='184c64872f9949ddad4d7b7688e7c4354aa7d254'
ACT='07633a7727c959952d7b7ff09bd3235ea3782c51';ACT_TREE='a25df57282e5cd63f427d17f96f1632e5a8b8407';ACT_PARENT='b4c541907208512c46d2cf8b7443b64dff3ca5bd'
OLD='.github/workflows/duo-f02-f03-minimal-app-compile-v2.yml';OLD_SHA='b99a0b4e54c3fae2e438d2b1c87c4d63500914818b76e11b196a2990b53bd707'
OLD_MESSAGE='Compile exact minimal F02 F03 App Share XCTest with observed Metal prefix V2 [duo-f02-f03-minimal-app-compile-v2]'
OLD_SOURCE='ci/f02-f03-minimal-app-compile-v2-draft';OLD_NS='f02-f03-minimal-app-compile-v2'
BASE36='78e94919ff2500b96f36e271248faf99b0763621';BASE36_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';BASE36_WF='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';BASE36_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
NEW='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile.yml'
MESSAGE='Compile exact selected36 F02 F03 E06 D06 App Share XCTest only [duo-combined36-f02-f03-e06-d06-selected-compile]'
NS='combined36-f02-f03-e06-d06-selected-compile';MARKER='SELECTED36_F02_F03_E06_D06_APP_COMPILE';STATIC='SELECTED36 F02 F03 E06 D06 SOURCE ONLY OK';SCHEMA='COMBINED36-F02-F03-E06-D06-APP-COMPILE-1'
FILES=('README.md','generate.py','test_generate.py')
SOURCE_PINS={'README.md':'02aabf95dc9714c3db214200823c12f04db0716e8225e6ca0ad3dab2e9909393','invoke.py':'3896624efe9c7dad278a67cfc6da4b767fdbfb7652f6a1d4063cf5072dccfa02','receipt.py':'270742c65c91f5b5fbbb6d3092d5ba3588193595f6485f00812942da6d7ddee8','scope.py':'576bb41ec44f6401ca701b114164a4331505b8f24e7c4baa2730e279bad05220','test_source.py':'c46bdd8173fc717a7c9ddff085457318faf8e12fefab6b32797b884c2825d405'}
EXTRA={
 'ci/e07-citation-character-boundary-draft/manifest.json':'fbe01160cfe4b776018ef299207a0431a43d9a5e54aa0b8c5b95a1aea42dc1c0',
 'ci/consolidated-42-integration-draft/manifest.json':'b7b423c3c30486bc68a96bc35efd6d3538af48a593e9cfe2d17a4b830fdf4ca6',
 'ci/f03-cold-count-draft/cold-count.patch':'4eda8ff6d7a704abb31b477ca33cc7607bb87dc287b0d4c039cc313f37eb07c2',
 'ci/f02-same-byte-snapshot-draft/same-byte-after-f03.patch':'601d7abb9a322cdd29c0428116813364a689b6369d3987aed5c258ad76f603f2',
 'ci/f03-admitted-hit-cap-draft/admitted-hit-cap.patch':'9634f0bdab26f379b98ac2041f9c424fde90665c12da259b0ebaf02ca88f035a',
 'ci/chapter-suggestions-draft/ChapterSuggestions.swift':'6e72849c5d8dd0e43623c5fe0d159c261a73b3be10f1c7ac01e7678a64e19715',
 OLD:OLD_SHA,BASE36_WF:BASE36_SHA,
 '.github/workflows/duo-e06-chapter-exact-identity-host-v1.yml':'0767d3696ad91d6cd2d96118a6bbcfc3f80beb73b02d7ecaa76f00629a3c0cb1',
 '.github/workflows/duo-d06-extracted-current-authorization-host-v1.yml':'8ec325fdff0f41f28dcf286b4e24b6e9308715b35af17ca07cdd9432946c71f9',
 'ci/e06-chapter-exact-identity-draft/ChapterSuggestions.swift':'c49ed4d936732165563b6626e86f25c4b23e0f68139a5d2213753316b17be054',
 'ci/e06-chapter-exact-identity-draft/ExactIdentityChecks.swift':'b8b517f7b3c08332eaa9d15c1f120f62339a7effa9d7da7a9204eee3cdce4cfe',
 'ci/e06-chapter-exact-identity-draft/README.md':'594cbcec321d332ada026c2e99408bbe55d53a47171e3a2c8c276eb007d6d7c3',
 'ci/e06-chapter-exact-identity-draft/test_source.py':'d55594bbd27eb4ce7909d73668e605df062695c0fb7ee599aa8df67d7c344960',
 'ci/d06-current-authorization-draft/AuthorizationProjectionChecks.swift':'1f075d77bdbb176a92bebac9f814b1ade84a2b7efb65c80dc5ccb5375a95a42a',
 'ci/d06-current-authorization-draft/README.md':'e886a9822fc3751af03f24eb9ece09ba707edd039376541da4401fce5723b272',
 'ci/d06-current-authorization-draft/authorization-projection.patch':'819d79e860f93ea61e10bf7c5ede3dc59c37d6e2539b89d40a1cdb41a7b0c631',
 'ci/d06-current-authorization-draft/test_source.py':'0d8aea43a67222246cf211b89f4cfe08090155a7727590461bce857fa33cd1fa',
}
REFS={
 ACT:ACT_TREE,BASE36:BASE36_TREE,FREEZE:TREE,
 '5cc7b57286f74135ba33aef0ff781da502c9c5c3':'966b6848b4309bafc808a0318039529df475ab1d',
 'fdafc078fed6e1336721f932617e8aae893d29aa':'72cc7da65006e3f11b05d238b624172be4426e32',
 '592a42b1e43df7a76d8719ca80c83fb01a46afed':'15765318c43ee7e649f429164eea6f748da28b3a',
 'c772bcd29ba929da001e7472467cc6948d40ad64':'9c82387ee53d9298df6f5ad48a98994a0674c4ef',
 '226cae75d6d1144993e5d08d6ae1812d5e6ab1ea':'8d56ac14549d661157cc9c097b18ba10463f800d',
 '953fba5e9af4a768ce534b425882782e0fc56a31':'c6c9c48d16f0ab8a8ab8d49e3510599ad6a2b0ac',
 'f1a3c634fd5dc1916ee4752101e70877455eb17a':'dd2592ec4d4fc1fff1e6c806ae14bb1088786100',
 'ba91c8e6c51942f5189a986386eed3032e2b9bc3':'8935bdecd3bbd841cc996997e10dff3c952991cb',
}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p)
 return git(repo,'show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact prior template anchor '+a[:80]);return t.replace(a,b)
def package(repo,parent,folder,names,ref=None):
 paths=git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines();need(set(paths)=={folder+'/'+n for n in names},'exact package inventory')
 if ref:need(row(repo,parent,folder)==row(repo,ref,folder),'immutable source tree')
 return {p:sha(blob(repo,parent,p)) for p in paths}
def historical(repo,parent,ref,path,h,pincount,refcount):
 raw=blob(repo,ref,path);need(sha(raw)==h and raw==blob(repo,parent,path),'exact prior workflow bytes')
 text=raw.decode();block=text.split("          cat > ../inputs <<'END'\n",1)[1].split('\n          END',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ref,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact historical input pin')
  pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',text):
  need(r not in refs and int(n)==int(git(repo,'rev-list','--count',r+'..'+ref)) and f'git merge-base --is-ancestor {r} HEAD' in text,'exact historical ancestry count')
  refs[r]=git(repo,'rev-parse',r+'^{tree}').decode().strip()
 for r,t in re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',text):need(refs.get(r)==t,'exact historical tree pin')
 need(len(pins)==pincount and len(refs)==refcount,'exact prior pinned inventory')
 return text,pins,refs
def prior(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact complete parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'prior actual source unchanged/new path unique')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact actual V2 activation')
 need(not git(repo,'diff','--name-status',BASE,parent,'--',*PROD),'unchanged formal product')
 t,oldpins,oldrefs=historical(repo,parent,ACT,OLD,OLD_SHA,32,12)
 _,basepins,baserefs=historical(repo,parent,BASE36,BASE36_WF,BASE36_SHA,126,20)
 need(all(oldpins[n]==basepins[n] for n in set(oldpins)&set(basepins)) and all(oldrefs[n]==baserefs[n] for n in set(oldrefs)&set(baserefs)),'historical shared support agrees')
 pins={**oldpins,**basepins};refs={**oldrefs,**baserefs};need(len(pins)==154 and len(refs)==31,'exact prior union')
 for p,h in EXTRA.items():
  need(p not in pins and sha(blob(repo,parent,p))==h,'exact selected predecessor support');pins[p]=h
 for r,t0 in REFS.items():
  need(r not in refs or refs[r]==t0,'exact additional provenance agrees');refs[r]=t0
 for r,t0 in refs.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t0,'exact source/actual tree');git(repo,'merge-base','--is-ancestor',r,parent)
 counts={r:int(git(repo,'rev-list','--count',r+'..'+parent))+1 for r in refs}
 need(max(counts.values())+8<512,'bounded512 ancestor reserve insufficient')
 need(row(repo,parent,SOURCE)=='040000 tree '+FOLDER_TREE+'\t'+SOURCE,'exact selected source folder')
 new=package(repo,parent,SOURCE,SOURCE_PINS,FREEZE);need(new=={SOURCE+'/'+n:h for n,h in SOURCE_PINS.items()},'exact selected source bytes')
 need(not set(pins)&set(new),'unique selected source files');pins.update(new)
 return t,pins,refs,counts
def source(repo,parent):
 t,pins,refs,counts=prior(repo,parent);own=package(repo,parent,DIR,FILES)
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 need(not set(pins)&set(own),'unique outer files');pins.update(own)
 need(len(pins)==180,'exact total inputs')
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip(),parent
def transform(t,pins,refs,counts,ci,oldci,parent):
 a="          cat > ../inputs <<'END'\n";b='          END\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          git cat-file -e ');end=head.index('          test "$(git show ',start)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n' for r in refs)
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 guards+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 head=head[:start]+guards+head[end:]
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2);head=once(head,ACT_PARENT,parent,2)
 head=once(head,'name: F02 F03 minimal App Share XCTest compile only Metal prefix V2','name: Selected36 F02 F03 E06 D06 App Share XCTest compile only')
 head=once(head,'Exact minimal compilation V2 and private diagnostic','Exact selected36 compilation and private diagnostic')
 head=once(head,'"$runner_temp/'+OLD_NS,'"$runner_temp/'+NS,2)
 # Keep old exact provenance/transport; alter only source and unique receipt identity.
 changes=((OLD_SOURCE+'/test_execution.py',SOURCE+'/test_source.py',1),(OLD_SOURCE+'/invoke.py',SOURCE+'/invoke.py',2),('F02-F03-MINIMAL-APP-COMPILE-2',SCHEMA,3),('F02 F03 MINIMAL APP COMPILE V2 SOURCE ONLY OK',STATIC,1),('F02_F03_MINIMAL_APP_COMPILE_V2',MARKER,1),(OLD_NS,NS,6),('Transfer only minimal compile ciphertext','Transfer only selected36 compile ciphertext',1),('Remove only this minimal compile transfer','Remove only this selected36 compile transfer',1))
 for x,y,n in changes:tail=once(tail,x,y,n)
 result=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 need(result.count('actions/upload-artifact@')==1 and result.count(SOURCE+'/invoke.py --repo')==1 and '--depth=512' in result and 'timeout-minutes: 60' in result and 'duo-d09-root-273' in result and 'workflow_dispatch' not in result and 'secrets.' not in result and 'simctl' not in tail,'one compile-only transport')
 return result
def render(repo,parent):return transform(*source(repo,parent))
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent).encode(),'exact one workflow bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('SELECTED36 COMPILE ONLY WORKFLOW SCOPE OK')
 else:sys.stdout.write(render(a.repo,a.parent))
