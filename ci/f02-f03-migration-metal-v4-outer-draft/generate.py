"""Dormant F02 migration V4 exact missing Metal outer."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/f02-f03-migration-metal-v4-outer-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/f02-f03-migration-metal-v4-draft';FREEZE='e9b8042a2968b59932fce56e121a2ec596912fd6';TREE='20b31206c5dc10aae473d82b3235a0528ca7823f';FOLDER_TREE='015c6a945ad4ff9d85afe4899822dece69c5694a'
OLD_SOURCE='ci/f02-f03-migration-runtime-v3-draft';OLD_OUTER='ci/f02-f03-migration-runtime-v3-outer-draft';OLD_OUTER_TREE='50511f707a59e7750be63b6e89290c5114925a87'
ACT='5cee523710c2447df5d4d9f95e07ea41b0b0c1b1';ACT_TREE='c4ea37aef370764b5af3cbc59231cf6c935e81ae';ACT_PARENT='e2f77ffeccc2a8924ea8ad6f091ed63944654498';ACT_PARENT_TREE='d2a4b63073d20b6d6209a91048e65482f80cfd6f'
OLD='.github/workflows/duo-f02-f03-real-files-migration-state-v3.yml';OLD_SHA='a375e8345e644eb30141d02b39b996f5913cbde57a3c2f604a73ba8457380b7f'
OLD_MESSAGE='Observe genuine Files F02 F03 migration with exact absent runtime provision V3 [duo-f02-f03-real-files-migration-state-v3]';OLD_NS='f02-f03-real-files-migration-state-v3'
DOC='80bc0fcee5d9c200f55d36e2ba25d592d1a86833';DOC_TREE='2b77e847b09e4674c46e6a137f1bc2e50cccdaff';NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='8ef5e8fb10a2589bc6cf59fdee6cb72d80c2f09e7b00d3c8a5388b0a02179a8a'
V5='ci/duo-pose-metal-prefix-v5-draft/run.py';V5_SHA='f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86';V5_FREEZE='68ea69846222a7edf5a37ee611438b54caa545ec';V5_TREE='2b7d394ec6fe0976af4365b70fc7a6394f3a81b1'
NEW='.github/workflows/duo-f02-f03-real-files-migration-state-v4.yml'
MESSAGE='Observe genuine Files F02 F03 migration with exact missing Metal V4 [duo-f02-f03-real-files-migration-state-v4]'
NS='f02-f03-real-files-migration-state-v4';MARKER='F02_F03_FILES_MIGRATION_STATE_ONLY_V4';STATIC='F02 F03 FILES MIGRATION V4 SOURCE ONLY OK';VERSION='F02-F03-RUNTIME-ABSENT-V3';METAL_VERSION='F02-F03-METAL-PREFIX-V4';DEPTH=1024
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
PINS={
 'README.md':'459f7f905331dffcf7a84662f7fdd25181f68d297a0f10b4ee5cbe4a23b44147',
 'support.py':'f2522bc04707d8e904c1c2dcab129f74b5ec01f4ed9509ec32df4465d16c807d',
 'runtime_policy.py':'d80c254f699ebbd1b6397e1a142c28a3da11413c7572c18654c60f134a7e28b9',
 'preflight.py':'929ac0e2a46bd09754db7d17b73afbd43bb3e0d6f501229e0e146dd9a2729b7b',
 'diagnostic.py':'194f8ea11304f028be0435fa0a615a2814c147d3c53567f4edf466edcd1be230',
 'receipt.py':'4687a58756709d18ebb835597413b7562b4e48b0f82d0f76d6bb2fa9ee2386ce',
 'test_metal.py':'ad5a1328951831f874e3a4da327343baf2c6ac0d7170e9a6b7242b87516a2d44',
}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular input '+p);return git(repo,'show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact previous workflow anchor '+a[:80]);return t.replace(a,b)
def prior(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact complete parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'prior actual route unchanged/new path unique')
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact previous actual V3 activation')
 need(not git(repo,'diff','--name-status',BASE,parent,'--',*PROD),'formal scope unchanged')
 note=blob(repo,DOC,NOTE);need(sha(note)==NOTE_SHA and b'52107504591' in note and b'exact-runtime-available' in note and b'metal-probe' in note and b'Metal Toolchain' in note,'exact actual runtime progress and Metal blocker evidence')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact prior actual workflow')
 t=raw.decode();block=t.split("          cat > ../inputs <<'END'\n",1)[1].split('\n          END',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact old input');pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git(repo,'rev-list','--count',r+'..'+ACT)) and f'git merge-base --is-ancestor {r} HEAD' in t,'exact V3 historical count');refs[r]=git(repo,'rev-parse',r+'^{tree}').decode().strip()
 trees=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==84 and len(refs)==26 and trees==refs,'exact prior source and ancestry inventory')
 for r,h in {ACT:ACT_TREE,ACT_PARENT:ACT_PARENT_TREE,DOC:DOC_TREE,V5_FREEZE:V5_TREE,FREEZE:TREE}.items():
  need(r not in refs,'unique added ancestry');refs[r]=h
 counts={}
 for r,h in refs.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==h,'exact source/actual tree');git(repo,'merge-base','--is-ancestor',r,parent)
  counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<DEPTH,'bounded1024 reserve insufficient')
 need(max(counts.values())+8>=512,'previous512 reserve not yet exhausted')
 need(row(repo,parent,OLD_OUTER)=='040000 tree '+OLD_OUTER_TREE+'\t'+OLD_OUTER and row(repo,parent,OLD_OUTER)==row(repo,ACT_PARENT,OLD_OUTER),'prior outer unchanged')
 need(row(repo,parent,SOURCE)=='040000 tree '+FOLDER_TREE+'\t'+SOURCE and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'exact V4 source folder')
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in PINS},'exact V4 source inventory')
 for n,h in PINS.items():
  p=SOURCE+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact V4 source pin');pins[p]=h
 need(pins.get(V5)==V5_SHA and sha(blob(repo,V5_FREEZE,V5))==V5_SHA,'exact previously pinned official V5 source')
 need(OLD not in pins and sha(blob(repo,parent,OLD))==OLD_SHA,'exact previous actual activation');pins[OLD]=OLD_SHA
 return t,pins,refs,counts
def source(repo,parent):
 t,pins,refs,counts=prior(repo,parent);own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact new outer inventory')
 for p in own:need(p not in pins,'unique added outer pin');pins[p]=sha(blob(repo,parent,p))
 need(len(pins)==95 and len(refs)==31,'exact source/ancestry scope')
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip(),parent
def transform(t,pins,refs,counts,ci,oldci,parent):
 a="          cat > ../inputs <<'END'\n";b='          END\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          git cat-file -e ');end=head.index('          test "$(git show c405f47cfaefef30e0d9844ee43aa9f2d3b777d6:',start)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n' for r in refs)
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 guards+=f'          test "$(git show {DOC}:{NOTE} | shasum -a 256 | cut -d\' \' -f1)" = "{NOTE_SHA}"\n'
 guards+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 head=head[:start]+guards+head[end:]
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,'--depth=512','--depth=1024')
 head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2)
 head=once(head,"github.event.before == '"+ACT_PARENT+"'","github.event.before == '"+parent+"'")
 head=once(head,'          base='+ACT_PARENT+'\n','          base='+parent+'\n')
 head=once(head,'name: F02 F03 genuine Files migration V3 confirmed-absent runtime','name: F02 F03 genuine Files migration V4 exact missing Metal')
 head=once(head,'Genuine Files migration V3 and private runtime admission','Genuine Files migration V4 and private runtime and Metal admission')
 head=once(head,'"$runner_temp/'+OLD_NS,'"$runner_temp/'+NS,2)
 old_test='          python3 -B '+OLD_SOURCE+'/test_runtime.py "$PWD" -q 3>&-'
 tail=once(tail,old_test,old_test+'\n          python3 -B '+SOURCE+'/test_metal.py "$PWD" -q 3>&-')
 tail=once(tail,'F02 F03 FILES MIGRATION V3 SOURCE ONLY OK',STATIC)
 tail=once(tail,'phase=FILES_MIGRATION_STATE_V3','phase=FILES_MIGRATION_STATE_V4')
 tail=once(tail,"pathlib.Path(repo)/'"+OLD_SOURCE+"'","pathlib.Path(repo)/'"+SOURCE+"'")
 tail=once(tail,"runtimeAdmissionVersion='"+VERSION+"',run=","runtimeAdmissionVersion='"+VERSION+"',metalAdmissionVersion='"+METAL_VERSION+"',run=")
 tail=once(tail,"          assert r['runtimeAdmissionVersion']=='"+VERSION+"'","          assert r['runtimeAdmissionVersion']=='"+VERSION+"'\n          assert r['metalAdmissionVersion']=='"+METAL_VERSION+"'")
 tail=once(tail,'F02_F03_FILES_MIGRATION_STATE_ONLY_V3',MARKER)
 tail=once(tail,OLD_NS+'-',NS+'-',3)
 text=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 need(text.count('actions/upload-artifact@')==1 and '--depth=1024' in text and 'timeout-minutes: 120' in text and 'duo-d09-root-273' in text and 'workflow_dispatch' not in text and text.count(SOURCE+"')")==1,'exact one original structural diagnostic')
 return text
def render(repo,parent):return transform(*source(repo,parent))
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent).encode(),'exact workflow scope and bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F02 F03 MIGRATION METAL V4 SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
