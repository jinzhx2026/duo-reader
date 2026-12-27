"""Distinct dormant dual PDF exact Metal/RC runtime prefix; old native tail intact."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
FOLDER='ci/pdf-deadline-rc-metal-draft'
OLD_FOLDER='ci/pdf-deadline-inventory-v2-draft'
OLD_GEN=OLD_FOLDER+'/generate.py';OLD_SHA='33727bb62f2bb3db94654e0e819824b3fff6ecbd23f06782264a48ac5b1f65b6'
OLD_TREE='78ebd721b4572da35f7cd31b73ce4df35c98cd90'
OLD='.github/workflows/duo-pdf-dual-deadline-inventory-v2-d09.yml'
OLD_MESSAGE='Verify actual dual PDF cooperative native deadline with strict bounded independent inventory v2 [duo-pdf-dual-deadline-inventory-v2]'
NEW='.github/workflows/duo-pdf-dual-deadline-rc-metal-d09.yml'
MESSAGE='Verify actual dual PDF cooperative native deadline with exact RC Metal runtime [duo-pdf-dual-deadline-rc-metal]'
FILES=('README.md','generate.py','setup.py','test_generate.py','test_setup.py')
PINS={
 'ci/duo-pose-metal-toolchain-draft/run.py':'337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05',
 'ci/duo-pose-metal-prefix-v5-draft/run.py':'f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86',
 'ci/duo-pose-runtime-install-draft/run.py':'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649',
 FOLDER+'/setup.py':'ae9f907989edd960fd5f44ac6a423450f28be07eddbe9149250445a2de7ad3e9',
 FOLDER+'/test_setup.py':'5f07b3414cc8f1678eb258440b30254c9d7c6d9ead31fb90d729b3c8433eb718',
}
REFS={
 '2b414e87acb97a9c6ead1bd21382a58d61ad01d2':'893e2bb9e4ece3b071ab43a07b7d434b020b3781',
 '7751f0aae46023e1e939c38a228b8c9d0ad16fb9':'0ed0d31096b0fc05246bc182d25ef60551c69f40',
 '9e8ebf4fb7c2f5012867b586e356771e0607cc39':'532cfc5e16ac2723fc0f4c54be64cd839718978a',
 '68ea69846222a7edf5a37ee611438b54caa545ec':'2b7d394ec6fe0976af4365b70fc7a6394f3a81b1',
 '8023200435b7e842f48b01474d9af52dc5585b5c':'7b3bf24b59898af80bcd48d7abbba7cc9781b6d1',
 '07633a7727c959952d7b7ff09bd3235ea3782c51':'a25df57282e5cd63f427d17f96f1632e5a8b8407',
}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def entry(repo,ref,path):return git(repo,'ls-tree',ref,'--',path).decode().strip()
def blob(repo,ref,path):
 need(re.fullmatch(r'100(?:644|755) blob [0-9a-f]{40}\t'+re.escape(path),entry(repo,ref,path)) is not None,'unsafe pin '+path)
 return git(repo,'show',ref+':'+path)
def once(s,a,b,n=1):
 need(s.count(a)==n,'exact old source anchor '+a[:80]);return s.replace(a,b)
def prior(repo,parent):
 need(entry(repo,parent,OLD_FOLDER)=='040000 tree '+OLD_TREE+'\t'+OLD_FOLDER,'exact old dormant folder')
 raw=blob(repo,parent,OLD_GEN);need(sha(raw)==OLD_SHA,'exact old generator')
 m=types.ModuleType('pdf_old');m.__file__=str(Path(repo).resolve()/OLD_GEN);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 m.DEPTH=1024; text=m.render(repo,parent);_,pins,counts=m.validate(repo,parent)
 need(len(pins)==110 and len(counts)==14,'exact old scope')
 return text,pins,counts
def source(repo,parent):
 text,oldpins,counts=prior(repo,parent)
 need(not entry(repo,parent,NEW),'new workflow already exists')
 pins=dict(oldpins)
 for path,h in PINS.items():
  need(path not in pins and sha(blob(repo,parent,path))==h,'setup pin '+path);pins[path]=h
 rows=git(repo,'ls-tree',parent+':'+FOLDER).decode().splitlines()
 need(len(rows)==len(FILES) and all(x.startswith('100644 blob ') for x in rows) and sorted(x.split('\t')[1] for x in rows)==list(FILES),'exact new package')
 for n in FILES:
  path=FOLDER+'/'+n
  if path not in pins:pins[path]=sha(blob(repo,parent,path))
 need(blob(repo,parent,FOLDER+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator bytes')
 ancestry=''
 for ref,tree in REFS.items():
  need(ref not in counts and git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact additional ancestry')
  git(repo,'merge-base','--is-ancestor',ref,parent)
  n=int(git(repo,'rev-list','--count',ref+'..'+parent));need(n+2+8<=1024,'bounded ancestry reserve')
  ancestry+=f'          git cat-file -e {ref}^{{commit}}\n          git merge-base --is-ancestor {ref} HEAD\n          test "$(git rev-list --count {ref}..HEAD)" = "{n+1}"\n          test "$(git rev-parse {ref}^{{tree}})" = {tree}\n'
 for folder in (OLD_FOLDER,FOLDER):ancestry+=f'          test "$(git ls-tree HEAD -- {folder})" = "{entry(repo,parent,folder)}"\n'
 need(len(pins)==118,'exact new total pins')
 return text,pins,ancestry
def transform(text,pins,ancestry):
 text=once(text,OLD,NEW,3);text=once(text,OLD_MESSAGE,MESSAGE,2)
 text=once(text,'name: D09 actual dual PDF picker/AX cooperative strict inventory V2','name: D09 actual dual PDF picker/AX exact RC Metal runtime')
 text=once(text,'  group: duo-d09-root-273\n','  group: duo-f04-independent-host-273\n')
 public='github.event.repository.private == false'
 if public not in text:text=once(text,'github.repository ==',public+' && github.repository ==')
 marker='          # END PINNED BASELINE ANCESTRY\n';text=once(text,marker,ancestry+marker)
 pinblock=re.search(r"<<'END'\n(.*?)\n          END",text,re.S)[1]
 text=once(text,pinblock,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
 marker="          printf 'PDF_DUAL_DEADLINE_REGRESSIONS OK\\n' >&3";text=once(text,marker,'          run_regression RC-METAL '+FOLDER+'/test_setup.py python3 -I -B '+FOLDER+'/test_setup.py -q\n'+marker)
 start='          phase=TOOLCHAIN\n';end="          printf 'RUNTIME OK\\n' >&3\n"
 pre,tail=text.split(start,1);oldsetup,after=tail.split(end,1)
 need(oldsetup.count('c.metal()')==1 and oldsetup.count("-downloadPlatform")==1,'old exact prefix')
 prefix='          python3 -I -B '+FOLDER+"/setup.py toolchain 3>&-\n          printf 'TOOLCHAIN OK\\n' >&3\n          phase=RUNTIME\n          python3 -I -B "+FOLDER+'/setup.py runtime 3>&-\n'
 text=pre+start+prefix+end+after
 text=once(text,'d09-pdf-dual-deadline-inventory-v2-','d09-pdf-dual-deadline-rc-metal-')
 need(text.count('actions/upload-artifact@')==1 and '--depth=1024' in text and 'timeout-minutes: 180' in text and 'duo-f04-independent-host-273' in text and 'cancel-in-progress: false' in text and public in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'exact shared native/transfer scope')
 return text
def render(repo,parent):return transform(*source(repo,parent))
def verify(repo,parent,head):
 need(re.fullmatch(r'[0-9a-f]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent,'exact direct parent')
 need(git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact trigger')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and entry(repo,head,NEW).startswith('100644 blob '),'exact one workflow scope')
 need(blob(repo,head,NEW)==render(repo,parent).encode(),'exact generated bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('PDF DUAL RC METAL SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
