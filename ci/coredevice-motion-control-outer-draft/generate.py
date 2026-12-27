"""Exact dormant CoreDevice motion control outer, source only."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='9a40e310ed789c34e805f8b41a14964b6806146c';ACT_TREE='610d923cf3597e02a81d2cd12fdc7663aea1067e';ACT_PARENT='c0b368d8c6270da34d245f7519456c4ba6c44b50'
ACT_MESSAGE='Observe ordinary phone CoreDevice capability with exact observed primary schema [duo-coredevice-phone-primary-capability-schema-v3]'
OLD='.github/workflows/duo-coredevice-phone-primary-capability-schema-v3.yml';OLD_SHA='1edf1b53b486c44bca8ea19e83ed0472412aa16e935a8b6aeddcdfded7480983'
V3_SOURCE='ci/coredevice-phone-capability-schema-v3-draft';V3_OUTER='ci/coredevice-phone-capability-schema-v3-outer-draft'
V3_FREEZE='adc092966d77a78212baa4b13c65c9a9cac9997e';V3_TREE='d98abf83c0820774f82a231bc059ad28c467a288'
TR_ACT='3784b411dd9d6a6ae04d804b1f2845148e300f97';TR_TREE='e917d53751e43d22aef82f8a0d085fc28b4c77d4';TR_PARENT='fbcdea85d7591d11a1c440d9e5efe2f243fe71b3'
TR_WORKFLOW='.github/workflows/duo-recorder-transport-control-v1.yml';TR_SHA='855b6f5aef03cfab41ba44b4fbd110ec17530af173aec0c8e7487c1e0a0dda91'
TR_MESSAGE='Observe standalone native original recorder transport control [duo-recorder-transport-control-v1]'
TR_FREEZE='04c3432358d6cd2717ce492d5415764a160a8deb';TR_FREEZE_TREE='1a7a959b0725070f93b4bc1acd082e7b9dfb2a24';TR_SOURCE='ci/recorder-transport-control-draft'
FREEZE='ee0431b35c06974606e1031fd65309875562e614';TREE='7c0f779fca2248ebb776033da93b544045c744fd'
SOURCE='ci/coredevice-motion-control-draft';DIR='ci/coredevice-motion-control-outer-draft';FILES=('README.md','generate.py','test_wiring.py')
NEW='.github/workflows/duo-coredevice-motion-control-v1.yml';MESSAGE='Observe ordinary phone CoreDevice synthetic motion transport [duo-coredevice-motion-control-v1]'
SOURCE_PINS={'README.md':'23d13d5a89124d31063c574359151f2e8417608db2d3160eced6ec316caf0ba9','control.py':'34e265a705e93d618adc31a5367a0fd0528ab346301ac9a195d11a33b6ce6c8e','live_start.py':'ede2e2c94ecafadbdbc8eac85b5c30d6ddbb071668a00f8da234c62ed804a5e6','pack_worker.py':'78fc48c00c802135ffba0c6b11b99f4cd1f3e3f5c0d02f2286ab75e0b7238675','receipt.py':'01f609244957d13a09d8cd2aabab165eac3e5680bc84c52f4c4f2f66c54febf5','run.py':'c779f740015039f1d70a88bc9568670500d3c2ffe7c78aabb8c9492a5a572bef','test_control.py':'fc3b0c182662d720bc516b6e69a0e26e1ee76dab1120d395ed5bbfbdc13c1407','test_live_start.py':'43c012f688437978eb23875f0588b7561ee7358af378b941442341298566678e'}
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';PRODUCT=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
OUTER_MINUTES=120 # Same original actual synthetic recorder outer cap; no extra native attempt.
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(r,*a):return sp.check_output(['git','--no-replace-objects','-C',str(r),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def row(r,ref,p):return git(r,'ls-tree',ref,'--',p)
def blob(r,ref,p):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\n',row(r,ref,p)),'exact regular blob '+p);return git(r,'show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'exact prior anchor '+a[:80]);return s.replace(a,b)
def split(s,a,b):
 need(s.count(a)==s.count(b)==1,'exact template delimiters');i=s.index(a)+len(a);j=s.index(b,i);return s[:i],s[i:j],s[j:]
def activation(repo,act,par,msg,path,pin):
 need(git(repo,'show','-s','--format=%P',act).decode().strip()==par and git(repo,'show','-s','--format=%B',act).decode().rstrip('\n')==msg and git(repo,'diff','--no-renames','--name-status',par,act,'--').decode().strip()=='A\t'+path,'exact historical direct activation')
 b=blob(repo,act,path);need(sha(b)==pin,'exact historical workflow');return b.decode()
def historic_pins(repo,head,parent,text,n):
 _,body,_=split(text,"          cat > ../inputs <<'END'\n",'          END\n');pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m is not None,'exact historical pin syntax');h,p=m.groups();need(p not in pins and sha(blob(repo,head,p))==sha(blob(repo,parent,p))==h,'exact historical pin '+p);pins[p]=h
 need(len(pins)==n,'exact historical input count');return pins
def histories(repo,head,text,n,trees_n):
 refs=re.findall(r'          test "\$\(git rev-parse --verify HEAD~(\d+)\)" = "([a-f0-9]{40})"\n          git merge-base --is-ancestor \2 HEAD\n',text)
 trees=re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = ([a-f0-9]{40})\n',text)
 need(len(refs)==n and len({r for _,r in refs})==n and len(trees)==trees_n,'exact historical ancestry inventory')
 for i,r in refs:need(git(repo,'rev-parse',head+'~'+i).decode().strip()==r,'exact historical ancestor')
 for r,t in trees:need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact historical ancestor tree')
 return [r for _,r in refs],dict(trees)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW),'duplicate new workflow')
 for c,t in ((ACT,ACT_TREE),(V3_FREEZE,V3_TREE),(TR_ACT,TR_TREE),(TR_FREEZE,TR_FREEZE_TREE),(FREEZE,TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact official tree');git(repo,'merge-base','--is-ancestor',c,parent)
 prev=activation(repo,ACT,ACT_PARENT,ACT_MESSAGE,OLD,OLD_SHA);tr=activation(repo,TR_ACT,TR_PARENT,TR_MESSAGE,TR_WORKFLOW,TR_SHA)
 need(blob(repo,parent,OLD)==prev.encode() and blob(repo,parent,TR_WORKFLOW)==tr.encode(),'immutable actual workflow templates')
 need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*PRODUCT),'formal product drift')
 for p,c in ((V3_SOURCE,V3_FREEZE),(TR_SOURCE,TR_FREEZE),(SOURCE,FREEZE)):need(row(repo,parent,p)==row(repo,c,p),'exact immutable source package')
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in SOURCE_PINS},'exact new source inventory')
 pins=historic_pins(repo,ACT,parent,prev,44);other=historic_pins(repo,TR_ACT,parent,tr,31)
 need(all(p not in pins or pins[p]==h for p,h in other.items()),'common exact source pins');pins.update(other);pins.update({OLD:OLD_SHA,TR_WORKFLOW:TR_SHA})
 for n,h in SOURCE_PINS.items():
  p=SOURCE+'/'+n;need(sha(blob(repo,parent,p))==h,'exact reviewed source');pins[p]=h
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines())=={DIR+'/'+n for n in FILES},'exact dormant outer inventory')
 for n in FILES:
  p=DIR+'/'+n;b=blob(repo,parent,p);need((repo/p).resolve()==repo/p and (repo/p).read_bytes()==b,'exact current outer');pins[p]=sha(b)
 need(len(pins)==81,'exact merged 81 input pins')
 a,_,b=split(prev,"          cat > ../inputs <<'END'\n",'          END\n');a=once(a,OLD,NEW,3)
 b=once(b,V3_SOURCE,SOURCE,6);b=once(b,V3_OUTER,DIR);b=once(b,V3_FREEZE,FREEZE)
 t=a+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+b
 x,_,y=split(t,f'          test "$(git show -s --format=%P HEAD)" = "{ACT_PARENT}"\n',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",ACT+":ci").decode().strip()}"\n')
 refs,trees=histories(repo,ACT,prev,12,11);r2,t2=histories(repo,TR_ACT,tr,5,4)
 need(all(k not in trees or trees[k]==v for k,v in t2.items()),'exact historical trees agree');trees.update(t2);trees.update({ACT:ACT_TREE,TR_ACT:TR_TREE,FREEZE:TREE})
 refs=list(dict.fromkeys(refs+r2+[ACT,TR_ACT,FREEZE]));need(len(refs)==19,'exact 19 ancestry references')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={r:chain.index(r)+1 for r in refs};need(max(counts.values())+8<512,'bounded shallow512 history')
 t=x+''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r,n in counts.items())+''.join(f'          test "$(git rev-parse {r}^{{tree}})" = {v}\n' for r,v in trees.items())+y
 t=once(t,ACT_PARENT,parent,3);t=once(t,f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",ACT+":ci").decode().strip()}"\n',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"\n');t=once(t,ACT_MESSAGE,MESSAGE,2)
 t=once(t,'name: CoreDevice ordinary phone capability with observed schema V3 (not a product pass)','name: CoreDevice ordinary phone synthetic motion transport (not a product pass)')
 t=once(t,'timeout-minutes: 50',f'timeout-minutes: {OUTER_MINUTES}');t=once(t,'coredevice-phone-capability-schema-v3.XXXXXXXX','coredevice-motion-control.XXXXXXXX')
 t=once(t,'coredevice-phone-capability-schema-v3-transfer-','coredevice-motion-control-transfer-',7)
 t=once(t,'name: coredevice-phone-primary-capability-schema-v3-','name: coredevice-motion-control-v1-')
 t=once(t,'COREDEVICE PHONE CAPABILITY V3 CIPHERTEXT SHA256','COREDEVICE MOTION CONTROL CIPHERTEXT SHA256')
 t=once(t,'COREDEVICE_PHONE_CAPABILITY_SCHEMA_V3_ONLY_NOT_PRODUCT_PASS','COREDEVICE_MOTION_CONTROL_ONLY_NOT_PRODUCT_PASS')
 # Reuse actual old strict Metal + exact XcodeGen block unchanged, not its
 # broader runtime fallback; V3 native plan is sole runtime admission.
 _,tool,_=split(tr,'          phase=TOOLCHAIN\n','          phase=RUNTIME\n')
 t=once(t,'          phase=ENCRYPTOR\n','          phase=TOOLCHAIN\n'+tool+'          phase=ENCRYPTOR\n')
 t=once(t,'          phase=PHONE_CAPABILITY\n',f'          phase=MOTION_CONTROL\n          python3 -B {SOURCE}/test_live_start.py -v 3>&-\n')
 t=once(t,SOURCE+'/test_capability.py',SOURCE+'/test_control.py')
 t=once(t,'env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp"','env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp"')
 t=once(t,'--out "$temp/citation-proof"','--work "$temp/diagnostic" --xcodegen "$temp/xcodegen-dist/xcodegen/bin/xcodegen"')
 # New ledger allowance 32MiB plus original and other logs fits old 64MiB cipher overhead.
 need(t.count(SOURCE+'/run.py" --repo')==1 and V3_SOURCE+'/run.py" --repo' not in t and TR_SOURCE+'/run.py --repo' not in t and t.count('actions/upload-artifact@')==1 and 'workflow_dispatch' not in t and 'phase=RUNTIME' not in t and 'downloadPlatform' not in t and t.count('metal.INSTALL,timeout=metal.INSTALL_TIMEOUT')==1 and 'test "$host_rc" = 1' in t,'single exact control sender and runtime scope')
 return t,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent);need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact one path bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('COREDEVICE_MOTION_CONTROL_WORKFLOW_SCOPE_ONLY')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
