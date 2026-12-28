"""Distinct exact V9 initial owned process inventory from actual V8 workflow."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
ACTUAL='c1e8a01c116a99a6ca95cdcc941524251dc748cc';ACTUAL_TREE='61d0ad3ce3bff516d8599ecd8088694b32f94d68';ACTUAL_PARENT='6c8ab98eda4dfa227a734d76a7ce8b6dc53a9981'
OLD_NS='f02-f03-real-files-migration-state-v8-runner-admission';NS='f02-f03-real-files-migration-state-v9-initial-ps'
OLD='.github/workflows/duo-'+OLD_NS+'.yml';NEW='.github/workflows/duo-'+NS+'.yml'
OLD_SHA='2fca699ddc9fdb2255074c670169d85bfbc333c452a868a5e55d0ae54f4df035'
OLD_MESSAGE='Observe genuine Files F02 F03 migration with exact V8 owned runner admission [duo-'+OLD_NS+']'
MESSAGE='Observe genuine Files F02 F03 migration with exact V9 initial owned process inventory [duo-'+NS+']'
DIR='ci/f02-f03-initial-ps-v9-draft';FREEZE='f0e918ce6771f8f26302922ac3db4c1cb8e44a26';TREE='34d2d9daec3d6cd3ae491c55d047b3adb0611384';DEPTH=1024
PINS={OLD:OLD_SHA,DIR+'/README.md':'5b2561e5102411955fefe0e6988d896f8a999098ebf7968e89655fb3b15429ac',DIR+'/entrypoint.py':'aa62484d889137b81a779110babed773ca6c3520ba8f7a7ee198edbab3c4ac6f',DIR+'/initial.py':'546e309cb7ded2459b4605cbfac88a8726b5b00fbf4a6f84945c88890d675e0b',DIR+'/test_initial.py':'cc0ef5f6992bad19427b7b2e6178c850d512c06ab00700e0cfac540b70c2433d'}
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def git(*args):return sp.check_output(['git','--no-replace-objects',*args],timeout=120)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(ref,p):
 row=git('ls-tree','-z',ref,'--',p)
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',row) is not None,'exact regular input '+p)
 return git('show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact template anchor '+a[:75]);return t.replace(a,b)
def render(parent):
 need(re.fullmatch('[0-9a-f]{40}',parent) and git('rev-parse',parent).decode().strip()==parent,'exact parent')
 need(git('rev-parse','--is-shallow-repository').strip()==b'false' and not git('ls-tree',parent,'--',NEW),'full history/new path')
 for r,tree in ((ACTUAL,ACTUAL_TREE),(FREEZE,TREE)):
  need(git('rev-parse',r+'^{tree}').decode().strip()==tree,'exact freeze tree');git('merge-base','--is-ancestor',r,parent)
 need(git('show','-s','--format=%P',ACTUAL).decode().strip()==ACTUAL_PARENT and git('show','-s','--format=%B',ACTUAL).decode().rstrip('\n')==OLD_MESSAGE,'actual V8 exact trigger')
 need(not git('diff','--name-only','1cede001a6f0767e31b81f4980e47b206ff31c60',parent,'--','DuoReader','DuoReaderUITests','Config','Share','project.yml'),'unchanged formal scope')
 need(git('ls-tree','-r',parent,'--',DIR)==git('ls-tree','-r',FREEZE,'--',DIR),'exact source freeze package')
 raw=blob(ACTUAL,OLD);need(sha(raw)==OLD_SHA,'actual V8 workflow bytes')
 t=raw.decode();values={}
 pat=re.compile(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$')
 def count(m):
  r,n=m.groups();need(r not in values and int(n)==int(git('rev-list','--count',r+'..'+ACTUAL)),'exact prior ancestry count')
  git('merge-base','--is-ancestor',r,parent);values[r]=int(git('rev-list','--count',r+'..'+parent))+1
  return f'          test "$(git rev-list --count {r}..HEAD)" = "{values[r]}"'
 t=pat.sub(count,t);need(len(values)==46,'exact historical ancestry')
 ci=git('rev-parse',ACTUAL+':ci').decode().strip();newci=git('rev-parse',parent+':ci').decode().strip()
 t=once(t,f'          test "$(git rev-parse HEAD:ci)" = "{ci}"',f'          test "$(git rev-parse HEAD:ci)" = "{newci}"')
 t=once(t,OLD_MESSAGE,MESSAGE,2);t=once(t,"github.event.before == '"+ACTUAL_PARENT+"'","github.event.before == '"+parent+"'");t=once(t,"          base="+ACTUAL_PARENT,"          base="+parent)
 t=once(t,'name: F02 F03 genuine Files migration V8 owned runner admission','name: F02 F03 genuine Files migration V9 initial owned process inventory')
 t=once(t,'name: Genuine Files migration V6 and private failure origin','name: Genuine Files migration V9 exact initial owned process inventory')
 need(t.count(OLD_NS)==8,'exact alias scope');t=t.replace(OLD_NS,NS)
 start="          cat > ../inputs <<'END'\n";end='          END\n'
 need(t.count(start)==t.count(end)==1,'exact prior pin block')
 pre,tail=t.split(start,1);body,post=tail.split(end,1);pins={}
 for row in body.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',row);need(m is not None,'exact prior pin syntax');h,p=m.groups();need(p not in pins and sha(blob(ACTUAL,p))==sha(blob(parent,p))==h,'prior exact pin '+p);pins[p]=h
 need(len(pins)==133,'exact prior source pins')
 for p,h in PINS.items():
  r=ACTUAL if p==OLD else FREEZE
  need(p not in pins and sha(blob(r,p))==sha(blob(parent,p))==h,'exact added source '+p);pins[p]=h
 need(len(pins)==138,'exact new source pin count')
 extra=''
 for r,tree in ((ACTUAL,ACTUAL_TREE),(FREEZE,TREE)):
  need(r not in values,'new independent ancestry');values[r]=int(git('rev-list','--count',r+'..'+parent))+1
  extra+=f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{values[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = "{tree}"\n'
 need(max(values.values())+8<DEPTH,'bounded history1024 insufficient')
 extra+=f'          git ls-tree -r HEAD -- {DIR} | cmp - <(git ls-tree -r {FREEZE} -- {DIR})\n'
 t=pre+extra+start+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+end+post
 t=once(t,'          test -z "$(git status --short --untracked-files=all)"\n          printf \'F02 F03 FILES MIGRATION V6 SOURCE ONLY OK\\n\' >&3',f'          python3 -B {DIR}/test_initial.py "$PWD" -q 3>&-\n          test -z "$(git status --short --untracked-files=all)"\n          printf \'F02 F03 FILES MIGRATION V9 INITIAL PS SOURCE ONLY OK\\n\' >&3')
 t=once(t,'phase=FILES_MIGRATION_STATE_V6','phase=FILES_MIGRATION_STATE_V9')
 old='            python3 -I -B ci/f02-f03-runner-admission-v8-draft/entrypoint.py "$PWD" "$temp/build" "$temp/proof" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- || rc=$?\n'
 new=f'''            python3 -I -B {DIR}/entrypoint.py "$PWD" "$temp/build" "$temp/proof" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- || rc=$?
          [[ "$rc" =~ ^[0-9]{{1,3}}$ ]] && (( rc <= 255 ))
          printf 'F02 F03 MIGRATION V9 ENTRY INVOCATION EXIT %s\\n' "$rc" >&3
'''
 t=once(t,old,new)
 t=once(t,'F02_F03_FILES_MIGRATION_STATE_ONLY_V6','F02_F03_FILES_MIGRATION_STATE_ONLY_V9')
 need(t.count('--depth=1024')==1 and t.count('actions/upload-artifact@')==1 and 'workflow_dispatch' not in t,'exact native-only entry rebind')
 return t,pins,values
def verify(parent,head):
 t,_,_=render(parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git('show','-s','--format=%P',head).decode().strip()==parent,'exact direct child')
 need(git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE and git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'exact trigger/path')
 need(git('ls-tree',head,'--',NEW).startswith(b'100644 blob ') and blob(head,NEW)==t.encode(),'exact mode/bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--out',type=Path);p.add_argument('--verify-head');x=p.parse_args()
 if x.verify_head:
  need(x.out is None,'one mode');verify(x.parent,x.verify_head);print('F02_V9_WORKFLOW_SCOPE_ONLY_OK')
 else:
  need(x.out is not None,'outside output');t,pins,values=render(x.parent);out=x.out.resolve();repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve();need(out!=repo and repo not in out.parents,'outside checkout')
  dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
  with dest.open('x') as f:f.write(t)
  print('F02_V9_INITIAL_PS',len(pins),max(values.values()),sha(t.encode()),MESSAGE)
