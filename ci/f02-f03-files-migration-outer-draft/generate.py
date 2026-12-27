"""Dormant F02/F03 Files migration state-only diagnostic outer."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
DIR='ci/f02-f03-files-migration-outer-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/f02-f03-files-migration-native-draft';FIXTURE='ci/f02-f03-files-migration-draft'
NEW='.github/workflows/duo-f02-f03-real-files-migration-state-v1.yml'
MESSAGE='Observe genuine Files same-container F02 F03 migration state [duo-f02-f03-real-files-migration-state-v1]'
NAMESPACE='f02-f03-real-files-migration-state-v1';MARKER='F02_F03_FILES_MIGRATION_STATE_ONLY';STATIC='F02 F03 FILES MIGRATION SOURCE ONLY OK'
SCHEMA='F02-F03-FILES-MIGRATION-NATIVE-STATE-1';SCOPE='actual-ordinary-phone-files-migration-structural-state-only-no-optical'
ACT='07633a7727c959952d7b7ff09bd3235ea3782c51';ACT_TREE='a25df57282e5cd63f427d17f96f1632e5a8b8407'
OLD='.github/workflows/duo-f02-f03-minimal-app-compile-v2.yml';OLD_SHA='b99a0b4e54c3fae2e438d2b1c87c4d63500914818b76e11b196a2990b53bd707'
DOC='561d55655c66dd8d52c8c633b96793164370d107';DOC_TREE='db08aa42356e4be4addfdc2713fb82e07a84e297'
NOTE='docs/testing/DUO_273_CURRENT_ACCEPTANCE_QUEUE.md';NOTE_SHA='80614e3406b3ec4833b128f04453c9344cbc816ed69c006b962eb34b7c8f0e10';RUN='52076765157'
UI='55d38e510455739d76c2dd13c8024f02978dd9ea';UI_TREE='e90e609001c7611fc4a1616225ed3b87b3e4fda3'
NATIVE='b756b5d327232f5aef497dc4c1e0460936195a57';NATIVE_TREE='3d2f6b07bc99d0a9e258c7909d1c28beb8d267ad'
FIX='c65d541c4560e00668638d7ecf0400fb477ee9b2';FIX_TREE='6a124852f76ad6f5be7002e2c74d3f12402c10f9'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
CHANGED={'lifecycle.py':'0bec9dbd9311e511bfcbf659928430e0eccf88d224f2369d19bf004bed3cfc47','test_native.py':'08f87aa79e17fe0fc0ea3798cbc2df0d428c5b690621d1a57e1bb853bf6a65bb'}
EXTRA=('ci/knowledge-two-files-host-draft/host.py','ci/knowledge-two-files-host-draft/observer.py','ci/knowledge-two-files-draft/contract.py','ci/knowledge-two-files-ui-draft/prepare.py','ci/knowledge-two-files-ui-draft/KnowledgeRoute.swift.in','ci/txt-passage-d09/FilesPassageTests.swift','ci/duo-files-picker-draft/picker_prepare.py','ci/share-persistence-draft/save_root.swift.txt','ci/d09/Donor/Courier.swift','ci/d09/Donor/project.yml','ci/epub-d09/Courier.swift','ci/epub-d09/project.yml','ci/epub-d09/build_fixture.py','ci/combined39-b-early-receiver-draft/verify.py')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'regular exact source '+p);return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def package(repo,ref,folder):return {p:sha(blob(repo,ref,p)) for p in git(repo,'ls-tree','-r','--name-only',ref,'--',folder).decode().splitlines()}
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'unique new path and immutable actual compile workflow')
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*PROD),'no formal product change')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and blob(repo,parent,OLD)==raw,'exact actual V2 compile workflow')
 doc=blob(repo,DOC,NOTE);need(sha(doc)==NOTE_SHA and RUN.encode() in doc and ACT.encode() in doc and '真实Mac SUCCESS'.encode() in doc,'exact authenticated actual V2 compile record')
 text=raw.decode();a="          cat > ../inputs <<'END'\n";z='          END\n'
 head,tail=text.split(a,1);body,tail=tail.split(z,1);pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==m[1],'exact historical pin');pins[m[2]]=m[1]
 need(len(pins)==32,'exact 32 prior compile pins')
 def add(group):
  for p,h in group.items():need((p not in pins or pins[p]==h) and sha(blob(repo,parent,p))==h,'exact source drift '+p);pins[p]=h
 add(dict(pins));add({OLD:OLD_SHA});add({p:sha(blob(repo,NATIVE,p)) for p in EXTRA})
 old=package(repo,NATIVE,SOURCE);new=package(repo,FIX,SOURCE)
 need(set(old)==set(new)=={SOURCE+'/'+n for n in ('README.md','bridge.py','build.py','lifecycle.py','receipt.py','replay.py','test_native.py')},'exact native source inventory')
 need({p:h for p,h in new.items() if old[p]!=h}=={SOURCE+'/'+n:h for n,h in CHANGED.items()},'exact missing import successor only')
 need(row(repo,parent,SOURCE)==row(repo,FIX,SOURCE),'exact corrected native source')
 fixture=package(repo,UI,FIXTURE);need(len(fixture)==5 and row(repo,parent,FIXTURE)==row(repo,UI,FIXTURE),'exact entirety of genuine UI source');add(fixture);add(new)
 own=package(repo,parent,DIR);need(set(own)=={DIR+'/'+n for n in FILES} and blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact outer tracked source');add(own)
 start=head.index('          git cat-file -e ');end=head.index('          test "$(git show ',start)
 # Preserve historical ancestry/tree checks but recompute exact distances for new direct child.
 refs=dict(re.findall(r'git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"',head[start:end]))
 need(len(refs)==12,'exact 12 historical guards')
 refs.update({ACT:ACT_TREE,DOC:DOC_TREE,UI:UI_TREE,NATIVE:NATIVE_TREE,FIX:FIX_TREE})
 counts={}
 for ref,tree in refs.items():
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source freeze');git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1
 need(max(counts.values())+8<512,'bounded512 reserve')
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n' for r in refs)
 guards+=''.join(f'          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in refs.items())
 guards+=f'          test "$(git show {DOC}:{NOTE} | shasum -a 256 | cut -d\' \' -f1)" = "{NOTE_SHA}"\n'
 for folder,ref in ((SOURCE,FIX),(FIXTURE,UI)):guards+=f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {ref} -- {folder})\n'
 # Historical show/tree guards retained from prior V2 activation.
 head=head[:start]+guards+head[end:]
 oldparent=git(repo,'show','-s','--format=%P',ACT).decode().strip();oldmessage=git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')
 oldci=git(repo,'rev-parse',ACT+':ci').decode().strip()
 head=once(head,oldparent,parent,2);head=once(head,oldmessage,MESSAGE,2);head=once(head,OLD,NEW,3)
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"')
 head=once(head,'name: F02 F03 minimal App Share XCTest compile only Metal prefix V2','name: F02 F03 genuine Files migration state-only diagnostic')
 head=once(head,'Exact minimal compilation V2 and private diagnostic','Genuine Files migration state-only and private diagnostic')
 head=once(head,'timeout-minutes: 60','timeout-minutes: 120');head=once(head,'f02-f03-minimal-app-compile-v2.XXXXXXXX',NAMESPACE+'.XXXXXXXX');head=once(head,'f02-f03-minimal-app-compile-v2-transfer-',NAMESPACE+'-transfer-')
 # Preserve age acquisition exactly; replace only source suite and execution/receipt.
 static=tail.split('          phase=APP_COMPILE\n',1)[0]
 static=once(static,'          grep -Fq "SCHEMA=\'F02-F03-MINIMAL-APP-COMPILE-2\'" ci/f02-f03-minimal-app-compile-v2-draft/invoke.py\n','')
 static=once(static,'ci/f02-f03-minimal-app-compile-v2-draft/test_execution.py "$PWD" -q',FIXTURE+'/test_contract.py "$PWD" -q 3>&-\n          python3 -B '+SOURCE+'/test_native.py "$PWD" -q')
 static=once(static,'F02 F03 MINIMAL APP COMPILE V2 SOURCE ONLY OK',STATIC)
 native=f"""          phase=FILES_MIGRATION_STATE
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
          rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA" \\
            python3 -I -B - "$PWD" "$temp/build" "$temp/proof" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- <<'MIGRATION_ACTUAL' || rc=$?
          import pathlib,sys
          repo,build,out,run,commit=sys.argv[1:]
          sys.path.insert(0,str(pathlib.Path(repo)/'{SOURCE}'))
          import lifecycle
          raise SystemExit(lifecycle.diagnostic(repo,build,out,run,commit))
          MIGRATION_ACTUAL
          phase=SEAL
          plain="$temp/proof/checks.json"
          if [[ "$rc" != 2 ]] || [[ ! -f "$plain" || -L "$plain" ]]; then
            plain="$temp/fallback.json"
            python3 -I -B - "$plain" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- <<'MIGRATION_FALLBACK'
          import json,sys
          with open(sys.argv[1],'x') as f:json.dump(dict(schema='{SCHEMA}',run=sys.argv[2],commit=sys.argv[3],scope='{SCOPE}',productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,blocker='UnexpectedInvocationExit'),f,sort_keys=True,separators=(',',':'),ensure_ascii=False)
          MIGRATION_FALLBACK
          fi
          status="$(python3 -I -B - "$plain" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- <<'MIGRATION_ENVELOPE'
          import json,pathlib,stat,sys
          p=pathlib.Path(sys.argv[1]);s=p.lstat()
          assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=8<<20
          raw=p.read_bytes();r=json.loads(raw)
          assert json.dumps(r,sort_keys=True,separators=(',',':'),allow_nan=False).encode()==raw
          assert (r['schema'],r['run'],r['commit'],r['scope'])==('{SCHEMA}',sys.argv[2],sys.argv[3],'{SCOPE}')
          assert r['productEvidence'] is False and r['recordingAttempted'] is False and r['visual']=='not-evaluated' and type(r['diagnosticCompleted']) is bool
          print('structural-complete' if r['diagnosticCompleted'] else 'blocked')
          MIGRATION_ENVELOPE
          )"
          [[ "$status" = structural-complete || "$status" = blocked ]]
          "$temp/age/age" --encrypt --recipient "$RECIPIENT" -o "$transfer/diagnostics.age" < "$plain" 3>&-
          [[ -s "$transfer/diagnostics.age" && -f "$transfer/diagnostics.age" && ! -L "$transfer/diagnostics.age" ]]
          test "$(wc -c < "$transfer/diagnostics.age" | tr -d ' ')" -le 9437184
          test "$(find "$transfer" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = 1
          cipher_sha="$(python3 -I -B ci/archive-live-generated-v5-draft/cipher_sha.py "$transfer/diagnostics.age" 3>&-)"
          [[ "$cipher_sha" =~ ^[a-f0-9]{{64}}$ ]]
          printf '{MARKER} %s %s\\n' "$status" "$cipher_sha" >&3
"""
 ending=tail[tail.index('      - name: Transfer only minimal compile ciphertext\n'):]
 ending=ending.replace('f02-f03-minimal-app-compile-v2',NAMESPACE)
 ending=once(ending,'Transfer only minimal compile ciphertext','Transfer only migration diagnostic ciphertext')
 ending=once(ending,'Preserve actual compile and transfer outcome','Preserve intentional state-only red and actual transfer outcome')
 ending=once(ending,f'          test ! -e "$RUNNER_TEMP/{NAMESPACE}-failed-$GITHUB_RUN_ID"','          exit 1')
 ending=once(ending,'Remove only this minimal compile transfer','Remove only this migration diagnostic transfer')
 ending=once(ending,f'          rm -f -- "$RUNNER_TEMP/{NAMESPACE}-failed-$GITHUB_RUN_ID"\n','')
 result=head+a+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+z+static+native+ending
 need(result.count('actions/upload-artifact@')==1 and result.count('lifecycle.diagnostic(')==1 and 'workflow_dispatch' not in result and 'secrets.' not in result,'single dormant state-only execution')
 return result,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact one path')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F02_F03_FILES_MIGRATION_STATE_ONLY_WORKFLOW_SCOPE_OK')
 else:print(render(a.repo,a.parent)[0],end='')
