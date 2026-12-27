"""Dormant exact V4 owned Duo observed active-field display workflow."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='b8e1ce9df1fd2c1ab98fc759d09eada025482b9f';ACT_TREE='493db8f982e45e68a5a82d4f14c134ef946000ba'
PREV='3bcf64819d75e0047611c1e7731293e44f3f2a87';PREV_TREE='e4fe70dde2508cd52b7654f2c5cb86cbbb46d1a8'
OLD='.github/workflows/duo-post-timeout-owned-app-passive-stages-v2-d09.yml';OLD_SHA='a640ad985be082e752155b58f26fc54bd204098a2bc450455ee489a39faff699'
OLD_MESSAGE='Observe passive tiny Duo app lifecycle stages after actual bootstatus timeout [duo-post-timeout-owned-app-passive-stages-v2]'
FREEZE='8761a01a6a099f3bcc20d7cbfa06ed17321d2e95';TREE='dbf63545a771824a117b7dba4283ca1e0df88200'
SOURCE='ci/duo-owned-pid-observation-v3-draft';DIR='ci/duo-owned-pid-observation-v3-outer-draft';FILES=('README.md','finalize.py','generate.py','test_generate.py')
OLD_SOURCE='ci/duo-post-timeout-app-stages-v2-draft';OLD_OUTER='ci/duo-post-timeout-app-stages-v2-outer-draft';OLD_SOURCE_FREEZE='41b1873a3521c8ac4dbd3bc19d5592db7bc960e4'
NEW='.github/workflows/duo-post-timeout-owned-app-pid-os-observation-v3-d09.yml';MESSAGE='Observe exact owned returned Duo app PID and CPU state after bootstatus timeout [duo-post-timeout-owned-app-pid-os-observation-v3]'
SOURCE_PINS={'ProcessProbe.c':'ea4f385f8f80a30a922cc0dc88efa22443554962415f0a3d522cc28674e5c1b0','README.md':'efd24d285b62bb46d45cf7f99ead89190b2c75983b73167a9688f41ed2fafea0','diagnostic.py':'2846bc2734a33b37657b8e3f6311971aea1d6c80911341b58b54ca76c63a032a','process_probe.py':'f50b83189be331c93f74b72848ea38685987dced5d355e4ba443c6cbce0e638f','test_process.py':'1d1c235dd2089f8adefc5bf4f8b58b632aa06003cd50b98847fefa055ebb0285'}
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(r,*a):return sp.check_output(['git','--no-replace-objects','-C',str(r),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(r,ref,p):return git(r,'ls-tree',ref,'--',p)
def blob(r,ref,p):
 need(re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\n',row(r,ref,p)),'exact regular blob '+p);return git(r,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact V3 template anchor '+a[:80]);return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',FREEZE) and re.fullmatch('[a-f0-9]{40}',TREE),'official V4 source freeze not bound')
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'previous workflow drift or duplicate successor')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE,'exact V3 actual activation')
 need(git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact V3 single-workflow scope')
 for c,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact actual/source tree');git(repo,'merge-base','--is-ancestor',c,parent)
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'formal product drift')
 for p in (OLD_SOURCE,OLD_OUTER):need(row(repo,parent,p)==row(repo,ACT,p),'exact prior package '+p)
 need(not row(repo,ACT,SOURCE) and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE) and set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_PINS},'exact immutable V4 source package')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact proven actual V3 transfer workflow')
 s=raw.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",s,re.S);need(len(blocks)==1,'exact V3 input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact V3 input pin');pins[m[2]]=m[1]
 need(len(pins)==71 and OLD not in pins,'exact prior 71 pins');pins[OLD]=OLD_SHA
 for folder in {name.rsplit('/',1)[0] for name in pins if name.startswith('ci/') and '-draft/' in name}:need(row(repo,parent,folder)==row(repo,ACT,folder),'exact prior complete draft tree')

 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact V3 source '+p);pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact V4 outer package inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);pins[p]=sha(b)
 need(len(pins)==81 and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact 81 pins and committed renderer')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',s);need(len(oldrefs)==23,'exact V3 ancestors')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact historical first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,FREEZE];need(len(set(refs))==26,'exact 15 distinct ancestor bindings')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded 512 history reserve exhausted')
 s=once(s,PREV,parent,3);s=once(s,OLD,NEW,3);s=once(s,OLD_MESSAGE,MESSAGE,2)
 s=once(s,'name: Owned Duo tiny app passive lifecycle stages V2 (not a product pass)','name: Owned Duo exact returned app PID OS observation V3 (not a product pass)')
 s=once(s,'duo-post-timeout-app-stages-v2.XXXXXXXX','duo-owned-pid-observation-v3.XXXXXXXX')
 s=once(s,'duo-post-timeout-app-stages-v2-transfer-','duo-owned-pid-observation-v3-transfer-',6)
 s=once(s,'name: duo-post-timeout-app-stages-v2-','name: duo-owned-pid-observation-v3-')
 start=s.index('          test "$(git rev-parse --verify HEAD~');end=s.index('          test "$(git diff --no-renames --name-status',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for line in s[start:end].splitlines():
  if re.fullmatch(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = [a-f0-9]{40}',line):guards+=line+'\n'
 for c,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE)):guards+=f'          test "$(git rev-parse {c}^{{tree}})" = {t}\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 s=s[:start]+guards+s[end:]
 s=once(s,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 a=f'          git ls-tree -r HEAD -- {OLD_SOURCE} | cmp - <(git ls-tree -r {OLD_SOURCE_FREEZE} -- {OLD_SOURCE})\n'
 s=once(s,a,a+f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n')
 s=once(s,f'{OLD_SOURCE} {OLD_OUTER} -type l',f'{OLD_SOURCE} {OLD_OUTER} {SOURCE} {DIR} -type l')
 check='          python3 -B '+OLD_SOURCE+'/test_stages.py "$PWD" 3>&-\n'
 s=once(s,check,check+'          python3 -I -B '+SOURCE+'/diagnostic.py check --repo "$PWD" --ref "$GITHUB_SHA" 3>&-\n'+'          python3 -B '+SOURCE+'/test_process.py "$PWD" 3>&-\n')
 s=once(s,'phase=POST_TIMEOUT_APP_PASSIVE_STAGES_V2','phase=POST_TIMEOUT_APP_PID_OS_OBSERVATION_V3')
 s=once(s,OLD_SOURCE+'/diagnostic.py run --repo',SOURCE+'/diagnostic.py run --repo')
 s=once(s,OLD_OUTER+'/finalize.py prepare',DIR+'/finalize.py prepare')
 s=once(s,'DUO POST TIMEOUT APP PASSIVE STAGES V2 CIPHERTEXT SHA256','DUO POST TIMEOUT APP PID OS OBSERVATION V3 CIPHERTEXT SHA256')
 s=once(s,'DUO_POST_TIMEOUT_APP_PASSIVE_STAGES_V2_NOT_PRODUCT_PASS','DUO_POST_TIMEOUT_APP_PID_OS_OBSERVATION_V3_NOT_PRODUCT_PASS')
 s=once(s,'Tiny owned app passive-stage diagnostic and encrypt fail receipt','Owned returned app PID observation and encrypt fail receipt')
 oldtail=raw.decode().split('          phase=POST_TIMEOUT_APP_PASSIVE_STAGES_V2\n',1)[1]
 expected=oldtail.replace(OLD_SOURCE+'/diagnostic.py run --repo',SOURCE+'/diagnostic.py run --repo').replace(OLD_OUTER+'/finalize.py prepare',DIR+'/finalize.py prepare').replace('duo-post-timeout-app-stages-v2-transfer-','duo-owned-pid-observation-v3-transfer-').replace('name: duo-post-timeout-app-stages-v2-','name: duo-owned-pid-observation-v3-').replace('DUO POST TIMEOUT APP PASSIVE STAGES V2 CIPHERTEXT SHA256','DUO POST TIMEOUT APP PID OS OBSERVATION V3 CIPHERTEXT SHA256').replace('DUO_POST_TIMEOUT_APP_PASSIVE_STAGES_V2_NOT_PRODUCT_PASS','DUO_POST_TIMEOUT_APP_PID_OS_OBSERVATION_V3_NOT_PRODUCT_PASS')
 need(s.split('          phase=POST_TIMEOUT_APP_PID_OS_OBSERVATION_V3\n',1)[1]==expected,'unchanged V1 native/setup/private suffix except passive source path, finalizer and transfer identity')
 need(s.count(SOURCE+'/diagnostic.py run --repo')==1 and s.count('actions/upload-artifact@')==1 and s.count('ci/d09/seal.py fail ')==1 and 'timeout-minutes: 48' in s and 'group: duo-d09-root-273' in s and 'cancel-in-progress: false' in s and '--depth=512' in s and 'export TMPDIR="$temp"' in s and 'workflow_dispatch' not in s and 'downloadPlatform' not in s and 'downloadComponent' not in s and 'simctl' not in s and 'devicectl device ' not in s and OLD_SOURCE+'/diagnostic.py run' not in s and s.count('c.xcode();c.generator_fetch();c.generator_install()')==1,'sole exact timeout app diagnostic')
 return s,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct V4 workflow child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==text.encode(),'exact single new regular workflow bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POST_TIMEOUT_OWNED_APP_PID_OS_OBSERVATION_V3_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
