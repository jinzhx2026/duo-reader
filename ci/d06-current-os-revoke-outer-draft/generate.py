"""Dormant current D06 real OS transaction outer; exact prior transport/source."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/d06-current-os-revoke-outer-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/d06-current-os-revoke-draft';FREEZE='80bc0fcee5d9c200f55d36e2ba25d592d1a86833';TREE='2b77e847b09e4674c46e6a137f1bc2e50cccdaff'
EXEC='ci/d06-current-os-revoke-native-draft';HOST='506febca8653f8f37acae94d6dfea663066b4d1c';HOST_TREE='b768df7329fc79da35e74a7952e2a6ba9ad84fe2'
TRANSFER_ACT='f2992e6e52f46daf9bb89099d058ad4b3dc80759';TRANSFER_TREE='0f6e8a26a351da236529d5bde56397f284eb8706';TRANSFER_PARENT='91d1f343e8e8055122137afa3f0248aff3657d34';TRANSFER_PARENT_TREE='9d52a61f100116074b924e6e63eb7e3ca2fd45b6'
TRANSFER='.github/workflows/duo-d06-current-authorization-transfer-host-v1.yml';TRANSFER_SHA='646d8677a4bcbcad83dab3b0f7e622a048822d3c253c59d1c25fcc240e242cac';TRANSFER_MSG='Verify exact current D06 authorization transfer Swift host boundaries [duo-d06-current-authorization-transfer-host-v1]'
ACT='5bf0db658df31f95ec12d2cdbbc9663e24142dd3';ACT_TREE='6b6cb9f193931e2e2d4d9c2f32d2fbe0112581b8';PREV='99f901b528d771422235c61f47d8d7acb1877810';PREV_TREE='161bea749ce3b901c1f00fccad5c6c40ad7f8d4e'
OLD='.github/workflows/duo-f02-f03-real-files-migration-state-v4.yml';OLD_SHA='00c8014ccb8f43c8372b3ea455acec37f86897c7cb9c7c45f7ea0f38dcf7c68a';OLD_MESSAGE='Observe genuine Files F02 F03 migration with exact missing Metal V4 [duo-f02-f03-real-files-migration-state-v4]';OLD_NS='f02-f03-real-files-migration-state-v4'
DOC='48ab073148ce63c0dd0d1aa9fe025fc471837f6d';DOC_TREE='240df5d6c2b39e999311abe2c9b983d10c39309c';NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='597a0be285fcc8a23b521990b85e8ead886265c27fbb415327e6b30b7693d170'
SELECTED='79523b11180041ffaadcdb7b52a444a700226812';SELECTED_TREE='f3977b8ff6d90bd003c10eab9f5b573137f721b7';SELECTED_WF='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024.yml';SELECTED_SHA='edfead0d5c03c4d7d06bc2d9f2efc7b3b894a03c66fd23153815702957f9fc8a'
COMPDOC='38556b6b1240dc225e1bee7a3f69cba8a87c1e51';COMPDOC_TREE='ccab4f2d012dda7a0a0a55c9b800f4e9fdf0e815';COMPDOC_SHA='2ba5a189f6e8a13ebe915d7a4be1aab574f7332e4ff1c774d4381fd12695ea73'
BUILD='ci/k2-note-source-lifecycle-draft/build_exec.py';BUILD_REF='191ae65ea9e0b82bf4aa5af7c0ad85f2bb891a5e';BUILD_TREE='dc97a524c38dd3d79dc99ddd10432f7bda259f25';BUILD_SHA='592a000a96f224b0163f47aa13475c2aeb888e929c7e4b22b069112d24730c9e'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
NEW='.github/workflows/duo-d06-current-os-revocation-state-v1.yml';MESSAGE='Observe actual current D06 granted then revoked OS authorization and source reopen [duo-d06-current-os-revocation-state-v1]'
NS='d06-current-os-revocation-state-v1';MARKER='D06_CURRENT_OS_REVOKE_STATE_ONLY';STATIC='D06 CURRENT OS REVOKE SOURCE ONLY OK'
SCHEMA='D06-CURRENT-OS-REVOKE-STATE-1';SCOPE='actual-current-source-real-simulator-authorization-revoke-state-only'
SOURCES=((SOURCE,FREEZE,{'D06CurrentOSRevokeTests.swift':'166a164e5c20f36d78a95215dc05f11977544002a7a7a0b4dca8a4bf0de2bb10','README.md':'3934d66fffdd2ceeab4b944c2edb560f5a771c8abf164a4d9c329677601b2b51','audit.py':'7a75c416a65cba267efb5c7a2db5edc240095cd78e20dbb4f56727abf5dcd5a2','prepare.py':'17fad95bf382357eae03f22afd96ecb040c99970ad199b43aa3d7b6003ab8602','test_source.py':'5ca95b53513a14f81465d73e5f253144d7c8f2502a5748164b174e544c1ffff5'}),
 (EXEC,HOST,{'README.md':'cb660ff1994658790ae813e5afe33c77afe8a63d15fe65b392d91c8bcccfc717','invoke.py':'b9cbc6a78ff9e9de678cf57232a4f3cd2b924f44af6d742d1bfe1b7d4ec8c4be','receipt.py':'e74ae9844e64aca83b9291db7e6ed956204e847c99ae0bb372e6ec302c63f2ec','replay.py':'7f675a270329da2833f027b6b8f6cc0d41212e44e9dc50d45fd9c8b6fe078d47','support.py':'6c9693fbf716e4d03cb3ca151e86bc9a12140e51c2a665c2fe1cc2f9f93aaf1f','test_native.py':'07dc1376523deae785764f1e155bbbbcde8b57108f3b3a0edc49fadaabde9d8e','transaction.py':'7b524eaa898b2ef230873514895f64fe03c00d2acf6698ff135cc6f03c12a2d8'}))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular input '+p);return git(repo,'show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact prior workflow anchor '+a[:80]);return t.replace(a,b)
def reserve(d):
 need(type(d) is int and d>=0 and d+1+8<1024,'strict activation plus8 depth1024 reserve')
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact full parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',HOST+'..'+parent,'--',NEW),'unique new workflow')
 for p in PROD:need(row(repo,parent,p)==row(repo,BASE,p),'no formal product drift')
 pins={};refs={}
 def add(p,h,ref):
  need((p not in pins or pins[p]==h) and sha(blob(repo,ref,p))==sha(blob(repo,parent,p))==h,'exact historical input '+p);pins[p]=h
 def tree(ref,t):
  need(ref not in refs or refs[ref]==t,'compatible historical tree');need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact tree '+ref);git(repo,'merge-base','--is-ancestor',ref,parent);refs[ref]=t
 def prior(ref,t,prev,pt,path,h,msg,np,nr):
  tree(ref,t);tree(prev,pt)
  need(git(repo,'show','-s','--format=%P',ref).decode().strip()==prev and git(repo,'show','-s','--format=%B',ref).decode().rstrip('\n')==msg and git(repo,'diff','--no-renames','--name-status',prev,ref,'--').decode().strip()=='A\t'+path,'exact prior activation identity')
  raw=blob(repo,ref,path);need(sha(raw)==h and raw==blob(repo,parent,path) and not git(repo,'log','--format=%H',ref+'..'+parent,'--',path),'exact previous workflow')
  text=raw.decode();m=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END\n",text,re.S);need(m is not None,'exact old input pin block')
  seen=set()
  for line in m[1].splitlines():
   x=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(x and x[2] not in seen,'unique historical input');seen.add(x[2]);add(x[2],x[1],ref)
  ancestry=dict(re.findall(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}\n          git merge-base --is-ancestor \1 HEAD\n          test "\$\(git rev-list --count \1\.\.HEAD\)" = "([0-9]+)"\n',text))
  trees=dict(re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"\n',text))
  need(len(seen)==np and len(ancestry)==nr and set(trees)==set(ancestry),'exact historical input/ancestry inventory')
  for r,t in trees.items():need(int(ancestry[r])==int(git(repo,'rev-list','--count',r+'..'+ref)),'exact historical count');tree(r,t)
  return text,m.start(),m.end()
 prior(TRANSFER_ACT,TRANSFER_TREE,TRANSFER_PARENT,TRANSFER_PARENT_TREE,TRANSFER,TRANSFER_SHA,TRANSFER_MSG,236,60)
 text,pstart,pend=prior(ACT,ACT_TREE,PREV,PREV_TREE,OLD,OLD_SHA,OLD_MESSAGE,95,31)
 need(len(pins)==297,'exact known historical pin union')
 for r,t in ((DOC,DOC_TREE),(SELECTED,SELECTED_TREE),(COMPDOC,COMPDOC_TREE),(BUILD_REF,BUILD_TREE),(FREEZE,TREE),(HOST,HOST_TREE)):tree(r,t)
 note=blob(repo,DOC,NOTE);need(sha(note)==NOTE_SHA and b'52106802682' in note and b'complete-apple-extracted-current-authorization-transfer-synthetic-status-fetch-not-OS' in note and b'actualOSPermission/actualProvider/actualProductDurability=false' in note,'actual authenticated prior transfer only')
 note=blob(repo,COMPDOC,NOTE);need(sha(note)==COMPDOC_SHA and b'52099995241' in note and SELECTED.encode() in note and b'actualAppCompile=true, actualNativeTest=false' in note,'actual selected compile-only')
 for p,h,r in ((TRANSFER,TRANSFER_SHA,TRANSFER_ACT),(OLD,OLD_SHA,ACT),(SELECTED_WF,SELECTED_SHA,SELECTED),(BUILD,BUILD_SHA,BUILD_REF)):add(p,h,r)
 for folder,ref,hs in SOURCES:
  need(row(repo,parent,folder)==row(repo,ref,folder) and set(git(repo,'ls-tree','-r','--name-only',ref,'--',folder).decode().splitlines())=={folder+'/'+n for n in hs},'exact current source package')
  for n,h in hs.items():add(folder+'/'+n,h,ref)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed renderer')
 for p in own:pins[p]=sha(blob(repo,parent,p))
 need(len(pins)==315,'exact combined source pins')
 counts={r:int(git(repo,'rev-list','--count',r+'..'+parent))+1 for r in refs};reserve(max(counts.values())-1)
 prefix=text[:text.index('          git cat-file -e ')]
 prefix=once(prefix,PREV,parent,2);prefix=once(prefix,OLD,NEW,3);prefix=once(prefix,OLD_MESSAGE,MESSAGE,2)
 prefix=once(prefix,'name: F02 F03 genuine Files migration V4 exact missing Metal','name: D06 current real OS grant revoke and source reopen')
 prefix=once(prefix,'Genuine Files migration V4 and private runtime and Metal admission','Current real OS D06 revoke state and private diagnostic')
 prefix=once(prefix,'timeout-minutes: 120','timeout-minutes: 100')
 prefix=once(prefix,OLD_NS,NS,2)
 oldci=git(repo,'rev-parse',ACT+':ci').decode().strip();ci=git(repo,'rev-parse',parent+':ci').decode().strip()
 prefix=once(prefix,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{ci}"')
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n' for r in refs)
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in refs.items())
 for d,h in ((DOC,NOTE_SHA),(COMPDOC,COMPDOC_SHA)):guards+=f"          test \"$(git show {d}:{NOTE} | shasum -a 256 | cut -d' ' -f1)\" = \"{h}\"\n"
 body="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+"          END\n"
 tail=text[pend:]
 a=tail.index('          python3 -B ci/f02-f03-files-migration-draft/test_contract.py');z=tail.index('          test -z "$(git status',a)
 tail=tail[:a]+f'          python3 -B {EXEC}/test_native.py "$PWD" -q 3>&-\n'+tail[z:]
 tail=once(tail,'F02 F03 FILES MIGRATION V4 SOURCE ONLY OK',STATIC)
 tail=once(tail,'phase=FILES_MIGRATION_STATE_V4','phase=D06_CURRENT_OS_REVOKE')
 a=tail.index('            python3 -I -B - "$PWD" "$temp/build"');z=tail.index('          phase=SEAL',a)
 tail=tail[:a]+f'            python3 -I -B {EXEC}/invoke.py --repo "$PWD" --root "$temp/build" --out "$temp/proof" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" 3>&- || rc=$?\n'+tail[z:]
 tail=once(tail,'plain="$temp/proof/checks.json"','plain="$temp/proof/report.json"')
 tail=once(tail,"schema='F02-F03-FILES-MIGRATION-NATIVE-STATE-1',runtimeAdmissionVersion='F02-F03-RUNTIME-ABSENT-V3',metalAdmissionVersion='F02-F03-METAL-PREFIX-V4'","schema='"+SCHEMA+"'")
 tail=once(tail,'F02-F03-FILES-MIGRATION-NATIVE-STATE-1',SCHEMA)
 tail=once(tail,'actual-ordinary-phone-files-migration-structural-state-only-no-optical',SCOPE,2)
 a=tail.index("          assert r['runtimeAdmissionVersion']");z=tail.index("          print('structural-complete'",a)
 tail=tail[:a]+'''          assert 'actualOSRevocationTransaction' not in r
          if r['diagnosticCompleted']:
              assert r['stage']=='complete' and r['cleanup']['cleanupConfirmed'] is True
              assert r['grant']['complete'] is True and r['deny']['complete'] is True
          else:
              assert r.get('blocker') or not r.get('cleanup',{}).get('cleanupConfirmed',False) or r.get('stage') is not None
'''+tail[z:]
 tail=once(tail,'F02_F03_FILES_MIGRATION_STATE_ONLY_V4',MARKER)
 tail=once(tail,OLD_NS,NS,3)
 tail=once(tail,'Transfer only migration diagnostic ciphertext','Transfer only current OS state ciphertext')
 tail=once(tail,'Remove only this migration diagnostic transfer','Remove only this current OS state transfer')
 result=prefix+guards+body+tail
 need(result.count('actions/upload-artifact@')==1 and result.count(EXEC+'/invoke.py --repo')==1 and '--depth=1024' in result and 'timeout-minutes: 100' in result and 'duo-d09-root-273' in result and 'workflow_dispatch' not in result and 'exit 1' in tail,'single bounded intentional-red current OS transaction')
 return result,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact sole workflow child')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('D06 CURRENT OS REVOKE WORKFLOW SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
