"""Distinct E02 geometry diagnostic workflow; exact actual V3 retained."""
import argparse,hashlib,re,subprocess as sp
from pathlib import Path
ACTUAL='dc1a1d437e0492f4ad2e25baf23c6e2ad4686833';ACTUAL_TREE='c7c9bec580f083c716dfd2321855d16b6fbdea28';ACTUAL_PARENT='ac2e7483b3dc42667ba957a6ba55120d31c66e38'
OLD='.github/workflows/duo-e02-continuous-canvas-generated-rc-v3.yml';OLD_SHA='4942642bf5d1ebac248679e30203d20648a826d8707c828761d0dd439c2ac35e'
OLD_MESSAGE='Verify actual E02 continuous Canvas note with exact RC prerequisites v3 [duo-e02-continuous-canvas-generated-rc-v3]'
SOURCE='ci/e02-canvas-geometry-diagnostic-draft';SOURCE_FREEZE='51402ba9db0aee96154cad867ec62606c0ecdbbe';SOURCE_TREE='e2b0c41c37cbffbdb64dd3b6c00f365c8a80ad8e'
DIR='ci/e02-canvas-geometry-native-draft';FREEZE='8a59a9a6de5abc41a5870f221651a62ad2858f88';TREE='c93ef6946496dc7911de3d456b217f498348ecff'
NEW='.github/workflows/duo-e02-continuous-canvas-geometry-diagnostic.yml'
MESSAGE='Verify actual E02 Canvas geometry diagnostic with strict original gates [duo-e02-continuous-canvas-geometry-diagnostic]'
DEPTH=1024
PINS={OLD:OLD_SHA,
 SOURCE+'/README.md':'40f3f4e0ab4899f90a29d1d439f6ec20c523e83f1c86cf7f49f19092a154a534',
 SOURCE+'/check.py':'81d77b88c8d5523ef1bd97021823bd9df3ad77f5fae34aa0ecb7e9ad8597ce16',
 SOURCE+'/geometry-diagnostic.patch':'c678b28a2534427dc244b43bdb9a90a0211183582b4b9ebc3c6c4e32a700676c',
 SOURCE+'/test_check.py':'9b12e3393b59d2b42190261b2667ee2c198d8a435f546606be1e6294501e66c5',
 DIR+'/README.md':'8aaf1910a92cd0687adfb01e48a27acca40c23314c9ade84ff0794ed862bfa88',
 DIR+'/adapter.py':'a17eae73f7e138346359cc11f50a376278e534e5020aa6b98c9007c2ebf70e3f',
 DIR+'/test_adapter.py':'a4872eeec9cb0071989c47cdb8facdea0d06a811fd4f1f1e884ddaa7faa73db9'}
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*args):return sp.check_output(['git','--no-replace-objects',*args],timeout=60)
def entry(ref,p):
 raw=git('ls-tree','-z',ref,'--',p)
 need(re.fullmatch(rb'(?:100(?:644|755) blob|040000 tree) [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',raw) is not None,'exact input tree '+p)
 return raw[:-1].decode()
def blob(ref,p):
 need(entry(ref,p).startswith('100'),'regular source input')
 return git('show',ref+':'+p)
def once(s,x,y,n=1):
 need(s.count(x)==n,'exact template anchor '+x[:70]);return s.replace(x,y)
def split(s,x,y):
 need(s.count(x)==s.count(y)==1,'exact template block')
 a=s.index(x)+len(x);b=s.index(y,a);return s[:a],s[a:b],s[b:]
def render(parent):
 need(re.fullmatch('[a-f0-9]{40}',parent) and git('rev-parse',parent).decode().strip()==parent,'exact parent')
 need(git('rev-parse','--is-shallow-repository').strip()==b'false','complete history')
 need(not git('ls-tree',parent,'--',NEW),'distinct workflow not consumed')
 need(not git('diff','--name-only','1cede001a6f0767e31b81f4980e47b206ff31c60',parent,'--','DuoReader','DuoReaderUITests','Config','Share','project.yml'),'unchanged formal product')
 refs={ACTUAL:ACTUAL_TREE,SOURCE_FREEZE:SOURCE_TREE,FREEZE:TREE}
 for ref,tree in refs.items():
  need(git('rev-parse',ref+'^{tree}').decode().strip()==tree,'exact frozen tree');git('merge-base','--is-ancestor',ref,parent)
 need(git('show','-s','--format=%P',ACTUAL).decode().strip()==ACTUAL_PARENT and git('show','-s','--format=%B',ACTUAL).decode().rstrip('\n')==OLD_MESSAGE,'exact actual historical trigger')
 raw=blob(ACTUAL,OLD);need(sha(raw)==OLD_SHA,'exact previous workflow bytes')
 t=raw.decode()
 # Rebind every exact old ancestry count and preserve all actual tree guards.
 pat=re.compile(r'(?m)^          test "\$\(git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"$')
 values={}
 def count(m):
  r,n=m.groups();need(r not in values and int(n)==int(git('rev-list','--count',r+'..'+ACTUAL)),'actual ancestor count');git('merge-base','--is-ancestor',r,parent)
  values[r]=int(git('rev-list','--count',r+'..'+parent))+1
  return f'          test "$(git rev-list --count {r}..HEAD)" = "{values[r]}"'
 t=pat.sub(count,t);need(len(values)>=20,'exact historical ancestry count')
 extra=''
 for r,tree in refs.items():
  need(r not in values,'already bound new source ref');values[r]=int(git('rev-list','--count',r+'..'+parent))+1
  extra+=f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{values[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = {tree}\n'
 need(max(values.values())+8<DEPTH,'bounded history insufficient')
 t=once(t,OLD,NEW,3);t=once(t,OLD_MESSAGE,MESSAGE,2);t=once(t,ACTUAL_PARENT,parent,2)
 t=once(t,'name: E02 actual curated Canvas note exact RC prerequisites v3','name: E02 actual Canvas geometry diagnostic exact RC')
 a="          cat > ../trees <<'TREE_PINS'\n";b='          TREE_PINS\n'
 pre,body,post=split(t,a,b);rows={}
 for line in body.splitlines():
  row=line.strip();p=row.split('\t',1)[1];need(p not in rows and row==entry(ACTUAL,p)==entry(parent,p),'exact historical tree row');rows[p]=row
 need(len(rows)==184,'exact prior tree row count')
 for p,h in PINS.items():
  fr=ACTUAL if p==OLD else SOURCE_FREEZE if p.startswith(SOURCE+'/') else FREEZE
  need(sha(blob(fr,p))==sha(blob(parent,p))==h,'exact diagnostic input pin '+p)
  rows[p]=entry(parent,p)
 for p,r in ((SOURCE,SOURCE_FREEZE),(DIR,FREEZE)):
  need(git('ls-tree','-r',r,'--',p)==git('ls-tree','-r',parent,'--',p),'exact frozen source directory')
  rows[p]=entry(parent,p)
 need(len(rows)==194,'exact extended tree scope')
 line=post.split(b,1)[1].splitlines()[0] if False else post.splitlines()[1]
 # split includes closing delimiter, so first line is TREE_PINS.
 need(line.startswith('          for p in ') and line.endswith(' | LC_ALL=C sort -k4,4 | cmp - ../trees'),'exact tree replay anchor')
 t=pre[:-len(a)]+extra+a+''.join('          '+rows[p]+'\n' for p in sorted(rows))+post
 t=once(t,line,'          for p in '+' '.join(sorted(rows))+'; do git ls-tree HEAD -- "$p"; done | LC_ALL=C sort -k4,4 | cmp - ../trees')
 a="          cat > ../inputs <<'INPUTS'\n";b='          INPUTS\n';pre,body,post=split(t,a,b);pins={}
 for line in body.splitlines():
  m=re.fullmatch('          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m is not None,'exact prior SHA syntax');h,p=m.groups()
  need(p not in pins and sha(blob(ACTUAL,p))==sha(blob(parent,p))==h,'exact prior pin '+p);pins[p]=h
 need(len(pins)==171,'exact actual prior pin count')
 for p,h in PINS.items():need(p not in pins or pins[p]==h,'conflicting input');pins[p]=h
 need(len(pins)==179,'exact new source pins')
 t=pre+''.join(f'          {h}  {p}\n' for p,h in sorted(pins.items()))+post
 for x,y in (('e02v3-native.','e02geometry-native.'),('e02v3-transfer-','e02geometry-transfer-'),('e02v3-failed-','e02geometry-failed-'),('e02-continuous-canvas-v3-${{ github.run_id }}','e02-continuous-canvas-geometry-${{ github.run_id }}'),('E02 V3 CIPHERTEXT','E02 GEOMETRY CIPHERTEXT'),('E02 V3 NATIVE OUTCOME','E02 GEOMETRY NATIVE OUTCOME')):
  need(x in t,'exact artifact/marker alias');t=t.replace(x,y)
 t=once(t,'          run_regression CLEAN git-status ',f'          run_regression E02-GEOMETRY-SOURCE {SOURCE}/test_check.py python3 -I -B {SOURCE}/test_check.py "$PWD" -q\n          run_regression E02-GEOMETRY-BINDER {DIR}/test_adapter.py python3 -I -B {DIR}/test_adapter.py "$PWD" "$GITHUB_SHA" -q\n          run_regression CLEAN git-status ')
 t=once(t,'python3 -I -B ci/e02-generated-span-draft/span.py shell',f'python3 -I -B {DIR}/adapter.py shell',2)
 # Preserve actual prerequisites, isolated runner commands, ciphertext-only transfer.
 need(t.count('bash "$temp/e02v2-run.sh" "$GITHUB_SHA"')==1 and t.count('bash "$temp/e02v2-seal.sh"')==1 and t.count('actions/upload-artifact@')==1 and t.count('--depth=1024')==1 and 'workflow_dispatch' not in t and 'secrets.' not in t,'exact distinct native-only scope')
 return t,pins,values
def verify(parent,head):
 t,_,_=render(parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git('show','-s','--format=%P',head).decode().strip()==parent,'exact direct child')
 need(git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE and git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'exact trigger/path')
 need(entry(head,NEW).startswith('100644 blob ') and blob(head,NEW)==t.encode(),'exact child bytes/mode')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--out',type=Path);p.add_argument('--verify-head');x=p.parse_args()
 if x.verify_head:
  need(x.out is None,'one mode');verify(x.parent,x.verify_head);print('E02_GEOMETRY_WORKFLOW_SCOPE_ONLY_OK')
 else:
  need(x.out is not None,'outside output');t,pins,values=render(x.parent);out=x.out.resolve();repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve();need(out!=repo and repo not in out.parents,'outside checkout')
  dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
  with dest.open('x') as f:f.write(t)
  print('E02_GEOMETRY',len(pins),max(values.values()),sha(t.encode()),MESSAGE)
