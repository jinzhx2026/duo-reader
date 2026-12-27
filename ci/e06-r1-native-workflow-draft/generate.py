"""Dormant one-path exact R1 native dual original outer; no dispatch."""
import argparse,hashlib,json,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/e06-r1-native-workflow-draft';FILES=('README.md','generate.py','run.py','test_generate.py')
ACT='e6cc0a10fb8b574008fbfd457546e73d837dbfc4';ACT_TREE='f9aa4466525ff5c683dd1d372f6cb1531467ae1a';ACT_RUN='52109817883';ACT_PARENT='50f6024d937608f28cf243b925d43e99909d11c4'
ACT_PATH='.github/workflows/duo-e06-r1-diagnostic-compile-only-v1.yml';ACT_SHA='12f14a54699da87bab9aa55341cc118c61553a54f3c9b78f3678d7eb528cb94f'
ACT_MESSAGE='Compile exact E06 R1 simulator layout diagnostics only [duo-e06-r1-diagnostic-compile-only-v1]'
SOURCE='3d2e6f6cbc7784bb6a218994cfa323b8c69bbeaf';SOURCE_TREE='f3b6cd5530cf9b68febcb752432669bb8eb474a3'
SENDER='ab00883d00e7243f462c217cf75213ce849bdef0';SENDER_TREE='ff6b811dfe4ca258efd4dd36ddd299410f84120f'
RECEIPT='51402ba9db0aee96154cad867ec62606c0ecdbbe';RECEIPT_TREE='e2b0c41c37cbffbdb64dd3b6c00f365c8a80ad8e'
TEMPLATE_ACT='b2e4813c3a1f75013cacd8ff7039b4167397e0e2';TEMPLATE_TREE='4e01629de283a2291c02724014ca46eaec6c8936';TEMPLATE_PARENT='7ab7c7e8d523dcbd3c304a4416cbb45b8776287e'
TEMPLATE='.github/workflows/duo-a03-normal-launch-original-v1.yml';TEMPLATE_SHA='ae451cd70a32cf52a55b6279579838698a0005a64b76295da736ed8675342c3a'
TEMPLATE_MESSAGE='Verify A03 normal launch anchor round trip with one untouched original [duo-a03-normal-launch-original-v1]'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';FORMAL=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
NEW='.github/workflows/duo-e06-r1-native-layout-original-v1.yml';MESSAGE='Observe exact E06 R1 passive native layout with two untouched originals [duo-e06-r1-native-layout-original-v1]'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
PACKAGES={'ci/e06-r1-native-layout-draft':(SOURCE,('README.md','UITail.swift.in','capture.py','prepare.py','test_source.py')),'ci/e06-r1-native-sender-draft':(SENDER,('README.md','sender.py','test_sender.py')),'ci/e06-r1-native-receipt-draft':(RECEIPT,('README.md','pack_worker.py','receipt.py','test_receipt.py'))}
EXTRAS=(
 'ci/epub-d09/EPUBRootTests.swift','ci/epub-d09/Courier.swift','ci/epub-d09/project.yml','ci/pdf-dual-picker-draft/root_ready.py','ci/share-persistence-draft/save_root.swift.txt','ci/epub-chapter-provenance-v2-draft/make_fixtures.py',
 'ci/e07-consent-native-draft/lifecycle.py','ci/archive-live-host-draft/host.py','ci/knowledge-two-files-host-draft/host.py','ci/archive-live-generated-v5-draft/structural.py','ci/a03-normal-launch-draft/checkpoints.py','ci/a03-normal-receipt-draft/setup.py','ci/archive-live-host-draft/original.py',
 'ci/docx-provenance-native/Decode.swift','ci/original_sample_table.py','ci/pdf-deadline-outer-draft/outer.py','ci/duo-pose-runtime-install-draft/run.py','ci/compile_inner_ticks.py','ci/archive-live-generated-v5-draft/cipher_sha.py','ci/knowledge-two-files-lifecycle-draft/prepare_build.py')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree','-z',ref,'--',p)
def blob(repo,ref,p):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',row(repo,ref,p)),'exact regular source '+p);return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'exact transform '+a[:80]);return s.replace(a,b)
def package(repo,ref,folder,names):
 rows=git(repo,'ls-tree','-r','--name-only',ref,'--',folder).decode().splitlines();need(set(rows)=={folder+'/'+n for n in names},'exact package inventory '+folder);return {p:sha(blob(repo,ref,p)) for p in rows}
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact full parent history')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',SOURCE+'..'+parent,'--',NEW) and not git(repo,'diff','--name-only',BASE,parent,'--',*FORMAL),'new workflow/formal unchanged')
 refs={ACT:ACT_TREE,SOURCE:SOURCE_TREE,SENDER:SENDER_TREE,RECEIPT:RECEIPT_TREE,TEMPLATE_ACT:TEMPLATE_TREE}
 for ref,p,message,path,digest in ((ACT,ACT_PARENT,ACT_MESSAGE,ACT_PATH,ACT_SHA),(TEMPLATE_ACT,TEMPLATE_PARENT,TEMPLATE_MESSAGE,TEMPLATE,TEMPLATE_SHA)):
  need(git(repo,'show','-s','--format=%P',ref).decode().strip()==p and git(repo,'show','-s','--format=%B',ref).decode().rstrip('\n')==message and git(repo,'diff','--no-renames','--name-status',p,ref,'--').decode().strip()=='A\t'+path and sha(blob(repo,ref,path))==digest and blob(repo,parent,path)==blob(repo,ref,path),'exact prior actual transport')
 act=blob(repo,ACT,ACT_PATH).decode();tmpl=blob(repo,TEMPLATE_ACT,TEMPLATE).decode()
 marker="          cat > ../inputs <<'END'\n";end='          END\n';body=act.split(marker,1)[1].split(end,1)[0];pins={}
 def add(p,h,ref):
  need(sha(blob(repo,parent,p))==sha(blob(repo,ref,p))==h and (p not in pins or pins[p]==h),'exact source pin '+p);pins[p]=h
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m is not None and m[2] not in pins,'exact actual R1 compiler closure');add(m[2],m[1],ACT)
 need(len(pins)==180,'exact prior real R1 compile pins')
 oldrefs=dict(re.findall(r'          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"',act))
 oldcounts=dict(re.findall(r'          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"',act))
 need(len(oldrefs)==len(oldcounts)==38 and set(oldrefs)==set(oldcounts),'exact previous actual ancestry closure')
 for ref,h in oldrefs.items():need(int(oldcounts[ref])==int(git(repo,'rev-list','--count',ref+'..'+ACT)),'actual previous count');refs[ref]=h
 for folder,(ref,names) in PACKAGES.items():
  need(row(repo,parent,folder)==row(repo,ref,folder),'frozen package tree')
  for p,h in package(repo,ref,folder,names).items():add(p,h,ref)
 for p in EXTRAS:add(p,sha(blob(repo,RECEIPT,p)),RECEIPT)
 add(ACT_PATH,ACT_SHA,ACT);add(TEMPLATE,TEMPLATE_SHA,TEMPLATE_ACT)
 for p,h in package(repo,parent,DIR,FILES).items():add(p,h,parent)
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed outer')
 counts={}
 for ref,h in refs.items():
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==h,'exact source ancestry');git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1
 need(max(counts.values())>512 and max(counts.values())+8<1024,'proved 512 insufficient; 1024 reserve')
 guards=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = "{refs[r]}"\n' for r in refs)
 guards+=''.join(f'          git ls-tree -r HEAD -- {f} | cmp - <(git ls-tree -r {r} -- {f})\n' for f,(r,_) in PACKAGES.items())
 guards+=''.join(f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",parent+":"+p).decode().strip()}"\n' for p in (*FORMAL,'ci'))
 # Adopt only the proven private transport/outer from A03 actual red run,
 # not its product, case, results or native tests.
 head=tmpl.split('# BEGIN LOCAL VERIFIED INPUTS\n',1)[0]
 middle=tmpl.split('# BEGIN LOCAL VERIFIED INPUTS\n',1)[1].split('# END LOCAL VERIFIED INPUTS',1)[0]
 tail=tmpl.split('# END LOCAL VERIFIED INPUTS',1)[1]
 start=middle.index('          git cat-file -e ') if '          git cat-file -e ' in middle else middle.index('          test "$(git rev-parse --verify HEAD~')
 finish=middle.index(marker)
 middle=middle[:start]+guards+middle[finish:]
 first,rest=middle.split(marker,1);_,rest=rest.split(end,1);middle=first+marker+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+end+rest
 text=head+'# BEGIN LOCAL VERIFIED INPUTS\n'+middle+'# END LOCAL VERIFIED INPUTS'+tail
 # Replace literal old workflow path only outside inherited checksum lines.
 text=once(text,'name: A03 normal launch fixed and continuous anchor original','name: E06 R1 passive native layout and two original recordings')
 text=once(text,'Verify normal launch and encrypt original','Verify exact passive native layout and encrypt two originals')
 text=once(text,'--depth=512','--depth=1024')
 text=once(text,TEMPLATE_MESSAGE,MESSAGE,2);text=once(text,TEMPLATE_PARENT,parent,2)
 text=once(text,'  group: duo-d09-root-273\n','  group: duo-f04-independent-host-273\n')
 text=once(text,'paths: ['+TEMPLATE+']','paths: ['+NEW+']')
 text=once(text,'printf \'%s\\n\' '+TEMPLATE+' |','printf \'%s\\n\' '+NEW+' |')
 text=once(text,'= "'+TEMPLATE+'"','= "'+NEW+'"')
 text=once(text,'git ls-tree HEAD -- '+TEMPLATE,'git ls-tree HEAD -- '+NEW)
 text=once(text,'/a03-normal.XXXXXXXX','/e06-r1-native-v1.XXXXXXXX')
 text=once(text,'a03-normal-transfer-','e06-r1-native-v1-transfer-',4)
 text=once(text,'a03-normal-launch-original-v1-${{ github.run_id }}','e06-r1-native-layout-original-v1-${{ github.run_id }}')
 text=once(text,'phase=NORMAL_SOURCE','phase=R1_SOURCE')
 text=once(text,'ci/a03-normal-launch-draft/test_source.py "$PWD"','ci/e06-r1-native-layout-draft/test_source.py "$PWD"')
 text=once(text,'ci/a03-normal-sender-draft/test_host.py "$PWD"','ci/e06-r1-native-sender-draft/test_sender.py "$PWD"')
 text=once(text,'A03_TEST_AGE="$temp/age/age" A03_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -B ci/a03-normal-receipt-draft/test_receipt.py','R1_TEST_AGE="$temp/age/age" R1_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -B ci/e06-r1-native-receipt-draft/test_receipt.py')
 text=once(text,"A03 NORMAL SOURCE ONLY OK","E06 R1 NATIVE SOURCE ONLY OK")
 text=once(text,'ci/a03-normal-receipt-draft/run.py --repo','ci/e06-r1-native-workflow-draft/run.py --repo')
 text=once(text,'A03 NORMAL CIPHERTEXT SHA256','E06 R1 NATIVE CIPHERTEXT SHA256')
 text=once(text,'A03 NORMAL SEALED; VISUAL REVIEW SEPARATE','E06 R1 NATIVE SEALED; VISUAL REVIEW PENDING')
 text=once(text,'transfer="$RUNNER_TEMP/e06-r1-native-v1-transfer-$GITHUB_RUN_ID"','runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"\n          transfer="$runner_temp/e06-r1-native-v1-transfer-$GITHUB_RUN_ID"')
 text=once(text,'test ! -e "$RUNNER_TEMP/e06-r1-native-v1-transfer-$GITHUB_RUN_ID/failed"','runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"\n          test ! -e "$runner_temp/e06-r1-native-v1-transfer-$GITHUB_RUN_ID/failed"')
 need(text.count('actions/upload-artifact@')==1 and text.count(DIR+'/run.py --repo')==1 and text.count('runs-on: xcode-27')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text and '--depth=1024' in text and 'timeout-minutes: 120' in text,'sole exact native route')
 return text,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent);need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'sole exact workflow activation bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('E06_R1_NATIVE_OUTER_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
