"""Dormant exact CoreDevice ordinary phone missing-runtime successor outer."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='d601106a39f347e021070263860492222286c78d';ACT_TREE='b637ce132643e19e6c95b2861361860477fd89c6';ACT_PARENT='c65d541c4560e00668638d7ecf0400fb477ee9b2'
ACT_MESSAGE='Observe exact ordinary phone CoreDevice primary capture capability only [duo-coredevice-phone-primary-capability-v1]'
OLD='.github/workflows/duo-coredevice-phone-primary-capability-v1.yml';OLD_SHA='466af39995c0d4e3e85ea9ae427c61d6bc92a794577b4a9c45a0261bb07e408c'
V1_SOURCE='ci/coredevice-phone-capability-draft';V1_OUTER='ci/coredevice-phone-capability-outer-draft'
V1_FREEZE='b4c541907208512c46d2cf8b7443b64dff3ca5bd';V1_TREE='3accafd296e1d087ce3fc759d7706c20a07622d0'
FREEZE='8d295cb83805a06a1823a984781165502069bf05';TREE='ac21356596221ea38a2c86f3a2010defd3084e1f'
SOURCE='ci/coredevice-phone-capability-runtime-v2-draft';DIR='ci/coredevice-phone-capability-runtime-v2-outer-draft';FILES=('README.md','generate.py','test_wiring.py')
NEW='.github/workflows/duo-coredevice-phone-primary-capability-runtime-v2.yml';MESSAGE='Observe ordinary phone CoreDevice capability after exact absent runtime provision [duo-coredevice-phone-primary-capability-runtime-v2]'
SOURCE_PINS={'README.md':'8ba37eae166f64e58e8dbb74a2513d766e28aa9a846a5a879cc13040b6a862f0','diagnostic.py':'cdceb727244f297813599ca8f45657ffbf48dac209e47f80780083c6164d506f','pack_worker.py':'78fc48c00c802135ffba0c6b11b99f4cd1f3e3f5c0d02f2286ab75e0b7238675','receipt.py':'9657192ce29bd44d6e59c7b870d741640dbd619526bf1858870aa1a6c3e0af91','run.py':'914ab190a2f1e3288a9405f1c58a3e8bd6cdffe7b6b946f14f940010c177afdb','test_capability.py':'5cd610f360e20e0ab5266f977b631718c7ebebe29dd3269a094e648469fdbba0'}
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
  need(re.fullmatch('[a-f0-9]{40}',r) and re.fullmatch('[a-f0-9]{40}',t),'official V2 source freeze required');need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact official tree');git(repo,'merge-base','--is-ancestor',r,parent)
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==ACT_MESSAGE and git(repo,'diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact previous actual one-path activation')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'formal product drift')
 need(row(repo,parent,V1_SOURCE)==row(repo,V1_FREEZE,V1_SOURCE) and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'immutable old and new package trees')
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_PINS},'exact V2 source inventory')
 prior=blob(repo,ACT,OLD);need(sha(prior)==OLD_SHA and prior==blob(repo,parent,OLD),'exact actual previous template')
 t=prior.decode();a,body,b=split(t,"          cat > ../inputs <<'END'\n",'          END\n');pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m is not None,'exact old pin syntax');h,p=m.groups();need(p not in pins and sha(blob(repo,ACT,p))==sha(blob(repo,parent,p))==h,'exact previous pin '+p);pins[p]=h
 need(len(pins)==24,'24 prior inputs');pins[OLD]=OLD_SHA
 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(sha(blob(repo,parent,p))==h,'exact reviewed V2 source bytes');pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact new outer inventory')
 for n in FILES:
  p=DIR+'/'+n;raw=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==raw,'exact new outer source');pins[p]=sha(raw)
 need(len(pins)==34,'exact 34 pins')
 # Replace prior entry references outside immutable previous pin block.
 a=once(a,OLD,NEW,3)
 b=once(b,V1_SOURCE,SOURCE,6);b=once(b,V1_OUTER,DIR)
 b=once(b,V1_FREEZE,FREEZE)
 t=a+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+b
 x,old_ancestry,y=split(t,f'          test "$(git show -s --format=%P HEAD)" = "{ACT_PARENT}"\n',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",ACT+":ci").decode().strip()}"\n')
 oldrefs=re.findall(r'          test "\$\(git rev-parse --verify HEAD~(\d+)\)" = "([a-f0-9]{40})"\n          git merge-base --is-ancestor \2 HEAD\n',old_ancestry)
 need(len(oldrefs)==8 and len({r for _,r in oldrefs})==8,'exact previous ancestry count')
 for n,r in oldrefs:need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact actual previous ancestry')
 oldtrees=re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = ([a-f0-9]{40})\n',old_ancestry)
 need(len(oldtrees)==7,'exact old tree inventory')
 for r,tree in oldtrees:need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==tree,'exact old tree')
 refs=[r for _,r in oldrefs]+[ACT,FREEZE];need(len(set(refs))==10,'exact new ancestry inventory')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={r:chain.index(r)+1 for r in refs};need(max(counts.values())+8<512,'bounded shallow512 history')
 t=x+''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())+''.join(f'          test "$(git rev-parse {r}^{{tree}})" = {tree}\n' for r,tree in oldtrees+[(ACT,ACT_TREE),(FREEZE,TREE)])+y
 t=once(t,ACT_PARENT,parent,3)
 t=once(t,f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",ACT+":ci").decode().strip()}"\n',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n')
 t=once(t,ACT_MESSAGE,MESSAGE,2)
 t=once(t,'name: CoreDevice ordinary phone primary capture capability only (not a product pass)','name: CoreDevice ordinary phone capability with exact absent runtime V2 (not a product pass)')
 t=once(t,'timeout-minutes: 30',f'timeout-minutes: {OUTER_MINUTES}')
 t=once(t,'coredevice-phone-capability.XXXXXXXX','coredevice-phone-capability-runtime-v2.XXXXXXXX')
 t=once(t,'coredevice-phone-capability-transfer-','coredevice-phone-capability-runtime-v2-transfer-',7)
 t=once(t,'name: coredevice-phone-primary-capability-v1-','name: coredevice-phone-primary-capability-runtime-v2-')
 t=once(t,'COREDEVICE PHONE CAPABILITY CIPHERTEXT SHA256','COREDEVICE PHONE CAPABILITY V2 CIPHERTEXT SHA256')
 t=once(t,'COREDEVICE_PHONE_CAPABILITY_ONLY_NOT_PRODUCT_PASS','COREDEVICE_PHONE_CAPABILITY_RUNTIME_V2_ONLY_NOT_PRODUCT_PASS')
 need(t.count(SOURCE+'/run.py" --repo')==1 and V1_SOURCE+'/run.py" --repo' not in t and t.count('actions/upload-artifact@')==1 and 'workflow_dispatch' not in t and 'downloadPlatform' not in t and 'downloadComponent' not in t and 'test "$host_rc" = 1' in t,'single exact V2 sender; download only inside admitted source')
 return t,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent);need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact one path bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('COREDEVICE_PHONE_CAPABILITY_RUNTIME_V2_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
