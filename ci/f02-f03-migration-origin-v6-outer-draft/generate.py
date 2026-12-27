"""Dormant V6 exact V5 first allocation outer; only new private failure-origin route."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/f02-f03-migration-origin-v6-outer-draft';FILES=('README.md','generate.py','test_generate.py')
ACT='9d40d07e8722abccd880f818fce5938413d93cad';TREE='6bcf63e310cff6c0fd3319ad0656f091d0f27c6d';PARENT='bf6be82864d365721c7afd2fa28f3a564a0f5cb7';PTREE='5216a13be2f3a3473c6b9c326e648f4338570b62'
OLD='.github/workflows/duo-f02-f03-real-files-migration-state-v5-first-allocation.yml';OSHA='ae0c44b83acef4cb1609bb798ecc29a316358a37d3b12c84cdb2e8c6f521972b'
OM='Observe first allocated genuine Files F02 F03 migration with unchanged V5 boot inventory [duo-f02-f03-real-files-migration-state-v5-first-allocation]'
NEW='.github/workflows/duo-f02-f03-real-files-migration-state-v6-origin.yml';MESSAGE='Observe genuine Files F02 F03 migration with exact V6 failure origin [duo-f02-f03-real-files-migration-state-v6-origin]'
ONS='f02-f03-real-files-migration-state-v5';NS='f02-f03-real-files-migration-state-v6-origin';VERSION='F02-F03-RUNNER-FAILURE-ORIGIN-V6'
OLD_SOURCE='ci/f02-f03-migration-boot-v5-draft';SOURCE='ci/f02-f03-migration-origin-v6-draft';LOC='ci/f02-v6-phase-localization-draft'
FREEZE='9a4f21cf1abf7f453c6428248c852cd321eb5df5';FTREE='395a43196959ad8494d6a8a5894488a72a42de3f';FOLDER='699b30efd67d979195e2814ac81f1a1375e37ed1'
LREF='9527c7fabbe725349ceb2a3002745b2f15f871a3';LTREE='4f2f2e17d2fa4e84488587965680ed6ef2972899';LFOLDER='c4844df7d98c14b57145d713f0a89354b751a600'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
STATIC='F02 F03 FILES MIGRATION V6 SOURCE ONLY OK';MARKER='F02_F03_FILES_MIGRATION_STATE_ONLY_V6';DEPTH=1024
SPINS={'README.md':'7a09a99fe622f262f0ae6155260aa2654991514d9b28ec6ad7ca90a482d45bf1','bind.py':'ac4c14ab3eac5a335375f6f3358fefaea6cd05c98b871132459dd8fd52bcb812','diagnostic.py':'78823beb7b4bc3ac5d3da2a9ea7543c4a668ac256a73e2deb5817887a237ff02','receipt.py':'b9a9a2f0962dd1e58e9ac4b01872863d5f461d8766a4b44120528fecca7d23fe','test_sender_receipt.py':'9510001dcfe4c1a3e5cd8f6f36e17e2256fe94c3704737f4cc128f161dae9637'}
LPINS={'README.md':'3a8b48c0fce662bfb469c5eae50f66598c6ff84b3919b574303f0c5cdfdebd59','localize.py':'d344f9e907bbc263679ae506f4fc307f984205a4e8095e0a23ef6ae470693b1a','test_localize.py':'ba331217c8d5c029f6a7d5c10a84996e5c731bc9c35bac6b52562ffdff3ff922'}
def need(x,msg='exact V6 scope'):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular input '+p);return git(repo,'show',ref+':'+p)
def once(t,a,b,n=1):need(t.count(a)==n,'exact old anchor '+a[:80]);return t.replace(a,b)
def source(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false' and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent)
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OM and git(repo,'diff','--no-renames','--name-status',PARENT,ACT,'--').decode().strip()=='A\t'+OLD)
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW) and not git(repo,'diff','--name-status',BASE,parent,'--',*PROD))
 raw=blob(repo,ACT,OLD);need(sha(raw)==OSHA and raw==blob(repo,parent,OLD));t=raw.decode()
 block=t.split("          cat > ../inputs <<'END'\n",1)[1].split('\n          END',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1]);pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git(repo,'rev-list','--count',r+'..'+ACT)) and f'git merge-base --is-ancestor {r} HEAD' in t);refs[r]=git(repo,'rev-parse',r+'^{tree}').decode().strip()
 trees=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==111 and len(refs)==38 and refs==trees)
 for r,h in ((ACT,TREE),(PARENT,PTREE),(FREEZE,FTREE),(LREF,LTREE)):
  need(r not in refs);refs[r]=h
 counts={}
 for r,h in refs.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==h);git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<DEPTH and max(counts.values())>=512,'1024 exact reserve, real512 insufficiency')
 for folder,ref,tree,ps in ((SOURCE,FREEZE,FOLDER,SPINS),(LOC,LREF,LFOLDER,LPINS)):
  need(row(repo,parent,folder)=='040000 tree '+tree+'\t'+folder and row(repo,parent,folder)==row(repo,ref,folder))
  need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines())=={folder+'/'+n for n in ps})
  for n,h in ps.items():
   p=folder+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,ref,p))==h);pins[p]=h
 need(OLD not in pins);pins[OLD]=OSHA
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes())
 for p in own:need(p not in pins);pins[p]=sha(blob(repo,parent,p))
 need(len(pins)==123 and len(refs)==42)
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip(),parent
def transform(t,pins,refs,counts,ci,oldci,parent):
 a="          cat > ../inputs <<'END'\n";b='          END\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 # Refresh only original ancestry counts; preserve every other exact old guard.
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',head):
  head=once(head,f'          test "$(git rev-list --count {r}..HEAD)" = "{n}"',f'          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"')
 extra=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = "{refs[r]}"\n' for r in (ACT,PARENT,FREEZE,LREF))
 extra+=''.join(f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {ref} -- {folder})\n' for folder,ref in ((SOURCE,FREEZE),(LOC,LREF)))
 head+=extra
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,OLD,NEW,3);head=once(head,OM,MESSAGE,2)
 head=once(head,"github.event.before == '"+PARENT+"'","github.event.before == '"+parent+"'")
 head=once(head,'          base='+PARENT+'\n','          base='+parent+'\n')
 head=once(head,'name: F02 F03 genuine Files migration V5 exact owned boot inventory','name: F02 F03 genuine Files migration V6 exact failure origin')
 head=once(head,'Genuine Files migration V5 and private three-stage admission','Genuine Files migration V6 and private failure origin')
 oldtest='          python3 -B '+OLD_SOURCE+'/test_boot.py "$PWD" -q 3>&-'
 tail=once(tail,oldtest,oldtest+'\n          python3 -B '+LOC+'/test_localize.py "$PWD" -q 3>&-\n          python3 -B '+SOURCE+'/test_sender_receipt.py "$PWD" -q 3>&-')
 tail=once(tail,'F02 F03 FILES MIGRATION V5 SOURCE ONLY OK',STATIC)
 tail=once(tail,'phase=FILES_MIGRATION_STATE_V5','phase=FILES_MIGRATION_STATE_V6')
 tail=once(tail,"pathlib.Path(repo)/'"+OLD_SOURCE+"'","pathlib.Path(repo)/'"+SOURCE+"'")
 tail=once(tail,"bootInventoryVersion='F02-F03-BOOT-INVENTORY-V5',run=","bootInventoryVersion='F02-F03-BOOT-INVENTORY-V5',runnerFailureOriginVersion='"+VERSION+"',run=")
 x="          assert r['bootInventoryVersion']=='F02-F03-BOOT-INVENTORY-V5'"
 tail=once(tail,x,x+"\n          assert r['runnerFailureOriginVersion']=='"+VERSION+"'")
 tail=once(tail,'F02_F03_FILES_MIGRATION_STATE_ONLY_V5',MARKER)
 # Actual old transfer namespace still V5 in first-allocation workflow, replace only paths.
 head=once(head,ONS+'.XXXXXXXX',NS+'.XXXXXXXX');head=once(head,ONS+'-transfer-',NS+'-transfer-')
 tail=once(tail,ONS+'-',NS+'-',3)
 text=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 tests=tuple(line.split()[2] for line in text.splitlines() if line.startswith('          python3 -B '))
 need(len(tests)==8 and all(p in pins for p in tests) and tests[-2:]==(LOC+'/test_localize.py',SOURCE+'/test_sender_receipt.py'))
 need(text.count('actions/upload-artifact@')==1 and '--depth=1024' in text and 'timeout-minutes: 120' in text and 'duo-d09-root-273' in text and 'workflow_dispatch' not in text and text.count(SOURCE+"')")==1)
 return text
def render(repo,parent):return transform(*source(repo,parent))
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE)
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent).encode())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F02 F03 MIGRATION ORIGIN V6 SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
