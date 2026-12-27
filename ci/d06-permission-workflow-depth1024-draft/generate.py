"""Distinct dormant depth1024 successor: exact old D06 OS-denial baseline only."""
import argparse,hashlib,re,subprocess as sp,types
from pathlib import Path
DIR='ci/d06-permission-workflow-depth1024-draft';FILES=('README.md','generate.py','test_generate.py')
PRIOR='ci/d06-permission-workflow-depth512-draft';PRIOR_FREEZE='f17762386587278646b09b2db12d1feed1768a46';PRIOR_TREE='a0e5ade8de30da6e8f9a1826082a08ffc5f9d298'
PRIOR_PINS={'README.md':'7f23a5ab91e4da552803a5d70668fe5aa49003b258c41fe0c4d6a5e7b61f99ba','generate.py':'5b0ac464633539f908c7b15af7706347869dd00113e1daf6fa3b887579acbe20','test_generate.py':'4040a690084fefba47dc472a43420f975c954ae862d8e08bcbd39753a650ab33'}
OWN_PINS={'README.md': '5fd4c09ea7cb8677c4f00e1ad8d25ac867c07df4a67acebf80a0ba66dacc206a', 'test_generate.py': 'b642949688b03532e93bd41ce3063edcbbc4b8497b9810ed2a7c9955dff1c8e4'}
NEW='.github/workflows/duo-d06-real-os-permission-denial-v2-depth1024.yml'
MESSAGE='Verify actual D06 OS denial and source reopen with bounded depth1024 [duo-d06-real-os-permission-denial-v2-depth1024]'
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*a):return sp.check_output(['git','--no-replace-objects',*a],timeout=120)
def blob(ref,p):
 row=git('ls-tree','-z',ref,'--',p);need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',row) is not None,'exact tracked regular source '+p)
 return git('show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'exact prior template anchor '+a[:80]);return s.replace(a,b)
def old(parent):
 repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve()
 need(git('rev-parse',PRIOR_FREEZE+'^{tree}').decode().strip()==PRIOR_TREE,'exact historical depth512 source freeze');git('merge-base','--is-ancestor',PRIOR_FREEZE,parent)
 need(git('ls-tree','-r',parent,'--',PRIOR)==git('ls-tree','-r',PRIOR_FREEZE,'--',PRIOR),'exact prior depth512 complete folder')
 for n,h in PRIOR_PINS.items():
  path=repo/PRIOR/n;raw=path.read_bytes();need(path.resolve()==path and sha(raw)==h and raw==blob(PRIOR_FREEZE,PRIOR+'/'+n)==blob(parent,PRIOR+'/'+n),'exact prior immutable source '+n)
 path=repo/PRIOR/'generate.py';raw=path.read_bytes().decode()
 # Only the isolated prior renderer's reserve calculation changes here.
 # Actual activation is parent count+1, then eight commits reserve.
 raw=once(raw,'max(values.values())+8<512,"bounded depth512 reserve insufficient"','max(values.values())+1+8<1024,"bounded depth1024 activation reserve insufficient"')
 m=types.ModuleType('d06_exact_depth512_derived');m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def render(parent):
 need(re.fullmatch(r'[a-f0-9]{40}',parent) and git('rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent history')
 need(not git('ls-tree',parent,'--',NEW) and not git('log','--format=%H',PRIOR_FREEZE+'..'+parent,'--',NEW),'unique depth1024 workflow path')
 m=old(parent);prior,pins,anc=m.render(parent)
 need(not git('log','--format=%H',PRIOR_FREEZE+'..'+parent,'--',m.NEW),'prior depth512 remains dormant')
 need(len(pins)==117 and PRIOR_FREEZE not in anc,'exact prior pin inventory')
 # V2 source, runner, prior outer and all original tree guards unchanged.
 own=git('ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact new outer inventory')
 hashes={n:sha(blob(parent,DIR+'/'+n)) for n in FILES}
 need({n:hashes[n] for n in OWN_PINS}==OWN_PINS and blob(parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed new outer')
 for n,h in hashes.items():pins[DIR+'/'+n]=h
 need(len(pins)==120,'exact total pin inventory')
 anc[PRIOR_FREEZE]=int(git('rev-list','--count',PRIOR_FREEZE+'..'+parent))
 need(max(anc.values())+1+8<1024,'strict activation depth1024 plus eight reserve')
 text=prior
 for a,b,n in ((m.NEW,NEW,3),(m.MESSAGE,MESSAGE,2),('depth512.','depth1024.',1),('d06-permission-depth512-transfer','d06-permission-depth1024-transfer',6),('d06-permission-depth512-failed','d06-permission-depth1024-failed',4),('d06-real-os-permission-denial-v2-depth512-','d06-real-os-permission-denial-v2-depth1024-',1),('name: D06 real OS location denial and source reopen depth512','name: D06 real OS location denial and source reopen depth1024',1),('--depth=512','--depth=1024',1)):
  text=once(text,a,b,n)
 anchor='          # END PINNED BASELINE ANCESTRY\n'
 text=once(text,anchor,f'          git cat-file -e {PRIOR_FREEZE}^{{commit}}\n          git merge-base --is-ancestor {PRIOR_FREEZE} HEAD\n          test "$(git rev-list --count {PRIOR_FREEZE}..HEAD)" = "{anc[PRIOR_FREEZE]+1}"\n'+anchor+f'          test "$(git rev-parse {PRIOR_FREEZE}^{{tree}})" = "{PRIOR_TREE}"\n')
 a="          cat > ../inputs <<'INPUTS'\n";z='          INPUTS\n'
 before,tail=text.split(a,1);_,tail=tail.split(z,1)
 text=before+a+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+z+tail
 # Existing real OS test/receipt, toolchain/runtime/native macro cap and all
 # native commands unchanged, except unique transfer namespace.
 boundary='          export DEVELOPER_DIR='
 suffix=lambda raw:raw.split(boundary,1)[1]
 expected=suffix(prior).replace('d06-permission-depth512-transfer','d06-permission-depth1024-transfer').replace('d06-permission-depth512-failed','d06-permission-depth1024-failed').replace('d06-real-os-permission-denial-v2-depth512-','d06-real-os-permission-denial-v2-depth1024-')
 need(suffix(text)==expected and text.count('timeout-minutes: 60')==1,'exact unchanged native/receipt/toolchain and macro cap')
 need(text.count(m.RUNNER+'/native.py run-disposable "$GITHUB_SHA"')==1 and text.count(m.RUNNER+'/seal.sh phone')==1,'exact sole historic native baseline')
 return text,pins,anc
def verify(parent,head):
 text,_,_=render(parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git('show','-s','--format=%P',head).decode().strip()==parent and git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child')
 need(git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and git('ls-tree',head,'--',NEW).startswith(b'100644 blob ') and blob(head,NEW)==text.encode(),'exact sole workflow activation')
def build(parent,out):
 text,pins,values=render(parent);out=out.resolve();repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve()
 need(not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh output outside checkout')
 target=out/NEW;target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('x') as f:f.write(text)
 print('D06 NATIVE DEPTH1024',parent,len(pins),max(values.values())+1,sha(text.encode()),MESSAGE)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--out',type=Path);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:need(a.out is None,'choose verify or output');verify(a.parent,a.verify_head);print('D06_NATIVE_DEPTH1024_SCOPE_ONLY_OK')
 else:need(a.out is not None,'outside output required');build(a.parent,a.out)
