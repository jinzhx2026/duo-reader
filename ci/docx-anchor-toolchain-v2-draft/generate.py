"""Dormant exact depth512 DOCX outer with only prerequisite replacement."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
DIR='ci/docx-anchor-toolchain-v2-draft'
OLD='ci/docx-anchor-semantic-depth512-workflow-draft'
FREEZE='7e1cf71a0f3f2fdfb1adf37bc5fe599a1019f778'
TREE='d9b9e088ae81f8dfe8b3f64e5219ac29cf488fb6'
OLD_SHA='81ea1ea5b2be4bc23c873b1d7b304da848a10a874c876176865fc2121d39b995'
NEW='.github/workflows/duo-docx-anchor-toolchain-v2-d09.yml'
MESSAGE='Verify actual long DOCX nonzero restoration with exact 27.3 Metal runtime prerequisites V2 [duo-docx-anchor-toolchain-v2]'
FILES=('README.md','generate.py','setup.py','test_setup.py','test_wiring.py')
FREEZES={FREEZE:TREE,'74054ba123160bc1132542816987e404f70f0665':'406410481e846c01c624e2fc45b054bad5300c98','68ea69846222a7edf5a37ee611438b54caa545ec':'2b7d394ec6fe0976af4365b70fc7a6394f3a81b1','a6351de1e69a93fae2b8ef6fded8af04e3927257':'a7709e73cd6e0f9d279a5c4c1462f043480f76f3','4f61b74c1a2007704b92fcc0c60e0e29fc97619a':'2a32ec7392d53eedaabf1041d0f5aa0e8e380ff5'}
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def git(*args):return sp.check_output(['git','--no-replace-objects',*args],timeout=120)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(ref,p):
 need(re.fullmatch(r'100644 blob [0-9a-f]{40}\t'+re.escape(p),git('ls-tree',ref,'--',p).decode().strip()),'regular exact path '+p)
 b=git('show',ref+':'+p);need(Path(p).read_bytes()==b and not Path(p).is_symlink(),'local exact source '+p);return b
def module(raw,p,name):
 if str(p)==OLD+'/generate.py':
  raw=raw.replace(b'for n in (512,)',b'for n in (1024,)').replace(b'--depth=512 ',b'--depth=1024 ').replace(b'count+1<=512',b'count+1<=1024')
 m=types.ModuleType(name);m.__file__=str(Path(p).resolve());exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact template anchor '+a[:70]);return t.replace(a,b)
def render(parent):
 need(re.fullmatch('[0-9a-f]{40}',parent) and git('rev-parse',parent+'^{commit}').decode().strip()==parent and git('rev-parse','--is-shallow-repository').strip()==b'false','exact full history')
 need(not git('ls-tree',parent,'--',NEW),'fresh path')
 need(not git('log','--format=%H','-G','docx-anchor-toolchain-v2-draft/setup.py',FREEZE+'..'+parent,'--','.github/workflows'),'prior native activation, review')
 for ref,h in FREEZES.items():
  need(git('rev-parse',ref+'^{tree}').decode().strip()==h,'exact prior tree');git('merge-base','--is-ancestor',ref,parent)
 need(git('ls-tree','-r',parent,'--',OLD)==git('ls-tree','-r',FREEZE,'--',OLD),'prior exact package')
 op=OLD+'/generate.py';oldraw=blob(parent,op);need(sha(oldraw)==OLD_SHA,'exact prior renderer')
 old=module(oldraw,op,'docx_old_depth512');t,pins=old.render(parent)
 need(len(pins)==96,'exact old 96 pins')
 paths=git('ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines()
 need(set(paths)=={DIR+'/'+p for p in FILES},'exact successor inventory')
 extra={p:sha(blob(parent,p)) for p in paths}
 s=module(blob(parent,DIR+'/setup.py'),DIR+'/setup.py','docx_prereq')
 for p,h in s.PINS.items():
  need(sha(blob(parent,p))==h,'exact prerequisite pin')
  if p in pins:need(pins[p]==h,'same old prerequisite pin')
  else:extra[p]=h
 need(not set(extra)&set(pins),'unique pins')
 # Only outer identity and pretoolchain source guards.
 t=once(t,old.NEW,NEW,4);t=once(t,old.MESSAGE,MESSAGE,2)
 t=once(t,'  group: duo-d09-root-273\n','  group: duo-f04-independent-host-273\n')
 t=once(t,'github.repository ==','github.event.repository.private == false && github.repository ==')
 t=once(t,'name: D09 actual long DOCX nonzero restoration semantic Files (depth512)','name: D09 actual long DOCX nonzero restoration exact 27.3 prerequisites V2')
 t=once(t,'name: d09-docx-anchor-semantic-depth512-','name: d09-docx-anchor-toolchain-v2-')
 anchors=''
 for ref,h in FREEZES.items():
  count=int(git('rev-list','--count',ref+'..'+parent))+1;need(count+1<=1024,'bounded512 ancestor')
  anchors+=f'          git cat-file -e {ref}^{{commit}}\n          git merge-base --is-ancestor {ref} HEAD\n          test "$(git rev-list --count {ref}..HEAD)" = "{count}"\n          test "$(git rev-parse {ref}^{{tree}})" = "{h}"\n'
 t=once(t,'          # END PINNED BASELINE ANCESTRY',anchors+'          # END PINNED BASELINE ANCESTRY')
 t=once(t,'          END\n          printf',''.join('          '+h+'  '+p+'\n' for p,h in sorted(extra.items()))+'          END\n          printf')
 mark="          printf 'DOCX_ANCHOR_LONG_REGRESSIONS OK\\n' >&3"
 t=once(t,mark,'          run_regression DOCX-PREREQUISITES '+DIR+'/test_setup.py python3 -I -B '+DIR+'/test_setup.py "$PWD" -q\n'+mark)
 a=t.index('          phase=TOOLCHAIN\n');b=t.index('          phase=ENCRYPTOR\n',a)
 before=t[a:b]
 # Preserve exact original native/receipt tail and all existing public stage marks.
 need(before.count('          c.metal()\n')==1 and before.count('          c.generator_fetch()\n')==1 and "'version']=='27.3'" in before,'old prerequisite identities')
 replacement=('          phase=TOOLCHAIN\n          python3 -I -B '+DIR+'/setup.py toolchain 3>&-\n'
 "          printf 'TOOLCHAIN OK\\n' >&3\n"
 '          phase=RUNTIME\n          python3 -I -B '+DIR+'/setup.py runtime 3>&-\n'
 "          printf 'RUNTIME OK\\n' >&3\n")
 t=t[:a]+replacement+t[b:]
 oldt,_=old.render(parent)
 tail='          phase=ENCRYPTOR\n'
 need(t.split(tail)[1].replace('name: d09-docx-anchor-toolchain-v2-','name: d09-docx-anchor-semantic-depth512-')==oldt.split(tail)[1],'unchanged complete encryption/native/receipt tail')
 need(t.count('--depth=1024 ')==1 and t.count('actions/upload-artifact@')==1,'one lane')
 return t,{**pins,**extra}
def verify(parent,head):
 text,_=render(parent)
 need(git('show','-s','--format=%P',head).decode().strip()==parent and git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child')
 need(git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and git('ls-tree',head,'--',NEW).startswith(b'100644 blob ') and git('show',head+':'+NEW)==text.encode(),'exact new workflow only')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.parent,a.verify_head);print('DOCX PREREQUISITES V2 SCOPE ONLY OK')
 else:sys.stdout.write(render(a.parent)[0])
