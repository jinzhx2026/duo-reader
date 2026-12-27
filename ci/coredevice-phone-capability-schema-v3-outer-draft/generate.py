"""Dormant exact CoreDevice ordinary phone observed-schema successor outer."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='4dd5adfe7eb78ade9a97adcf4f020a6500db8fcd';ACT_TREE='710a9e50ffb015345306c7e9f9e04a6896102afc';ACT_PARENT='b04d2219c05aee280cdb3ec64ab8a039b2e85641'
ACT_MESSAGE='Observe ordinary phone CoreDevice capability after exact absent runtime provision [duo-coredevice-phone-primary-capability-runtime-v2]'
OLD='.github/workflows/duo-coredevice-phone-primary-capability-runtime-v2.yml';OLD_SHA='ba07c23ca40a2ff590f024a0c21d9d7d5d64b7caded4fc0edb2d98e02798fdcf'
V1_SOURCE='ci/coredevice-phone-capability-runtime-v2-draft';V1_OUTER='ci/coredevice-phone-capability-runtime-v2-outer-draft'
V1_FREEZE='8d295cb83805a06a1823a984781165502069bf05';V1_TREE='ac21356596221ea38a2c86f3a2010defd3084e1f'
FREEZE='adc092966d77a78212baa4b13c65c9a9cac9997e';TREE='d98abf83c0820774f82a231bc059ad28c467a288'
SOURCE='ci/coredevice-phone-capability-schema-v3-draft';DIR='ci/coredevice-phone-capability-schema-v3-outer-draft';FILES=('README.md','generate.py','test_wiring.py')
NEW='.github/workflows/duo-coredevice-phone-primary-capability-schema-v3.yml';MESSAGE='Observe ordinary phone CoreDevice capability with exact observed primary schema [duo-coredevice-phone-primary-capability-schema-v3]'
SOURCE_PINS={'README.md':'3f9d039b067e301a39e6f1595dc3ea567952dd7370bbf17fbad858b274abf0cf','diagnostic.py':'404864675c33736702fbbc6e752723fd340621db890c099834e0f8c0a776b0c2','pack_worker.py':'78fc48c00c802135ffba0c6b11b99f4cd1f3e3f5c0d02f2286ab75e0b7238675','receipt.py':'9657192ce29bd44d6e59c7b870d741640dbd619526bf1858870aa1a6c3e0af91','run.py':'914ab190a2f1e3288a9405f1c58a3e8bd6cdffe7b6b946f14f940010c177afdb','test_capability.py':'e6d411c820634da4ca6254d920ad9aecca67b785000a47b3abdc802cf6135e4a'}
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
OUTER_MINUTES=50
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(r,*a):return sp.check_output(['git','--no-replace-objects','-C',str(r),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(r,ref,p):return git(r,'ls-tree',ref,'--',p)
def blob(r,ref,p):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\n',row(r,ref,p)),'exact regular blob '+p);return git(r,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact prior anchor '+a[:80]);return s.replace(a,b)
def split(s,a,b):
 need(s.count(a)==s.count(b)==1,'exact template boundaries');x=s.index(a)+len(a);y=s.index(b,x);return s[:x],s[x:y],s[y:]
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW),'duplicate new workflow')
 for r,t in ((ACT,ACT_TREE),(V1_FREEZE,V1_TREE),(FREEZE,TREE)):
  need(re.fullmatch('[a-f0-9]{40}',r) and re.fullmatch('[a-f0-9]{40}',t),'official V3 source freeze required');need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact official tree');git(repo,'merge-base','--is-ancestor',r,parent)
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==ACT_MESSAGE and git(repo,'diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact previous actual one-path activation')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'formal product drift')
 need(row(repo,parent,V1_SOURCE)==row(repo,V1_FREEZE,V1_SOURCE) and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'immutable old and new package trees')
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_PINS},'exact V3 source inventory')
 prior=blob(repo,ACT,OLD);need(sha(prior)==OLD_SHA and prior==blob(repo,parent,OLD),'exact actual previous template')
 t=prior.decode();a,body,b=split(t,"          cat > ../inputs <<'END'\n",'          END\n');pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m is not None,'exact old pin syntax');h,p=m.groups();need(p not in pins and sha(blob(repo,ACT,p))==sha(blob(repo,parent,p))==h,'exact previous pin '+p);pins[p]=h
 need(len(pins)==34,'34 prior inputs');pins[OLD]=OLD_SHA
 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(sha(blob(repo,parent,p))==h,'exact reviewed V3 source bytes');pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact new outer inventory')
 for n in FILES:
  p=DIR+'/'+n;raw=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==raw,'exact new outer source');pins[p]=sha(raw)
 need(len(pins)==44,'exact 44 pins')
 # Replace prior entry references outside immutable previous pin block.
 a=once(a,OLD,NEW,3)
 b=once(b,V1_SOURCE,SOURCE,6);b=once(b,V1_OUTER,DIR)
 b=once(b,V1_FREEZE,FREEZE)
 t=a+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+b
 x,old_ancestry,y=split(t,f'          test "$(git show -s --format=%P HEAD)" = "{ACT_PARENT}"\n',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",ACT+":ci").decode().strip()}"\n')
 oldrefs=re.findall(r'          test "\$\(git rev-parse --verify HEAD~(\d+)\)" = "([a-f0-9]{40})"\n          git merge-base --is-ancestor \2 HEAD\n',old_ancestry)
 need(len(oldrefs)==10 and len({r for _,r in oldrefs})==10,'exact previous ancestry count')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact actual previous ancestry')
 oldtrees=re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = ([a-f0-9]{40})\n',old_ancestry)
 need(len(oldtrees)==9,'exact old tree inventory')
 for r,tree in oldtrees:need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==tree,'exact old tree')
 refs=[r for _,r in oldrefs]+[ACT,FREEZE];need(len(set(refs))==12,'exact new ancestry inventory')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={r:chain.index(r)+1 for r in refs};need(max(counts.values())+8<512,'bounded shallow512 history')
 t=x+''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())+''.join(f'          test "$(git rev-parse {r}^{{tree}})" = {tree}\n' for r,tree in oldtrees+[(ACT,ACT_TREE),(FREEZE,TREE)])+y
 t=once(t,ACT_PARENT,parent,3)
 t=once(t,f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",ACT+":ci").decode().strip()}"\n',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n')
 t=once(t,ACT_MESSAGE,MESSAGE,2)
 t=once(t,'name: CoreDevice ordinary phone capability with exact absent runtime V2 (not a product pass)','name: CoreDevice ordinary phone capability with observed schema V3 (not a product pass)')
 need(t.count(f'timeout-minutes: {OUTER_MINUTES}')==1,'exact unchanged outer cap')
 t=once(t,'coredevice-phone-capability-runtime-v2.XXXXXXXX','coredevice-phone-capability-schema-v3.XXXXXXXX')
 t=once(t,'coredevice-phone-capability-runtime-v2-transfer-','coredevice-phone-capability-schema-v3-transfer-',7)
 t=once(t,'name: coredevice-phone-primary-capability-runtime-v2-','name: coredevice-phone-primary-capability-schema-v3-')
 t=once(t,'COREDEVICE PHONE CAPABILITY V2 CIPHERTEXT SHA256','COREDEVICE PHONE CAPABILITY V3 CIPHERTEXT SHA256')
 t=once(t,'COREDEVICE_PHONE_CAPABILITY_RUNTIME_V2_ONLY_NOT_PRODUCT_PASS','COREDEVICE_PHONE_CAPABILITY_SCHEMA_V3_ONLY_NOT_PRODUCT_PASS')
 need(t.count(SOURCE+'/run.py" --repo')==1 and V1_SOURCE+'/run.py" --repo' not in t and t.count('actions/upload-artifact@')==1 and 'workflow_dispatch' not in t and 'downloadPlatform' not in t and 'downloadComponent' not in t and 'test "$host_rc" = 1' in t,'single exact V3 sender; download only inside admitted source')
 return t,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent);need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact one path bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('COREDEVICE_PHONE_CAPABILITY_SCHEMA_V3_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
