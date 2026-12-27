"""Dormant F02 migration V3 confirmed-absent official runtime outer."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/f02-f03-migration-runtime-v3-outer-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/f02-f03-migration-runtime-v3-draft';FREEZE='3d619e91b8c1633309dd950f17c5fd8a0633b4c8';TREE='a723988aef990a40408e81732e2f4e94cef3d73e';FOLDER_TREE='c497af43adb24801df2081b3a31684c08b7c672b'
OLD_SOURCE='ci/f02-f03-migration-preflight-v2-draft';OLD_OUTER='ci/f02-f03-migration-preflight-v2-outer-draft';OLD_OUTER_TREE='c097963e7bc7f8895a4341f311f5e6ac9afe7c51'
ACT='6cc345539fb717a9e510f9fb99627aea53b49151';ACT_TREE='1b0299939cd892846183b8b24d17a8e75a94c34f';ACT_PARENT='e4814d4bd0d19d40cd13a7cd780a2602070e6a17';ACT_PARENT_TREE='23ddfb7c42add8b33231aaee323ea0067f0c2e4a'
OLD='.github/workflows/duo-f02-f03-real-files-migration-state-v2.yml';OLD_SHA='5683eda51ad38d2def396d8218673aaff26c58d3a9a9c57dc51ca30dfc82bbc8'
OLD_MESSAGE='Observe genuine Files F02 F03 migration with exact pre-create phase evidence V2 [duo-f02-f03-real-files-migration-state-v2]';OLD_NS='f02-f03-real-files-migration-state-v2'
DOC='c405f47cfaefef30e0d9844ee43aa9f2d3b777d6';DOC_TREE='51dfa47f7e894a5436c84e295e101b72bb57a55a';NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='d170b3ada6b489a54bb2632ec2c137719f8d621739e1c3ba99a9f39533eedd04'
RT='ci/duo-pose-runtime-install-draft/run.py';RT_SHA='d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649';RT_FREEZE='a6351de1e69a93fae2b8ef6fded8af04e3927257';RT_TREE='a7709e73cd6e0f9d279a5c4c1462f043480f76f3'
CAP='ci/coredevice-phone-capability-runtime-v2-draft/diagnostic.py';CAP_SHA='cdceb727244f297813599ca8f45657ffbf48dac209e47f80780083c6164d506f';CAP_FREEZE='8d295cb83805a06a1823a984781165502069bf05';CAP_TREE='ac21356596221ea38a2c86f3a2010defd3084e1f'
NEW='.github/workflows/duo-f02-f03-real-files-migration-state-v3.yml'
MESSAGE='Observe genuine Files F02 F03 migration with exact absent runtime provision V3 [duo-f02-f03-real-files-migration-state-v3]'
NS='f02-f03-real-files-migration-state-v3';MARKER='F02_F03_FILES_MIGRATION_STATE_ONLY_V3';STATIC='F02 F03 FILES MIGRATION V3 SOURCE ONLY OK';VERSION='F02-F03-RUNTIME-ABSENT-V3'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
PINS={
 'README.md':'c2151ef8582af5cdb57f2d2ebd390b53dbc6a37f3b8c9ccb63b8f3359b7dcf7c',
 'support.py':'85c884c8e276e6721537d01d113a7270b1d622da514bfe614e814774b0961f23',
 'runtime_policy.py':'d80c254f699ebbd1b6397e1a142c28a3da11413c7572c18654c60f134a7e28b9',
 'preflight.py':'929ac0e2a46bd09754db7d17b73afbd43bb3e0d6f501229e0e146dd9a2729b7b',
 'diagnostic.py':'54c301e8968838b1b7d1b477b89229568051de76f4fad09697ab35424cdcbb9a',
 'receipt.py':'080c9a3d8fdd27b69ee106b684b125d51ed9ae4f78a88b8f3e2907fb10d4b3b8',
 'test_runtime.py':'3fe35997da651fb6c79724b3d5225a59e667920c515ee442256465617392a9e4',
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
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',ACT_PARENT,ACT,'--').decode().strip()=='A\t'+OLD,'exact previous actual V2 activation')
 need(not git(repo,'diff','--name-status',BASE,parent,'--',*PROD),'formal scope unchanged')
 note=blob(repo,DOC,NOTE);need(sha(note)==NOTE_SHA and b'52104086576' in note and b'pre-create-toolchain-runtime' in note and b'exact-runtime-absent' in note,'exact actual runtime absence public evidence')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,parent,OLD),'exact prior actual workflow')
 t=raw.decode();block=t.split("          cat > ../inputs <<'END'\n",1)[1].split('\n          END',1)[0];pins={}
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact old input');pins[m[2]]=m[1]
 refs={}
 for r,n in re.findall(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$',t):
  need(r not in refs and int(n)==int(git(repo,'rev-list','--count',r+'..'+ACT)) and f'git merge-base --is-ancestor {r} HEAD' in t,'exact V2 historical count');refs[r]=git(repo,'rev-parse',r+'^{tree}').decode().strip()
 trees=dict(re.findall(r'(?m)^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',t))
 need(len(pins)==71 and len(refs)==20 and trees==refs,'exact prior source and ancestry inventory')
 for r,h in {ACT:ACT_TREE,ACT_PARENT:ACT_PARENT_TREE,DOC:DOC_TREE,RT_FREEZE:RT_TREE,CAP_FREEZE:CAP_TREE,FREEZE:TREE}.items():
  need(r not in refs,'unique added ancestry');refs[r]=h
 counts={}
 for r,h in refs.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==h,'exact source/actual tree');git(repo,'merge-base','--is-ancestor',r,parent)
  counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<512,'bounded512 reserve insufficient')
 need(row(repo,parent,OLD_OUTER)=='040000 tree '+OLD_OUTER_TREE+'\t'+OLD_OUTER and row(repo,parent,OLD_OUTER)==row(repo,ACT_PARENT,OLD_OUTER),'prior outer unchanged')
 need(row(repo,parent,SOURCE)=='040000 tree '+FOLDER_TREE+'\t'+SOURCE and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE),'exact V3 source folder')
 need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',SOURCE).decode().splitlines())=={SOURCE+'/'+n for n in PINS},'exact V3 source inventory')
 for n,h in PINS.items():
  p=SOURCE+'/'+n;need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,FREEZE,p))==h,'exact V3 source pin');pins[p]=h
 for p,h,r in ((RT,RT_SHA,RT_FREEZE),(CAP,CAP_SHA,CAP_FREEZE),(OLD,OLD_SHA,ACT)):
  need(p not in pins and sha(blob(repo,parent,p))==sha(blob(repo,r,p))==h,'exact official helper/previous activation');pins[p]=h
 return t,pins,refs,counts
def source(repo,parent):
 t,pins,refs,counts=prior(repo,parent);own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact new outer inventory')
 for p in own:need(p not in pins,'unique added outer pin');pins[p]=sha(blob(repo,parent,p))
 need(len(pins)==84 and len(refs)==26,'exact source/ancestry scope')
 return t,pins,refs,counts,git(repo,'rev-parse',parent+':ci').decode().strip(),git(repo,'rev-parse',ACT+':ci').decode().strip(),parent
def transform(t,pins,refs,counts,ci,oldci,parent):
 a="          cat > ../inputs <<'END'\n";b='          END\n';head,tail=t.split(a,1);_,tail=tail.split(b,1)
 start=head.index('          git cat-file -e ');end=head.index('          git ls-tree -r HEAD -- '+OLD_SOURCE,start)
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n' for r in refs)
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{h}"\n' for r,h in refs.items())
 guards+=f'          test "$(git show {DOC}:{NOTE} | shasum -a 256 | cut -d\' \' -f1)" = "{NOTE_SHA}"\n'
 guards+=f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n'
 head=head[:start]+guards+head[end:]
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2)
 head=once(head,"github.event.before == '"+ACT_PARENT+"'","github.event.before == '"+parent+"'")
 head=once(head,'          base='+ACT_PARENT+'\n','          base='+parent+'\n')
 head=once(head,'name: F02 F03 genuine Files migration state-only diagnostic V2 pre-create phase evidence','name: F02 F03 genuine Files migration V3 confirmed-absent runtime')
 head=once(head,'Genuine Files migration V2 and private pre-create diagnostic','Genuine Files migration V3 and private runtime admission')
 head=once(head,'"$runner_temp/'+OLD_NS,'"$runner_temp/'+NS,2)
 old_test='          python3 -B '+OLD_SOURCE+'/test_preflight.py "$PWD" -q 3>&-'
 tail=once(tail,old_test,old_test+'\n          python3 -B '+SOURCE+'/test_runtime.py "$PWD" -q 3>&-')
 tail=once(tail,'F02 F03 FILES MIGRATION V2 SOURCE ONLY OK',STATIC)
 tail=once(tail,'phase=FILES_MIGRATION_STATE_V2','phase=FILES_MIGRATION_STATE_V3')
 tail=once(tail,"pathlib.Path(repo)/'"+OLD_SOURCE+"'","pathlib.Path(repo)/'"+SOURCE+"'")
 tail=once(tail,"dict(schema='F02-F03-FILES-MIGRATION-NATIVE-STATE-1',run=","dict(schema='F02-F03-FILES-MIGRATION-NATIVE-STATE-1',runtimeAdmissionVersion='"+VERSION+"',run=")
 tail=once(tail,"          assert 'setupLedger' in r or (not r['diagnosticCompleted'] and r.get('blocker')=='UnexpectedInvocationExit')","          assert r['runtimeAdmissionVersion']=='"+VERSION+"'\n          assert 'setupLedger' in r or (not r['diagnosticCompleted'] and r.get('blocker')=='UnexpectedInvocationExit')")
 tail=once(tail,'F02_F03_FILES_MIGRATION_STATE_ONLY_V2',MARKER)
 tail=once(tail,OLD_NS+'-',NS+'-',3)
 text=head+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b+tail
 need(text.count('actions/upload-artifact@')==1 and '--depth=512' in text and 'timeout-minutes: 120' in text and 'duo-d09-root-273' in text and 'workflow_dispatch' not in text and text.count(SOURCE+"')")==1,'exact one original structural diagnostic')
 return text
def render(repo,parent):return transform(*source(repo,parent))
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent).encode(),'exact workflow scope and bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F02 F03 MIGRATION RUNTIME V3 SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
