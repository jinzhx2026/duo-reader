"""Dormant one exact bare Duo readiness rebind; no native invocation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
ACT='5a1389986782c7f5ae98c6ec8ed50d758da1a4f4';ACT_TREE='134481ffc8a2a543a5229147870882603c4c9d37'
PREV='1bb1b0f68698248396ec65b0d9a84a529746abb4'
OLD='.github/workflows/duo-current-image-bare-owned-readiness-v3.yml';OLD_SHA='bddafdfb2536e34d117fb4abd6d514ae47cff656bd11b5af9ba678a28a6c177c'
OLD_MESSAGE='Observe first allocated bare Duo 27.3 same-host runtime and owned boot readiness [duo-bare-owned-readiness-v3]'
NEW='.github/workflows/duo-current-image-bare-phase-origin-v4.yml'
MESSAGE='Observe exact owned Duo bare boot failure phase without changing native limits [duo-bare-phase-origin-v4]'
DIR='ci/duo-bare-phase-origin-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
SOURCE='ci/duo-current-image-same-host-boot-draft';FREEZE='b492d5d2dbad8520976c363d1e96a169b7bd159f';SOURCE_TREE='fbe512ea9317936e1ed492ab1468363f744680bf'
BASE='de2f9c57f752ec1bc0b961b2becc6a8107b866e5';BASE_TREE='2e43fb72cfad9054cfe19472422d89a4657184e4'
ORIGIN='ci/duo-bare-phase-origin-draft';ORIGIN_FREEZE='824313f70afeecbe7a7cca147dcb881d371fab46';ORIGIN_TREE='37b7844c3638f316f59706d400f65f56f5335db7'
ORIGIN_PINS={'README.md':'d22af97be5320191a456cbb4e9a1befbe3010f20178799aeb766a2eb22522299','origin.py':'380110fdcf4fca741b7cc9c5912398c45955add1fdc4d08f1ae3cb66fd8d2281','test_origin.py':'ddf6de7f3e2ea13c5cb11b82f96309ebbc068ec9b0534fcbd4451a415403f5ca'}
FORMAL=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def sha(x):return hashlib.sha256(x).hexdigest()
def row(repo,ref,p):return git(repo,'ls-tree','-z',ref,'--',p)
def blob(repo,ref,p):
 need(re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',row(repo,ref,p)),'exact regular blob')
 return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact prior template anchor');return s.replace(a,b)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent')
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',ACT+'..'+parent,'--',OLD,NEW),'unique new path unchanged old')
 need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==ACT_TREE and git(repo,'show','-s','--format=%P',ACT).decode().strip()==PREV and git(repo,'show','-s','--format=%B',ACT).decode().rstrip('\n')==OLD_MESSAGE and git(repo,'diff','--no-renames','--name-status',PREV,ACT,'--').decode().strip()=='A\t'+OLD,'exact actual prior timeout activation')
 need(git(repo,'rev-parse',BASE+'^{tree}').decode().strip()==BASE_TREE and git(repo,'rev-parse',FREEZE+':'+SOURCE).decode().strip()==SOURCE_TREE and row(repo,parent,SOURCE)==row(repo,FREEZE,SOURCE)==row(repo,ACT,SOURCE),'exact frozen bare readiness')
 need(not git(repo,'diff','--name-only',ACT,parent,'--',*FORMAL),'unchanged formal source')
 raw=blob(repo,ACT,OLD);need(sha(raw)==OLD_SHA and blob(repo,parent,OLD)==raw,'exact prior workflow')
 text=raw.decode();a="          cat > ../pins <<'PINS'\n";b='          PINS\n'
 head,tail=text.split(a,1);body,tail=tail.split(b,1)
 pins={}
 for line in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
  need(m and m[2] not in pins and sha(blob(repo,ACT,m[2]))==sha(blob(repo,parent,m[2]))==m[1],'exact original pin')
  pins[m[2]]=m[1]
 need(len(pins)==11,'exact inherited eleven source pins')
 paths=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(paths)=={DIR+'/'+n for n in FILES},'exact own folder')
 own={p:sha(blob(repo,parent,p)) for p in paths};need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact generator')
 need(git(repo,'rev-parse',ORIGIN_FREEZE+'^{tree}').decode().strip()==ORIGIN_TREE and row(repo,parent,ORIGIN)==row(repo,ORIGIN_FREEZE,ORIGIN),'exact official origin source')
 git(repo,'merge-base','--is-ancestor',ORIGIN_FREEZE,parent)
 extra=git(repo,'ls-tree','-r','--name-only',parent,'--',ORIGIN).decode().splitlines();need(set(extra)=={ORIGIN+'/'+n for n in ORIGIN_PINS},'exact origin inventory')
 for p in extra:need(sha(blob(repo,parent,p))==ORIGIN_PINS[p.rsplit('/',1)[1]],'exact origin pin');pins[p]=ORIGIN_PINS[p.rsplit('/',1)[1]]
 pins.update(own);pins[OLD]=OLD_SHA
 chain=git(repo,'rev-list','--first-parent','--max-count=1023',parent).decode().splitlines();counts={}
 refs={}
 for n,r in re.findall(r'HEAD~(\d+)\)" = "([a-f0-9]{40})"',head):
  need(git(repo,'rev-parse',ACT+'~'+n).decode().strip()==r,'exact inherited ancestor');refs[r]=n
 need(len(refs)==5,'exact original five guards')
 for ref in (*refs,ACT,PREV,ORIGIN_FREEZE):
  need(ref in chain,'bounded exact ancestor missing');git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=chain.index(ref)+1;need(counts[ref]+8<1024,'bounded1024 reserve exhausted')
 need(max(counts.values())+8>=512,'1024 required')
 for r,n in refs.items():head=once(head,f'HEAD~{n})" = "{r}"',f'HEAD~{counts[r]})" = "{r}"')
 oldcount=int(git(repo,'rev-list','--count',BASE+'..'+ACT))
 count=int(git(repo,'rev-list','--count',BASE+'..'+parent))+1
 head=once(head,PREV,parent,3);head=once(head,OLD,NEW,3);head=once(head,OLD_MESSAGE,MESSAGE,2);head=once(head,"= '"+str(oldcount)+"'","= '"+str(count)+"'")
 head=once(head,'name: Duo first allocated bare runtime and owned boot readiness','name: Duo exact bare owned boot phase origin')
 head=once(head,f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",ACT+":ci").decode().strip()}"',f'          test "$(git rev-parse HEAD:ci)" = "{git(repo,"rev-parse",parent+":ci").decode().strip()}"')
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{counts[r]})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n' for r in (ACT,PREV,ORIGIN_FREEZE))
 guards+=f'          git ls-tree -r HEAD -- {ORIGIN} | cmp - <(git ls-tree -r {ORIGIN_FREEZE} -- {ORIGIN})\n'
 result=head+guards+a+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+b+tail
 original_suffix=text.split("          phase=same-host\n",1)[1]
 oldentry=SOURCE+'/owned_boot.py --same-host-owned-readiness';newentry=ORIGIN+'/origin.py --same-host-owned-readiness'
 result=once(result,oldentry,newentry)
 result=once(result,'(cd '+SOURCE+'; python3 -B -m unittest -q)','python3 -B '+ORIGIN+'/test_origin.py "$PWD/'+SOURCE+'" -q')
 need(result.split("          phase=same-host\n",1)[1]==once(original_suffix,oldentry,newentry) and "github.run_attempt == '1'" in result and 'timeout-minutes: 30' in result and 'upload-artifact' not in result and 'workflow_dispatch' not in result,'unchanged native suffix/one free job')
 return result,pins,counts
def verify(repo,parent,head):
 result,_,_=render(repo,parent);need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE and git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==result.encode(),'exact only new workflow')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_BARE_PHASE_ORIGIN_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
