"""Dormant F02 migration V5 exact owned boot inventory outer."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/f02-f03-migration-boot-v5-outer-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/f02-f03-migration-boot-v5-draft';FREEZE='e52cb53623f590d30a293a92e81c382d2f47449c';TREE='57bd6069e876b212741a5a4f27e0a72b4273cee9';FOLDER_TREE='ed937ef5e259bd7314d090788db33739082804f4'
OLD_SOURCE='ci/f02-f03-migration-metal-v4-draft';OLD_OUTER='ci/f02-f03-migration-metal-v4-outer-draft';OLD_OUTER_TREE='afd680f3d036c3d8e2d33bd4c521470e9ae37a56'
ACT='5bf0db658df31f95ec12d2cdbbc9663e24142dd3';ACT_TREE='6b6cb9f193931e2e2d4d9c2f32d2fbe0112581b8';ACT_PARENT='99f901b528d771422235c61f47d8d7acb1877810';ACT_PARENT_TREE='161bea749ce3b901c1f00fccad5c6c40ad7f8d4e'
OLD='.github/workflows/duo-f02-f03-real-files-migration-state-v4.yml';OLD_SHA='00c8014ccb8f43c8372b3ea455acec37f86897c7cb9c7c45f7ea0f38dcf7c68a'
OLD_MESSAGE='Observe genuine Files F02 F03 migration with exact missing Metal V4 [duo-f02-f03-real-files-migration-state-v4]';OLD_NS='f02-f03-real-files-migration-state-v4'
DOC='51402ba9db0aee96154cad867ec62606c0ecdbbe';DOC_TREE='e2b0c41c37cbffbdb64dd3b6c00f365c8a80ad8e';NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='095ccc98b036ef7ffe1a6d0dc4fe071c1eb55f264954f3b3b1fe2067c7c17846'
REC='ci/f02-f03-migration-metal-v4-receiver-recovery-draft';REC_FREEZE='ab00883d00e7243f462c217cf75213ce849bdef0';REC_TREE='ff6b811dfe4ca258efd4dd36ddd299410f84120f';REC_FOLDER='78b01f0538c8935b87669f4b3a94e5e92ee3af39'
REC_PINS={'README.md':'2dd051486806a8e603772c9d2d3c8224251b7db406e1445b0279f50d0a1e0fa7','recover.py':'db031c9f45f9f37b43ad18e78c4377bc9ba7ecdffdaedbd9c132ce968b51d474','test_recover.py':'e1891ade5982a22c74cb144922e5cd8b922bbbeb6b4ba41bcb7f79f0596e9db1'}
AFTER='ci/duo-pose-afterboot-retry-draft/run.py';AFTER_SHA='9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b';AFTER_FREEZE='9fa185f46f262776da22faec6cbe62d9a0375069';AFTER_TREE='c43b62f38400ceef5674100239debd16bee65011'
CLEAN='ci/exact-uuid-cleanup-v2-draft/cleanup.py';CLEAN_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f';CLEAN_FREEZE='4f61b74c1a2007704b92fcc0c60e0e29fc97619a';CLEAN_TREE='2a32ec7392d53eedaabf1041d0f5aa0e8e380ff5'
NEW='.github/workflows/duo-f02-f03-real-files-migration-state-v5.yml'
MESSAGE='Observe genuine Files F02 F03 migration with exact owned boot inventory V5 [duo-f02-f03-real-files-migration-state-v5]'
NS='f02-f03-real-files-migration-state-v5';MARKER='F02_F03_FILES_MIGRATION_STATE_ONLY_V5';STATIC='F02 F03 FILES MIGRATION V5 SOURCE ONLY OK';VERSION='F02-F03-RUNTIME-ABSENT-V3';METAL_VERSION='F02-F03-METAL-PREFIX-V4';BOOT_VERSION='F02-F03-BOOT-INVENTORY-V5';DEPTH=1024
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
PINS={
 'README.md':'c5adf80b078ac2727ba529e0f52be92380dd4faba73828f9407a3dcefd74b0e5',
 'support.py':'30b79e83647bdaeaecad0ae3dae2c3197cf6f9704ef87a82aa4ef60a819c824d',
 'runtime_policy.py':'d80c254f699ebbd1b6397e1a142c28a3da11413c7572c18654c60f134a7e28b9',
 'preflight.py':'929ac0e2a46bd09754db7d17b73afbd43bb3e0d6f501229e0e146dd9a2729b7b',
 'diagnostic.py':'2602f7f74725874fe230019c7ad197fd1993f779c2c2322421b027cdc49a4a13',
 'receipt.py':'f2bc34a8bb7d7acc0c02ca5e8b007d7acc83a841fcdf505fc4b55a33c73ef09f',
 'boot_policy.py':'4001a90c44629f99a92c71eeb81ef8da3abcf3863d1840862d962fe96d3bd0e2',
 'test_boot.py':'e3968a94c8471b43aa94f1c920111d9cdfb7a7880164a3f1da3c9a8ddd72ed09',
}
TESTS=('ci/f02-f03-files-migration-draft/test_contract.py','ci/f02-f03-files-migration-native-draft/test_native.py','ci/f02-f03-migration-preflight-v2-draft/test_preflight.py','ci/f02-f03-migration-runtime-v3-draft/test_runtime.py',OLD_SOURCE+'/test_metal.py',SOURCE+'/test_boot.py')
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
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact previous actual V4 activation')
 need(not git(repo,'diff','--name-status',BASE,parent,'--',*PROD),'formal scope unchanged')
 note=blob(repo,DOC,NOTE);need(sha(note)==NOTE_SHA and b'52111244722' in note and b'ab00883d' in note and b'80991' in note and b'16384' in note and '45秒'.encode() in note,'exact actual V4 authenticated recovery and boot blocker evidence')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact prior actual workflow')
 t=raw.decode();block=t.split("          cat > ../inputs <<'END'\n",1)[1].split('\n          END',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact old input');pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git(repo,'rev-list','--count',r+'..'+ACT)) and f'git merge-base --is-ancestor {r} HEAD' in t,'exact V4 historical count');refs[r]=git(repo,'rev-parse',r+'^{tree}').decode().strip()
 trees=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==95 and len(refs)==31 and trees==refs,'exact prior source and ancestry inventory')
 for r,h in {ACT:ACT_TREE,ACT_PARENT:ACT_PARENT_TREE,DOC:DOC_TREE,REC_FREEZE:REC_TREE,AFTER_FREEZE:AFTER_TREE,CLEAN_FREEZE:CLEAN_TREE,FREEZE:TREE}.items():
  need(r not in refs,'unique added ancestry');refs[r]=h
 counts={}
 for r,h in refs.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==h,'exact source/actual tree');git(repo,'merge-base','--is-ancestor',r,parent)
  counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<DEPTH,'bounded1024 reserve insufficient')
 need(max(counts.values())+8>=512,'previous512 reserve not yet exhausted')
 need(row(repo,parent,OLD_OUTER)=='040000 tree '+OLD_OUTER_TREE+'\t'+OLD_OUTER and row(repo,parent,OLD_OUTER)==row(repo,ACT_PARENT,OLD_OUTER),'prior outer unchanged')
 need(row(repo,parent,SOURCE)=='040000 tree '+FOLDER_TREE+'\t'+SOURCE and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'exact V5 source folder')
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in PINS},'exact V5 source inventory')
 for n,h in PINS.items():
  p=SOURCE+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact V5 source pin');pins[p]=h
 need(row(repo,parent,REC)=='040000 tree '+REC_FOLDER+'\t'+REC and row(repo,parent,REC)==row(repo,REC_FREEZE,REC),'exact actual recovery source tree')
 for n,h in REC_PINS.items():
  p=REC+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,REC_FREEZE,p))==h,'exact actual recovery source pin');pins[p]=h
 need(pins.get(CLEAN)==CLEAN_SHA and sha(blob(repo,CLEAN_FREEZE,CLEAN))==CLEAN_SHA,'exact prior strict collector pin')
 need(AFTER not in pins and sha(blob(repo,parent,AFTER))==sha(blob(repo,AFTER_FREEZE,AFTER))==AFTER_SHA,'exact strict retry source');pins[AFTER]=AFTER_SHA
 need(OLD not in pins and sha(blob(repo,parent,OLD))==OLD_SHA,'exact previous actual activation');pins[OLD]=OLD_SHA
 return t,pins,refs,counts
def source(repo,parent):
 t,pins,refs,counts=prior(repo,parent);own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact new outer inventory')
 for p in own:need(p not in pins,'unique added outer pin');pins[p]=sha(blob(repo,parent,p))
 need(len(pins)==111 and len(refs)==38,'exact source/ancestry scope')
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip(),parent
def transform(t,pins,refs,counts,ci,oldci,parent):
 a="          cat > ../inputs <<'END'\n";b='          END\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          git cat-file -e ');end=head.index('          test "$(git show 80bc0fcee5d9c200f55d36e2ba25d592d1a86833:',start)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n' for r in refs)
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 guards+=f'          test "$(git show {DOC}:{NOTE} | shasum -a 256 | cut -d\' \' -f1)" = "{NOTE_SHA}"\n'
 guards+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 guards+=f'          git ls-tree -r HEAD -- {REC} | cmp - <(git ls-tree -r {REC_FREEZE} -- {REC})\n'
 head=head[:start]+guards+head[end:]
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2)
 head=once(head,"github.event.before == '"+ACT_PARENT+"'","github.event.before == '"+parent+"'")
 head=once(head,'          base='+ACT_PARENT+'\n','          base='+parent+'\n')
 head=once(head,'name: F02 F03 genuine Files migration V4 exact missing Metal','name: F02 F03 genuine Files migration V5 exact owned boot inventory')
 head=once(head,'Genuine Files migration V4 and private runtime and Metal admission','Genuine Files migration V5 and private three-stage admission')
 head=once(head,'"$runner_temp/'+OLD_NS,'"$runner_temp/'+NS,2)
 old_test='          python3 -B '+OLD_SOURCE+'/test_metal.py "$PWD" -q 3>&-'
 tail=once(tail,old_test,old_test+'\n          python3 -B '+SOURCE+'/test_boot.py "$PWD" -q 3>&-')
 tail=once(tail,'F02 F03 FILES MIGRATION V4 SOURCE ONLY OK',STATIC)
 tail=once(tail,'phase=FILES_MIGRATION_STATE_V4','phase=FILES_MIGRATION_STATE_V5')
 tail=once(tail,"pathlib.Path(repo)/'"+OLD_SOURCE+"'","pathlib.Path(repo)/'"+SOURCE+"'")
 tail=once(tail,"metalAdmissionVersion='"+METAL_VERSION+"',run=","metalAdmissionVersion='"+METAL_VERSION+"',bootInventoryVersion='"+BOOT_VERSION+"',run=")
 tail=once(tail,"          assert r['metalAdmissionVersion']=='"+METAL_VERSION+"'","          assert r['metalAdmissionVersion']=='"+METAL_VERSION+"'\n          assert r['bootInventoryVersion']=='"+BOOT_VERSION+"'")
 tail=once(tail,'F02_F03_FILES_MIGRATION_STATE_ONLY_V4',MARKER)
 tail=once(tail,OLD_NS+'-',NS+'-',3)
 text=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 source_commands=tuple(line.split()[2] for line in text.splitlines() if line.startswith('          python3 -B '))
 need(source_commands==TESTS and all(p in pins for p in TESTS),'exact executable six source-only test paths; no recovery private payload')
 need(text.count('actions/upload-artifact@')==1 and '--depth=1024' in text and 'timeout-minutes: 120' in text and 'duo-d09-root-273' in text and 'workflow_dispatch' not in text and text.count(SOURCE+"')")==1,'exact one original structural diagnostic')
 return text
def render(repo,parent):return transform(*source(repo,parent))
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent).encode(),'exact workflow scope and bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F02 F03 MIGRATION BOOT V5 SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
