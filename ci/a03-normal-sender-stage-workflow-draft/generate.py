"""Distinct dormant A03 V4 passive sender-stage outer; no dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='11be956e1111944abd4451d0bb6814b9bb7d7df3';ACT_TREE='756cb5953b67f184875dc3d36fdceb3840b9c6bc'
PREV='2cb6ba503bdab1fb4c457abc67ddd79bb90181fb'
FREEZE='0fef9bbef84fc938387857d16f7cd05378220371';TREE='de9998130fceeb564b6663b793ce0aa79b53175b'
OLD='.github/workflows/duo-a03-normal-launch-boot-inventory-retry-v3.yml';OLD_SHA='d866590b349edb7a4170e948b8f28793acba1439ab80ffc52a09f6f79f1179fd'
OLD_MESSAGE='Verify A03 normal launch with one confirmed reaped inventory timeout retry [duo-a03-normal-launch-boot-inventory-retry-v3]'
NEW='.github/workflows/duo-a03-normal-launch-sender-stage-v4.yml'
MESSAGE='Verify A03 normal launch with passive sender checkpoint stages [duo-a03-normal-launch-sender-stage-v4]'
SOURCE='ci/a03-normal-sender-stage-draft';DIR='ci/a03-normal-sender-stage-workflow-draft'
FILES=('README.md','generate.py','test_generate.py')
PINS={'README.md': 'fb8e87803d5dc6197195a8b74c0f5d7ca315228e24e58bb6febdbf4e2cbb1610', 'boot_trace.py': '7a00aa96283b005e3d4aa3e842ac7a3a91ee99f0b5159a8bd40bf2a2717a8ed8', 'pack_worker.py': 'fa01867d83f715f2dc5414febb4fa14a7880334573eeceb2d9ea6a9e369b0179', 'receipt.py': 'd05ec9648c8525c2855586cbce5e62efec7bdcaaeef73f2f4db686193d8fa10d', 'run.py': 'c1f64fe994c294c730dbff56eacd4fbae70a61f1077551796a45bd0c77493164', 'sender_trace.py': 'f72c0fac61c7eb07c668aa81229c46534b64eb727f16dd49464b1d631e48c1b7', 'test_trace.py': 'a153226495ebcce170f5f26a469d5e3a20fbd8039ac0434c6e63a36a2835df09'}
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';FORMAL=('DuoReader','Config','Share','DuoReaderUITests','project.yml');DEPTH=1024
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree','-z',ref,'--',p)
def blob(repo,ref,p):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',row(repo,ref,p)),'unsafe exact source '+p)
 return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'exact prior template anchor '+a[:80]);return s.replace(a,b)
def freeze(repo,parent,ref,tree):
 need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source freeze tree');git(repo,'merge-base','--is-ancestor',ref,parent)
def package(repo,parent,folder,names,ref=None):
 paths=git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines()
 need(set(paths)=={folder+'/'+n for n in names},'exact package inventory')
 if ref:need(row(repo,parent,folder)==row(repo,ref,folder),'immutable package tree')
 return {p:sha(blob(repo,parent,p)) for p in paths}
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','exact full parent history')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'prior actual unchanged/new unique workflow')
 for r,t in ((ACT,ACT_TREE),(FREEZE,TREE)):freeze(repo,parent,r,t)
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact actual red V3 activation')
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*FORMAL),'formal product unchanged')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and blob(repo,parent,OLD)==raw,'exact prior actual workflow bytes')
 text=raw.decode();a="          cat > ../inputs <<'END'\n";b='          END\n'
 need(text.count(a)==text.count(b)==1,'exact previous input block')
 head,tail=text.split(a,1);body,tail=tail.split(b,1);pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact unchanged previous pin')
  pins[m[2]]=m[1]
 prior_count=len(pins);need(prior_count==75,'exact previous 75-input inventory')
 extra=package(repo,parent,SOURCE,PINS,FREEZE);need(extra=={SOURCE+'/'+n:d for n,d in PINS.items()},'exact corrected V4 source')
 own=package(repo,parent,DIR,FILES);need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed V4 renderer')
 for group in ({OLD:OLD_SHA},extra,own):
  need(not set(group)&set(pins),'duplicate new source pin');pins.update(group)
 old_refs=re.findall(r'^          test "\$\(git rev-parse --verify HEAD~(\d+)\)" = "([a-f0-9]{40})"$',head,re.M)
 old_trees=dict(re.findall(r'^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',head,re.M))
 need(len(old_refs)==len(old_trees)==14 and len({r for n,r in old_refs})==14,'exact prior freeze guards')
 for n,r in old_refs:
  need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact historical first-parent offset');freeze(repo,parent,r,old_trees[r])
 refs=dict(old_trees);refs[ACT]=ACT_TREE;refs[FREEZE]=TREE;
 need(len(refs)==16,'distinct new exact source/actual refs')
 chain=git(repo,'rev-list','--first-parent','--max-count=1023',parent).decode().splitlines();counts={}
 for ref in refs:
  need(ref in chain,'bounded source ancestor unavailable');counts[ref]=chain.index(ref)+1;need(counts[ref]+8<DEPTH,'bounded1024 reserve exhausted')
 start=head.index('          test "$(git rev-parse --verify HEAD~');end=head.index('          git ls-tree -r HEAD -- ci/a03-minimal-formal-integration-draft',start)
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{counts[r]})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n' for r,t in refs.items())
 head=head[:start]+guards+head[end:]
 anchor='          git ls-tree -r HEAD -- ci/a03-normal-receipt-draft | cmp - <(git ls-tree -r 74054ba123160bc1132542816987e404f70f0665 -- ci/a03-normal-receipt-draft)\n'
 head=once(head,anchor,anchor+f'          git ls-tree -r HEAD -- {SOURCE} | cmp - <(git ls-tree -r {FREEZE} -- {SOURCE})\n')
 oldci=git(repo,'rev-parse',ACT+':ci').decode().strip()
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{oldci}"',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"')
 need(head.count(OLD)+tail.count(OLD)==4,'exact activation reference count')
 text=head.replace(OLD,NEW)+a+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+b+tail.replace(OLD,NEW)
 alias='$'+'{{ github.run_id }}'
 changes=(('phase=NORMAL_SOURCE','phase=NORMAL_SENDER_STAGE',1),('ci/a03-normal-boot-inventory-retry-draft/test_trace.py "$PWD" "$GITHUB_SHA"','ci/a03-normal-sender-stage-draft/test_trace.py "$PWD" "$GITHUB_SHA"',1),('ci/a03-normal-boot-inventory-retry-draft/run.py --repo','ci/a03-normal-sender-stage-draft/run.py --repo',1),('A03 NORMAL BOOT INVENTORY RETRY SOURCE ONLY OK','A03 NORMAL SENDER STAGE SOURCE ONLY OK',1),('A03 NORMAL BOOT INVENTORY RETRY CIPHERTEXT SHA256','A03 NORMAL SENDER STAGE CIPHERTEXT SHA256',1),('A03 NORMAL BOOT INVENTORY RETRY SEALED; VISUAL REVIEW SEPARATE','A03 NORMAL SENDER STAGE SEALED; VISUAL REVIEW SEPARATE',1),('a03-normal-boot-inventory-retry-transfer-','a03-normal-sender-stage-transfer-',4),('a03-normal-launch-boot-inventory-retry-v3-'+alias,'a03-normal-launch-sender-stage-v4-'+alias,1))
 for before,after,n in ((PREV,parent,2),(OLD_MESSAGE,MESSAGE,2),('name: A03 normal launch bounded post-boot inventory retry V3','name: A03 normal launch passive sender checkpoint stages V4',1),('Verify normal launch with private bounded inventory retry','Verify normal launch with private sender checkpoint stages',1),('a03-normal-boot-inventory-retry.XXXXXXXX','a03-normal-sender-stage.XXXXXXXX',1),*changes):
  text=once(text,before,after,n)
 text=once(text,'          grep -Fq "VERSION=\'A03-NORMAL-BOOT-3\'" ci/a03-normal-boot-inventory-retry-draft/receipt.py','          grep -Fq "VERSION=\'A03-NORMAL-SENDER-STAGE-4\'" '+SOURCE+'/receipt.py')
 oldtail=raw.decode().split('          phase=ENCRYPTOR\n',1)[1];newtail=text.split('          phase=ENCRYPTOR\n',1)[1];want=oldtail
 for before,after,_ in changes:want=want.replace(before,after)
 need(newtail==want,'unchanged reviewed execution/transfer tail except source/receipt route')
 need(len(pins)==prior_count+11 and text.count('actions/upload-artifact@')==1 and text.count(SOURCE+'/run.py --repo')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text and 'timeout-minutes: 120' in text and 'export TMPDIR="$temp"' in text,'exact one bounded new receipt route')
 return text,pins,counts
def verify(repo,parent,head):
 text,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child activation')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact one path/activation bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('A03_NORMAL_SENDER_STAGE_V4_WORKFLOW_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
