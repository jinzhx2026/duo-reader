"""Dormant E02 V3 exact prerequisite-only successor of unchanged native V2."""
import argparse,hashlib,re,subprocess as sp,types,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import setup
DIR='ci/e02-native-rc-v3-draft';FILES=('README.md','generate.py','setup.py','test_setup.py','test_generate.py')
OWN_PINS={'README.md':'061bda171d02f11cb42934a8849159b777911976126f44876ca29fa0225a9d19','setup.py':'cd9079c7ae6d0f2b0cc72397c7eb5137d0823e538e7a86e90b418f037c0e820d','test_setup.py':'c663b04ee9c2979973afb0649f9cd92a01bac2145fe574792a72aa814c8fa283','test_generate.py':'f01281ad5f0dbb3318171bc5f64e8cbcc56d0b6445c79529357f488b2fdbc979'}
OLD_DIR='ci/e02-generated-workflow-draft';OLD=OLD_DIR+'/generate.py';OLD_FREEZE='60809a1d722c8ac40fde4351e8fe1af5db111162';OLD_TREE='4567d0affdafec0701dbf2c38fd0c3587386112a'
OLD_PINS={'README.md':'83b1b9127f3bf46357da0de0a028294260961d12eaa49606575e44ef53f3f142','generate.py':'a78f40279dd359e095811222bafcbe8e8fd791e5f6750d9ea195f5266a242330','test_wiring.py':'011a734ea703e9cbf1453d286f65d8e7c5cccda8daf21649e3858d598fc87a99'}
NEW='.github/workflows/duo-e02-continuous-canvas-generated-rc-v3.yml';MESSAGE='Verify actual E02 continuous Canvas note with exact RC prerequisites v3 [duo-e02-continuous-canvas-generated-rc-v3]'
ACT='07633a7727c959952d7b7ff09bd3235ea3782c51';ACT_TREE='a25df57282e5cd63f427d17f96f1632e5a8b8407';RUNTIME_ACT='4dd5adfe7eb78ade9a97adcf4f020a6500db8fcd';RUNTIME_TREE='710a9e50ffb015345306c7e9f9e04a6896102afc'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b,n=1):need(s.count(a)==n,'exact V2 anchor '+a[:80]);return s.replace(a,b)
def old(repo,parent):
 need(git(repo,'rev-parse',OLD_FREEZE+'^{tree}').decode().strip()==OLD_TREE,'exact historical V2 outer source');git(repo,'merge-base','--is-ancestor',OLD_FREEZE,parent)
 for n,h in OLD_PINS.items():
  p=repo/OLD_DIR/n;raw=p.read_bytes();need(p.resolve()==p and sha(raw)==h and raw==git(repo,'show',OLD_FREEZE+':'+OLD_DIR+'/'+n)==git(repo,'show',parent+':'+OLD_DIR+'/'+n),'exact old V2 outer input')
 m=types.ModuleType('e02_v2_original');m.__file__=str(repo/OLD);src=(repo/OLD).read_text()
 # Extend only the three historical guard literals in the exact pinned V2 bytes.
 src=once(src,"n+2+8<=512,'bounded depth512 insufficient'","n+2+8<=1024,'bounded depth1024 insufficient'",2)
 src=once(src,"ns+2+8<=512 and SPAN_FREEZE","ns+2+8<=1024 and SPAN_FREEZE")
 exec(compile(src,m.__file__,'exec'),m.__dict__);return m
def render(repo,parent):
 repo=Path(repo).resolve();v=old(repo,parent);m=v.old(repo,parent);text=v.render(repo,parent);baseline=text;need(not m.entry(repo,parent,NEW) and not git(repo,'log','--format=%H',OLD_FREEZE+'..'+parent,'--',NEW),'fresh distinct successor path')
 refs={OLD_FREEZE:OLD_TREE,ACT:ACT_TREE,RUNTIME_ACT:RUNTIME_TREE};counts={}
 for r,t in refs.items():
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact prior real setup/source history');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<1024,'exact added ancestry reserve')
 own={n:sha(m.blob(repo,parent,DIR+'/'+n)) for n in FILES};need({n:own[n] for n in OWN_PINS}==OWN_PINS and m.blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed new prerequisite package')
 added=m.folder(repo,parent,DIR,own);m.merge(added,setup.PINS)
 for p,h in added.items():need(sha(m.blob(repo,parent,p))==h,'exact additional source pin '+p)
 a="          cat > ../trees <<'TREE_PINS'\n";b='          TREE_PINS\n'
 before,tail=text.split(a,1);body,tail=tail.split(b,1)
 trees={line.strip().split('\t',1)[1] for line in body.splitlines()};trees|=set(added)|{DIR}
 rows=sorted((m.entry(repo,parent,p) for p in trees),key=lambda row:row.split('\t',1)[1]);need(all(rows),'exact extended source tree rows')
 line=tail.splitlines()[0];need(line.startswith('          for p in ') and line.endswith(' | LC_ALL=C sort -k4,4 | cmp - ../trees'),'exact original tree replay')
 tail=once(tail,line,'          for p in '+' '.join(sorted(trees))+'; do git ls-tree HEAD -- "$p"; done | LC_ALL=C sort -k4,4 | cmp - ../trees')
 a2="          cat > ../inputs <<'INPUTS'\n";b2='          INPUTS\n'
 mid,tail=tail.split(a2,1);body2,tail=tail.split(b2,1);pins={}
 for line in body2.splitlines():
  x=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(x and x[2] not in pins,'exact existing V2 source pins');pins[x[2]]=x[1]
 m.merge(pins,added)
 guards=''.join(f'          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{counts[r]}"\n          test "$(git rev-parse {r}^{{tree}})" = {t}\n' for r,t in refs.items())
 text=before+guards+a+''.join('          '+row+'\n' for row in rows)+b+mid+a2+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+b2+tail
 for x,y,n in ((v.NEW,NEW,3),(v.MESSAGE,MESSAGE,2),('e02v2-native.','e02v3-native.',1),('e02v2-transfer-','e02v3-transfer-',4),('e02v2-failed-','e02v3-failed-',3),('e02-continuous-canvas-v2-${{ github.run_id }}','e02-continuous-canvas-v3-${{ github.run_id }}',1),('E02 V2 CIPHERTEXT','E02 V3 CIPHERTEXT',2),('E02 V2 NATIVE OUTCOME','E02 V3 NATIVE OUTCOME',1)):
  text=once(text,x,y,n)
 text=once(text,'--depth=512','--depth=1024')
 text=once(text,'  group: duo-d09-root-273\n','  group: duo-f04-independent-host-273\n')
 text=once(text,'name: E02 actual curated Canvas note strict generated native source v2','name: E02 actual curated Canvas note exact RC prerequisites v3')
 anchor='          run_regression CLEAN git-status ';text=once(text,anchor,f'          run_regression E02-RC-SETUP {DIR}/test_setup.py python3 -I -B {DIR}/test_setup.py "$PWD" -q\n'+anchor)
 # Preserve every native and seal command; replace only pre-native setup gate.
 a='          phase=TOOLCHAIN\n';b='          phase=ENCRYPTOR\n'
 start=text.index(a);end=text.index(b,start)
 block=f'''          phase=TOOLCHAIN
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
          runner_account=$(/usr/bin/id -un)
          [[ "$runner_account" =~ ^[A-Za-z_][A-Za-z0-9_.-]{{0,63}}$ ]]
          export USER="$runner_account" LOGNAME="$runner_account"
          python3 -I -B {DIR}/setup.py toolchain --repo "$PWD" 3>&-
          phase=METAL
          python3 -I -B {DIR}/setup.py metal --repo "$PWD" 3>&-
          phase=GENERATOR
          python3 -I -B {DIR}/setup.py generator --repo "$PWD" 3>&-
          phase=RUNTIME
          python3 -I -B {DIR}/setup.py runtime --repo "$PWD" 3>&-
'''
 text=text[:start]+block+text[end:]
 # Original two-arm native execution and original private receipt remain
 # exactly the same (only public marker changed; no new raw member).
 actual=text.split('          phase=NATIVE\n',1)[1].split('          phase=SEALED\n',1)[0]
 prior=baseline.split('          phase=NATIVE\n',1)[1].split('          phase=SEALED\n',1)[0]
 need(actual==prior.replace('E02 V2 NATIVE OUTCOME','E02 V3 NATIVE OUTCOME'),'exact unchanged native and seal invocation')
 need(text.count('actions/upload-artifact@')==1 and text.count('bash "$temp/e02v2-run.sh" "$GITHUB_SHA"')==1 and 'downloadPlatform' not in block and 'downloadComponent' not in block,'sole existing UI case, exact setup adapter only')
 return text
def verify(repo,parent,head):
 repo=Path(repo).resolve();m=old(repo,parent).old(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact V3 direct child')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and m.entry(repo,head,NEW).startswith('100644 blob ') and m.blob(repo,head,NEW)==render(repo,parent).encode(),'exact one workflow child')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--repo',type=Path,required=True);a.add_argument('--parent',required=True);a.add_argument('--verify-head');p=a.parse_args()
 if p.verify_head:verify(p.repo,p.parent,p.verify_head);print('E02 RC V3 WORKFLOW SCOPE ONLY OK')
 else:print(render(p.repo,p.parent),end='')
