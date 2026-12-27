"""Distinct dormant A03 V3 post-boot inventory retry outer; no dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='ceba33fa1f1ba43901ca31c42c74d68475a10da1';ACT_TREE='050cebbeed3d99da093a0ce1d9215efc0e9142ba'
PREV='3076af6891127211dc2f0cafad87e2cae8c3ed5f'
FREEZE='2d8a9044f2740a42a2cb56aefca7272351357882';TREE='740b3a016f5b601d829642bd15ad2793c5f06f78'
OLD='.github/workflows/duo-a03-normal-launch-boot-trace-v2.yml';OLD_SHA='f1506c1a509aa275473b4ef0578b7b8df3517d64e1321ca78ad26c424b5df2d5'
OLD_MESSAGE='Verify A03 normal launch with exact same-device boot command trace [duo-a03-normal-launch-boot-trace-v2]'
NEW='.github/workflows/duo-a03-normal-launch-boot-inventory-retry-v3.yml'
MESSAGE='Verify A03 normal launch with one confirmed reaped inventory timeout retry [duo-a03-normal-launch-boot-inventory-retry-v3]'
SOURCE='ci/a03-normal-boot-inventory-retry-draft';DIR='ci/a03-normal-boot-inventory-retry-workflow-draft'
FILES=('README.md','generate.py','test_generate.py')
HELPER='ci/duo-pose-afterboot-retry-draft/run.py';HELPER_SHA='9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b'
HELPER_FREEZE='9fa185f46f262776da22faec6cbe62d9a0375069';HELPER_TREE='c43b62f38400ceef5674100239debd16bee65011'
PINS={'README.md': '5ed7217eb3ce14a17a3719e64ed234f2cdccafdd3442e239fee9c7a2caaa4ffd', 'boot_trace.py': 'f300ec573d06d3bc97855d68abd2d9be705f15bdcca4b682554165a768db891f', 'pack_worker.py': '5ef73dbf0f7f39336a495cc57fed1989539a2440f54dee71014f8b4cec4b1aeb', 'receipt.py': 'f3e3fb2f249172c0ca78fc5b77f24eea5de4799440762e3b8a7b1ac780b6dc3c', 'run.py': 'c1f64fe994c294c730dbff56eacd4fbae70a61f1077551796a45bd0c77493164', 'test_trace.py': '4c626aa0448c7b46abeec2b35926ce4581c04fc37e9b01eaf70a5f017965bf52'}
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
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact actual red V2 activation')
 need(not git(repo,'diff','--name-only',BASE,parent,'--',*FORMAL),'formal product unchanged')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and blob(repo,parent,OLD)==raw,'exact prior actual workflow bytes')
 text=raw.decode();a="          cat > ../inputs <<'END'\n";b='          END\n'
 need(text.count(a)==text.count(b)==1,'exact previous input block')
 head,tail=text.split(a,1);body,tail=tail.split(b,1);pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact unchanged previous pin')
  pins[m[2]]=m[1]
 prior_count=len(pins);need(prior_count==64,'exact previous 64-input inventory')
 extra=package(repo,parent,SOURCE,PINS,FREEZE);need(extra=={SOURCE+'/'+n:d for n,d in PINS.items()},'exact corrected V3 source')
 own=package(repo,parent,DIR,FILES);need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed V3 renderer')
 need(sha(blob(repo,HELPER_FREEZE,HELPER))==sha(blob(repo,parent,HELPER))==HELPER_SHA,'exact strict collector source')
 for group in ({OLD:OLD_SHA,HELPER:HELPER_SHA},extra,own):
  need(not set(group)&set(pins),'duplicate new source pin');pins.update(group)
 old_refs=re.findall(r'^          test "\$\(git rev-parse --verify HEAD~(\d+)\)" = "([a-f0-9]{40})"$',head,re.M)
 old_trees=dict(re.findall(r'^          test "\$\(git rev-parse ([a-f0-9]{40})\^\{tree\}\)" = "([a-f0-9]{40})"$',head,re.M))
 need(len(old_refs)==len(old_trees)==11 and len({r for n,r in old_refs})==11,'exact prior freeze guards')
 for n,r in old_refs:
  need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact historical first-parent offset');freeze(repo,parent,r,old_trees[r])
 refs=dict(old_trees);refs[ACT]=ACT_TREE;refs[FREEZE]=TREE;refs[HELPER_FREEZE]=HELPER_TREE;freeze(repo,parent,HELPER_FREEZE,HELPER_TREE)
 need(len(refs)==14,'distinct new exact source/actual refs')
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
 changes=(('ci/a03-normal-boot-trace-draft/test_trace.py "$PWD" "$GITHUB_SHA"','ci/a03-normal-boot-inventory-retry-draft/test_trace.py "$PWD" "$GITHUB_SHA"',1),('ci/a03-normal-boot-trace-draft/run.py --repo','ci/a03-normal-boot-inventory-retry-draft/run.py --repo',1),('A03 NORMAL BOOT TRACE SOURCE ONLY OK','A03 NORMAL BOOT INVENTORY RETRY SOURCE ONLY OK',1),('A03 NORMAL BOOT TRACE CIPHERTEXT SHA256','A03 NORMAL BOOT INVENTORY RETRY CIPHERTEXT SHA256',1),('A03 NORMAL BOOT TRACE SEALED; VISUAL REVIEW SEPARATE','A03 NORMAL BOOT INVENTORY RETRY SEALED; VISUAL REVIEW SEPARATE',1),('a03-normal-boot-trace-transfer-','a03-normal-boot-inventory-retry-transfer-',4),('a03-normal-launch-boot-trace-v2-'+alias,'a03-normal-launch-boot-inventory-retry-v3-'+alias,1))
 for before,after,n in ((PREV,parent,2),(OLD_MESSAGE,MESSAGE,2),('name: A03 normal launch exact boot command trace V2','name: A03 normal launch bounded post-boot inventory retry V3',1),('Verify normal launch with private boot-stage trace','Verify normal launch with private bounded inventory retry',1),('a03-normal-boot-trace.XXXXXXXX','a03-normal-boot-inventory-retry.XXXXXXXX',1),*changes):
  text=once(text,before,after,n)
 text=once(text,'          grep -Fq "VERSION=\'A03-NORMAL-BOOT-2\'" ci/a03-normal-boot-trace-draft/receipt.py','          grep -Fq "VERSION=\'A03-NORMAL-BOOT-3\'" '+SOURCE+'/receipt.py')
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
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('A03_NORMAL_BOOT_INVENTORY_RETRY_V3_WORKFLOW_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
