"""Dormant exact V4 owned Duo observed active-field display workflow."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='a50ea2e261eb4256cb5c57345bdaee4333fac1bb';ACT_TREE='0a1d32aca7f193551dc42d52171276137835091b'
PREV='f7591849ba6ed1d9eef3371c35dc2c57e77ae8fd';PREV_TREE='39a42f3146b3ec7c01fac130827f50e6ae918b10'
OLD='.github/workflows/duo-post-timeout-owned-app-pid-os-observation-v3-post-hinge-timeout-d09.yml';OLD_SHA='2f04c18c4e70f88464c93af9833060cff838bf800283b2ff021b83c43d9e6516'
OLD_MESSAGE='Observe owned Duo app PID in fresh timeout-only allocation after genuine hinge timeout [duo-post-timeout-owned-app-pid-os-observation-v3-post-hinge-timeout]'
FREEZE='506febca8653f8f37acae94d6dfea663066b4d1c';TREE='b768df7329fc79da35e74a7952e2a6ba9ad84fe2'
SOURCE='ci/duo-owned-simulator-pid-v4-draft';DIR='ci/duo-owned-simulator-pid-v4-outer-draft';FILES=('README.md','finalize.py','generate.py','test_generate.py')
OLD_SOURCE='ci/duo-owned-pid-observation-v3-draft';OLD_OUTER='ci/duo-owned-pid-observation-v3-outer-draft';OLD_SOURCE_FREEZE='8761a01a6a099f3bcc20d7cbfa06ed17321d2e95'
NEW='.github/workflows/duo-post-timeout-owned-app-simulator-pid-os-observation-v4-d09.yml';MESSAGE='Observe exact returned Duo app PID inside owned simulator with spawn help and ABI gate [duo-post-timeout-owned-app-simulator-pid-os-observation-v4]'
SOURCE_PINS={'README.md':'7ecb99172ee55712a2b19a572aaf33d535ef46ff6c721ecbaa8d722890a7df4c','diagnostic.py':'06eb2115e22bc9e4d386b257ba21ca9d88a7a6f0f123b7dc71321c376f4b877a','namespace_probe.py':'d18e4f44d3fd950434000e551974579bf4d70eaf9180cf98955978180565252b','test_namespace.py':'473e7c7a2431da52ca24a06ad680e90bbd213e98fe0cee59c0aa26364f4c1afd'}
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
 need(row(repo,parent,OLD_SOURCE)==row(repo,ACT,OLD_SOURCE)==row(repo,OLD_SOURCE_FREEZE,OLD_SOURCE) and row(repo,parent,OLD_OUTER)==row(repo,ACT,OLD_OUTER)==row(repo,PREV,OLD_OUTER),'exact immutable V3 source/outer')
 need(not row(repo,ACT,SOURCE) and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE) and set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_PINS},'exact official V4 source inventory')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact proven actual V3 transfer workflow')
 s=raw.decode();pins={}
 blocks=re.findall(r"          cat > ../inputs <<'END'\n(.*?)\n          END",s,re.S);need(len(blocks)==1,'exact V3 input block');block=blocks[0]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact V3 input pin');pins[m[2]]=m[1]
 need(len(pins)==87 and OLD not in pins,'exact prior 87 pins');pins[OLD]=OLD_SHA
 for folder in {name.rsplit('/',1)[0] for name in pins if name.startswith('ci/') and '-draft/' in name}:need(row(repo,parent,folder)==row(repo,ACT,folder),'exact immutable prior complete draft tree')
 for n,h in SOURCE_PINS.items():
  q=SOURCE+'/'+n;need(q not in pins and sha(blob(repo,parent,q))==sha(blob(repo,FREEZE,q))==h,'exact new V4 source bytes');pins[q]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact V4 outer package inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);pins[p]=sha(b)
 need(len(pins)==96 and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact 96 pins and committed renderer')
 oldrefs=re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',s);need(len(oldrefs)==31,'exact V3 ancestors')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact historical first-parent offset')
 refs=[r for _,r in oldrefs]+[ACT,PREV,FREEZE];need(len(set(refs))==34,'exact 15 distinct ancestor bindings')
 chain=git(repo,'rev-list','--first-parent','--max-count=1023',parent).decode().splitlines();counts={}
 for r in refs:
  need(r in chain,'bounded ancestor unavailable');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1;need(counts[r]+8<1024,'bounded 1024 history reserve exhausted')
 need(max(counts.values())+8>=512,'expanded history only if strict512 reserve insufficient')
 s=once(s,'--depth=512','--depth=1024')
 s=once(s,PREV,parent,3);s=once(s,OLD,NEW,3);s=once(s,OLD_MESSAGE,MESSAGE,2)
 s=once(s,'name: Owned Duo exact returned PID OS observation fresh timeout-only allocation (not a product pass)','name: Owned simulator exact returned PID OS observation V4 (not a product pass)')
 s=once(s,'duo-owned-pid-post-hinge-timeout.XXXXXXXX','duo-owned-simulator-pid-v4.XXXXXXXX')
 s=once(s,'duo-owned-pid-post-hinge-timeout-transfer-','duo-owned-simulator-pid-v4-transfer-',6)
 s=once(s,'name: duo-owned-pid-post-hinge-timeout-','name: duo-owned-simulator-pid-v4-')
 start=s.index('          test "$(git rev-parse --verify HEAD~');end=s.index('          test "$(git diff --no-renames --name-status',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())
 for line in s[start:end].splitlines():
  if re.fullmatch(r'          test "\$\(git rev-parse [a-f0-9]{40}\^\{tree\}\)" = [a-f0-9]{40}',line):guards+=line+'\n'
 for c,t in ((ACT,ACT_TREE),(PREV,PREV_TREE),(FREEZE,TREE)):guards+=f'          test "$(git rev-parse {c}^{{tree}})" = {t}\n'
 guards+=f'          test "$(git rev-list --first-parent --count HEAD)" -ge {max(counts.values())+9}\n'
 guards+=f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n'
 guards+=f'          test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\'\n'
 s=s[:start]+guards+s[end:]
 s=once(s,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 a=f'          git ls-tree -r HEAD -- {OLD_SOURCE} | cmp - <(git ls-tree -r {OLD_SOURCE_FREEZE} -- {OLD_SOURCE})\n'
 s=once(s,a,a+f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n')
 s=once(s,f'{OLD_SOURCE} {OLD_OUTER} -type l',f'{OLD_SOURCE} {OLD_OUTER} {SOURCE} {DIR} -type l')
 check='          python3 -B '+OLD_SOURCE+'/test_process.py "$PWD" 3>&-\n'
 s=once(s,check,check+'          python3 -I -B '+SOURCE+'/diagnostic.py check --repo "$PWD" --ref "$GITHUB_SHA" 3>&-\n'+'          python3 -B '+SOURCE+'/test_namespace.py "$PWD" 3>&-\n')
 s=once(s,'phase=POST_TIMEOUT_APP_PID_OS_OBSERVATION_V3','phase=POST_TIMEOUT_APP_SIMULATOR_PID_OS_OBSERVATION_V4')
 s=once(s,OLD_SOURCE+'/diagnostic.py run --repo',SOURCE+'/diagnostic.py run --repo')
 s=once(s,OLD_OUTER+'/finalize.py prepare',DIR+'/finalize.py prepare')
 s=once(s,'DUO POST TIMEOUT APP PID OS OBSERVATION V3 CIPHERTEXT SHA256','DUO POST TIMEOUT APP SIMULATOR PID OS OBSERVATION V4 CIPHERTEXT SHA256')
 s=once(s,'DUO_POST_TIMEOUT_APP_PID_OS_OBSERVATION_V3_NOT_PRODUCT_PASS','DUO_POST_TIMEOUT_APP_SIMULATOR_PID_OS_OBSERVATION_V4_NOT_PRODUCT_PASS')
 s=once(s,'Owned returned app PID observation and encrypt fail receipt','Owned simulator returned app PID observation and encrypt fail receipt')
 oldtail=raw.decode().split('          phase=POST_TIMEOUT_APP_PID_OS_OBSERVATION_V3\n',1)[1]
 expected=oldtail.replace(OLD_SOURCE+'/diagnostic.py run --repo',SOURCE+'/diagnostic.py run --repo').replace(OLD_OUTER+'/finalize.py prepare',DIR+'/finalize.py prepare').replace('duo-owned-pid-post-hinge-timeout-transfer-','duo-owned-simulator-pid-v4-transfer-').replace('name: duo-owned-pid-post-hinge-timeout-','name: duo-owned-simulator-pid-v4-').replace('DUO POST TIMEOUT APP PID OS OBSERVATION V3 CIPHERTEXT SHA256','DUO POST TIMEOUT APP SIMULATOR PID OS OBSERVATION V4 CIPHERTEXT SHA256').replace('DUO_POST_TIMEOUT_APP_PID_OS_OBSERVATION_V3_NOT_PRODUCT_PASS','DUO_POST_TIMEOUT_APP_SIMULATOR_PID_OS_OBSERVATION_V4_NOT_PRODUCT_PASS')
 need(s.split('          phase=POST_TIMEOUT_APP_SIMULATOR_PID_OS_OBSERVATION_V4\n',1)[1]==expected,'unchanged V3 native/setup/private suffix except distinct V4 source/finalizer/transfer identity')
 need(s.count(SOURCE+'/diagnostic.py run --repo')==1 and s.count('actions/upload-artifact@')==1 and s.count('ci/d09/seal.py fail ')==1 and 'timeout-minutes: 48' in s and 'group: duo-d09-root-273' in s and 'cancel-in-progress: false' in s and '--depth=1024' in s and 'export TMPDIR="$temp"' in s and 'workflow_dispatch' not in s and 'downloadPlatform' not in s and 'downloadComponent' not in s and 'simctl' not in s and 'devicectl device ' not in s and s.count('c.xcode();c.generator_fetch();c.generator_install()')==1,'sole exact timeout app diagnostic')
 return s,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct V4 workflow child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==text.encode(),'exact single new regular workflow bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_OWNED_SIMULATOR_PID_V4_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
