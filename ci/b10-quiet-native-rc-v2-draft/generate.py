"""Distinct dormant B10 exact RC Metal/runtime prerequisite V2 outer."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
OLD='ci/b10-quiet-native-outer-draft';FOLDER='ci/b10-quiet-native-rc-v2-draft'
OLD_GEN=OLD+'/generate.py';OLD_SHA='b32ffc62d7759d605af0704e7d0b05c5bb201c2c9dafc70b3b6fb2d15bda31d4'
OLD_FREEZE='285740cead63d99fcced976092fe52aaece2e122';OLD_TREE='159c798ab7f72b918ede9461e81d7ff1dbca6d83';OLD_FOLDER_TREE='d5a89641215e0dae760a468358a82201a08fd2ef'
OLD_PATH='.github/workflows/duo-b10-phone-cover-quiet-diagnostic.yml'
OLD_MESSAGE='Verify exact ordinary phone cover quiet policy with private diagnostics [duo-b10-phone-cover-quiet-diagnostic]'
NEW='.github/workflows/duo-b10-phone-cover-quiet-rc-v2-diagnostic.yml'
MESSAGE='Verify exact ordinary phone cover quiet policy with RC prerequisites V2 [duo-b10-phone-cover-quiet-rc-v2-diagnostic]'
FILES=('README.md','adapter.py','generate.py','test_adapter.py','test_generate.py')
PINS={
 'ci/duo-pose-metal-prefix-v5-draft/run.py':'f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86',
 'ci/duo-pose-runtime-install-draft/run.py':'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649',
 'ci/coredevice-phone-capability-runtime-v2-draft/diagnostic.py':'cdceb727244f297813599ca8f45657ffbf48dac209e47f80780083c6164d506f',
 FOLDER+'/adapter.py':'9ee541f80e3f6e5d4fb65a954cf332aacbb3fb2f91ff103ce7af2446c631c382',
 FOLDER+'/test_adapter.py':'7ff87bef0523fb3b919e508ec75109d037b588e706d39637e4e0d60ebcf314a1',
}
REFS={
 OLD_FREEZE:OLD_TREE,
 '68ea69846222a7edf5a37ee611438b54caa545ec':'2b7d394ec6fe0976af4365b70fc7a6394f3a81b1',
 '8023200435b7e842f48b01474d9af52dc5585b5c':'7b3bf24b59898af80bcd48d7abbba7cc9781b6d1',
 '8d295cb83805a06a1823a984781165502069bf05':'ac21356596221ea38a2c86f3a2010defd3084e1f',
}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def entry(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),entry(repo,ref,p)),'exact regular blob '+p)
 return git(repo,'show',ref+':'+p)
def once(t,a,b,n=1):
 need(t.count(a)==n,'exact old anchor '+a[:80]);return t.replace(a,b)
def prior(repo,parent):
 need(not entry(repo,parent,NEW) and not entry(repo,parent,OLD_PATH),'expected unique dormant route')
 need(git(repo,'rev-parse',OLD_FREEZE+'^{tree}').decode().strip()==OLD_TREE and entry(repo,parent,OLD)=='040000 tree '+OLD_FOLDER_TREE+'\t'+OLD,'exact predecessor package')
 raw=blob(repo,parent,OLD_GEN);need(sha(raw)==OLD_SHA and raw==blob(repo,OLD_FREEZE,OLD_GEN),'exact earlier generator')
 m=types.ModuleType('b10_old_generator');m.__file__=str(Path(repo).resolve()/OLD_GEN);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 text,pins,counts=m.render(repo,parent);need(len(pins)==169 and len(counts)==25,'exact prior pin and ancestry scope')
 return text,pins,counts
def extra_ancestry(repo,parent,counts):
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();out=''
 for r,t in REFS.items():
  need(r not in counts and r in chain and git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact new source ancestry')
  n=chain.index(r)+1;need(n+8<512,'bounded512 reserve');git(repo,'merge-base','--is-ancestor',r,parent)
  out+=f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          test "$(git rev-parse {r}^{{tree}})" = "{t}"\n'
 return out
def source(repo,parent):
 text,oldpins,counts=prior(repo,parent);pins=dict(oldpins)
 for p,h in PINS.items():
  need(p not in pins and sha(blob(repo,parent,p))==h,'exact added input '+p);pins[p]=h
 rows=git(repo,'ls-tree',parent+':'+FOLDER).decode().splitlines()
 need(len(rows)==len(FILES) and all(x.startswith('100644 blob ') for x in rows) and sorted(x.split('\t')[1] for x in rows)==list(FILES),'exact new package inventory')
 for n in FILES:
  p=FOLDER+'/'+n
  if p not in pins:pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,FOLDER+'/generate.py')==Path(__file__).read_bytes() and len(pins)==177,'exact committed generator and pin scope')
 return text,pins,extra_ancestry(repo,parent,counts)
def transform(t,pins,ancestry):
 t=once(t,OLD_PATH,NEW,3);t=once(t,OLD_MESSAGE,MESSAGE,2)
 t=once(t,'name: D09 B10 independent ordinary phone cover policy diagnostic','name: D09 B10 ordinary phone cover policy diagnostic RC prerequisites V2')
 t=once(t,'b10-phone-cover-policy-outer-v1','b10-phone-cover-policy-outer-rc-v2')
 t=once(t,'d09-b10-phone-cover-quiet-diagnostic-','d09-b10-phone-cover-quiet-rc-v2-diagnostic-')
 marker="          cat > ../inputs <<'END'\n";t=once(t,marker,ancestry+marker)
 block=re.search(r"<<'END'\n(.*?)\n          END",t,re.S)[1];t=once(t,block,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 line='          python3 -B '+OLD+'/test_invoke.py "$PWD" -q 3>&-'
 t=once(t,line,line+'\n          python3 -B '+FOLDER+'/test_adapter.py "$PWD" -q 3>&-')
 t=once(t,'python3 -I -B '+OLD+'/invoke.py --repo','python3 -I -B '+FOLDER+'/adapter.py invoke --repo')
 need('--depth=512' in t and 'timeout-minutes: 85' in t and 'duo-d09-root-273' in t and t.count('actions/upload-artifact@')==1 and 'workflow_dispatch' not in t and 'recordVideo' not in t,'exact prior diagnostic transport')
 return t
def render(repo,parent):return transform(*source(repo,parent))
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and entry(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent).encode(),'exact direct child scope')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('B10 RC V2 SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
