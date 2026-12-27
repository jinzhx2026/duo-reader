"""Dormant exact V4 owned Duo observed active-field display workflow."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='4214b0ef40419f1e2b56d93ae86a6a4386d142f3';ACT_TREE='31fb4eadc38aef1daa8cb1ea40e2e5645397e43c'
PREV='89241cc629179e4ccb0a73e1f2f45a44410f23e8';PREV_TREE='17cac722abee41532cc3f63c321bd584f1635d2b'
OLD='.github/workflows/duo-post-timeout-owned-app-capability-v1-d09.yml';OLD_SHA='0eb48d704b335f9f359e5d62a3d6bdea02bd3a25f28f9dbf85342e3850f9111d'
OLD_MESSAGE='Observe tiny owned Duo app foreground after actual bootstatus timeout [duo-post-timeout-owned-app-capability-v1]'
FREEZE='41b1873a3521c8ac4dbd3bc19d5592db7bc960e4';TREE='e94c56605c23776f13c61b0d76b6c8cceb0d7e29'
SOURCE='ci/duo-post-timeout-app-stages-v2-draft';DIR='ci/duo-post-timeout-app-stages-v2-outer-draft';FILES=('README.md','finalize.py','generate.py','test_generate.py')
OLD_SOURCE='ci/duo-post-timeout-app-capability-draft';OLD_OUTER='ci/duo-post-timeout-app-capability-outer-draft';OLD_SOURCE_FREEZE='713bd11c05706561196b71195b9cda7e235c1773'
NEW='.github/workflows/duo-post-timeout-owned-app-passive-stages-v2-d09.yml';MESSAGE='Observe passive tiny Duo app lifecycle stages after actual bootstatus timeout [duo-post-timeout-owned-app-passive-stages-v2]'
SOURCE_PINS={'AppDelegate.swift':'dd6dbdc380d7091a154c96da2330119ebef42b22b012fc10afd04c88d4866421','README.md':'746b6d80725a57661ad4372202327c54ff07855e98447890913004f70f868e4a','diagnostic.py':'ea4d74ec0d8b9c7e8a373ebb247634174c93068789f662177c002cb5cd1c7c99','project.yml':'b402055fe62aaf5caea9e27de3f6ee134fe29640e17a2487e0bde94fbe207db8','stages.py':'a8042cbd802886f3ade16c7c5151ade807d1b514578f25a318dd23d25d4f5c71','test_stages.py':'4448caabee9860b8fe3162d8ae56a585791fcfa099e0d2e1f3c4f6e953a66558'}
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
 need(len(pins)==60 and OLD not in pins,'exact prior 60 pins');pins[OLD]=OLD_SHA
 for folder in {name.rsplit('/',1)[0] for name in pins if name.startswith('ci/') and '-draft/' in name}:need(row(repo,parent,folder)==row(repo,ACT,folder),'exact prior complete draft tree')

 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact V3 source '+p);pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact V4 outer package inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);pins[p]=sha(b)
 need(len(pins)==71 and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact 71 pins and committed renderer')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',s);need(len(oldrefs)==20,'exact V3 ancestors')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact historical first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,FREEZE];need(len(set(refs))==23,'exact 15 distinct ancestor bindings')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<512,'bounded 512 history reserve exhausted')
 s=once(s,PREV,parent,3);s=once(s,OLD,NEW,3);s=once(s,OLD_MESSAGE,MESSAGE,2)
 s=once(s,'name: Owned Duo tiny app after bootstatus timeout V1 (not a product pass)','name: Owned Duo tiny app passive lifecycle stages V2 (not a product pass)')
 s=once(s,'duo-post-timeout-app-capability-v1.XXXXXXXX','duo-post-timeout-app-stages-v2.XXXXXXXX')
 s=once(s,'duo-post-timeout-app-capability-v1-transfer-','duo-post-timeout-app-stages-v2-transfer-',6)
 s=once(s,'name: duo-post-timeout-app-capability-v1-','name: duo-post-timeout-app-stages-v2-')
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
 check='          python3 -B '+OLD_SOURCE+'/test_probe.py "$PWD" 3>&-\n'
 s=once(s,check,check+'          python3 -I -B '+SOURCE+'/diagnostic.py check --repo "$PWD" --ref "$GITHUB_SHA" 3>&-\n'+'          python3 -B '+SOURCE+'/test_stages.py "$PWD" 3>&-\n')
 s=once(s,'phase=POST_TIMEOUT_APP_CAPABILITY_V1','phase=POST_TIMEOUT_APP_PASSIVE_STAGES_V2')
 s=once(s,OLD_SOURCE+'/diagnostic.py run --repo',SOURCE+'/diagnostic.py run --repo')
 s=once(s,OLD_OUTER+'/finalize.py prepare',DIR+'/finalize.py prepare')
 s=once(s,'DUO POST TIMEOUT APP CAPABILITY V1 CIPHERTEXT SHA256','DUO POST TIMEOUT APP PASSIVE STAGES V2 CIPHERTEXT SHA256')
 s=once(s,'DUO_POST_TIMEOUT_APP_CAPABILITY_V1_NOT_PRODUCT_PASS','DUO_POST_TIMEOUT_APP_PASSIVE_STAGES_V2_NOT_PRODUCT_PASS')
 s=once(s,'Tiny owned app diagnostic and encrypt fail receipt','Tiny owned app passive-stage diagnostic and encrypt fail receipt')
 oldtail=raw.decode().split('          phase=POST_TIMEOUT_APP_CAPABILITY_V1\n',1)[1]
 expected=oldtail.replace(OLD_SOURCE+'/diagnostic.py run --repo',SOURCE+'/diagnostic.py run --repo').replace(OLD_OUTER+'/finalize.py prepare',DIR+'/finalize.py prepare').replace('duo-post-timeout-app-capability-v1-transfer-','duo-post-timeout-app-stages-v2-transfer-').replace('name: duo-post-timeout-app-capability-v1-','name: duo-post-timeout-app-stages-v2-').replace('DUO POST TIMEOUT APP CAPABILITY V1 CIPHERTEXT SHA256','DUO POST TIMEOUT APP PASSIVE STAGES V2 CIPHERTEXT SHA256').replace('DUO_POST_TIMEOUT_APP_CAPABILITY_V1_NOT_PRODUCT_PASS','DUO_POST_TIMEOUT_APP_PASSIVE_STAGES_V2_NOT_PRODUCT_PASS')
 need(s.split('          phase=POST_TIMEOUT_APP_PASSIVE_STAGES_V2\n',1)[1]==expected,'unchanged V1 native/setup/private suffix except passive source path, finalizer and transfer identity')
 need(s.count(SOURCE+'/diagnostic.py run --repo')==1 and s.count('actions/upload-artifact@')==1 and s.count('ci/d09/seal.py fail ')==1 and 'timeout-minutes: 48' in s and 'group: duo-d09-root-273' in s and 'cancel-in-progress: false' in s and '--depth=512' in s and 'export TMPDIR="$temp"' in s and 'workflow_dispatch' not in s and 'downloadPlatform' not in s and 'downloadComponent' not in s and 'simctl' not in s and 'devicectl device ' not in s and OLD_SOURCE+'/diagnostic.py run' not in s and s.count('c.xcode();c.generator_fetch();c.generator_install()')==1,'sole exact timeout app diagnostic')
 return s,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct V4 workflow child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==text.encode(),'exact single new regular workflow bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_POST_TIMEOUT_OWNED_APP_PASSIVE_STAGES_V2_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
