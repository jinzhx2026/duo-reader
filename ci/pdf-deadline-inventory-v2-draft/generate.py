"""Distinct dormant dual PDF exact bounded independent inventory V2 workflow."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
ANCHOR='b749cbf91eeeaddb86730a9c446d1c3dae4d20ff';ANCHOR_TREE='f63a1c6cbe2a9953d65260dd83dc2c4e93878581'
FRESH_FREEZE='c14021b1721e4940f134ec91f4178889cc3fc7d3';FRESH_TREE='1c54e83274805afeb17f14a713534d43deffb883';FRESH_FOLDER_TREE='32c168e260c641e055dc54deff948630bec20c71'
FRESH='ci/pdf-deadline-fresh-workflow-draft';FRESH_GEN=FRESH+'/build_wiring.py';FRESH_SHA='921589f01e9f74b7b4187c177eee9b9629285ccbb304e2ccb4cfae144e378c87'
OLD='.github/workflows/duo-pdf-dual-deadline-fresh-d09.yml';OLD_MESSAGE='Verify actual dual PDF semantic picker and AX on fresh cooperative 180m lease [duo-pdf-dual-deadline-fresh]'
NEW='.github/workflows/duo-pdf-dual-deadline-inventory-v2-d09.yml';MESSAGE='Verify actual dual PDF cooperative native deadline with strict bounded independent inventory v2 [duo-pdf-dual-deadline-inventory-v2]'
FOLDER='ci/pdf-deadline-inventory-v2-draft';V2='ci/exact-uuid-cleanup-v2-draft';V2_TREE='67b034a3231ea4f2edc1624070e59b7a8237d6b4';DEPTH=512;RESERVE=8
PINS={V2+'/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',V2+'/test_cleanup.py':'dfa98e84fa2615e09200f219c7198a19efa68feeffef3c972fb17cc049e9a754',FOLDER+'/coordinator_v2.py':'58180e3f4c246b4523cc93ba529b5de9ab7316833f382ef34dba8bd45ba6d0a2',FOLDER+'/evidence_v2.py':'35c34d6bb28ebe90f8b5bf5944c38f7bd2416ee624204c0a3cdfda368200cfc1',FOLDER+'/test_coordinator_v2.py':'2db2e706b1b4d18b99e46e701fec21200aeaeb7389eeb4704d4db83be1a02c6f'}
FILES=('README.md','coordinator_v2.py','evidence_v2.py','generate.py','test_coordinator_v2.py','test_generate.py')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def entry(repo,ref,path):return git(repo,'ls-tree',ref,'--',path).decode().strip()
def blob(repo,ref,path):
    need(re.fullmatch(r'100(?:644|755) blob [0-9a-f]{40}\t'+re.escape(path),entry(repo,ref,path)) is not None,'unsafe pin '+path);return git(repo,'show',ref+':'+path)
def once(s,a,b,n=1):need(s.count(a)==n,'exact earlier source anchor '+a[:80]);return s.replace(a,b)
def earlier(repo,parent):
    need(git(repo,'rev-parse',ANCHOR+'^{tree}').decode().strip()==ANCHOR_TREE and git(repo,'rev-parse',FRESH_FREEZE+'^{tree}').decode().strip()==FRESH_TREE,'exact reviewed source tree drift')
    need(entry(repo,parent,FRESH)=='040000 tree '+FRESH_FOLDER_TREE+'\t'+FRESH,'exact fresh dormant folder drift')
    raw=blob(repo,parent,FRESH_GEN);need(sha(raw)==FRESH_SHA,'reviewed fresh generator drift')
    m=types.ModuleType('reviewed_pdf_fresh');m.__file__=str(Path(repo).resolve()/FRESH_GEN);exec(compile(raw,m.__file__,'exec'),m.__dict__)
    text=m.render(repo,ANCHOR);return text,m.inputs(text)
def validate(repo,parent):
    need(re.fullmatch(r'[0-9a-f]{40}',parent) and git(repo,'rev-parse','--verify',parent+'^{commit}').decode().strip()==parent,'exact parent')
    need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete history required')
    need(not entry(repo,parent,OLD) and not entry(repo,parent,NEW),'fresh/updated one-time PDF path exists; no duplicate')
    text,oldpins=earlier(repo,parent);need(len(oldpins)==102,'reviewed fresh exact pin inventory')
    for path,h in oldpins.items():need(sha(blob(repo,parent,path))==h and entry(repo,parent,path)==entry(repo,ANCHOR,path),'old exact source drift '+path)
    for path,h in re.findall(r'test "\$\(git rev-parse HEAD:([^)]*)\)" = "([0-9a-f]{40})"',text):need(git(repo,'rev-parse',parent+':'+path).decode().strip()==h,'old exact tree drift '+path)
    need(entry(repo,parent,V2)=='040000 tree '+V2_TREE+'\t'+V2,'exact V2 folder drift')
    pins=dict(oldpins)
    for path,h in PINS.items():need(path not in pins and sha(blob(repo,parent,path))==h,'exact new V2 input drift '+path);pins[path]=h
    rows=git(repo,'ls-tree',parent+':'+FOLDER).decode().splitlines();need(len(rows)==len(FILES) and all(x.startswith('100644 blob ') for x in rows) and sorted(x.split('\t')[1] for x in rows)==list(FILES),'exact new V2 directory inventory')
    for n in FILES:
        path=FOLDER+'/'+n
        if path not in pins:pins[path]=sha(blob(repo,parent,path))
    need(blob(repo,parent,FOLDER+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator source')
    refs=re.findall(r'(?m)^          git merge-base --is-ancestor ([0-9a-f]{40}) HEAD$',text)+[ANCHOR,FRESH_FREEZE]
    need(len(refs)==14 and len(set(refs))==14,'exact historical/current ancestry scope')
    counts={}
    for ref in refs:
        git(repo,'merge-base','--is-ancestor',ref,parent);n=int(git(repo,'rev-list','--count',ref+'..'+parent));need(n+2+RESERVE<=DEPTH,'bounded history reserve insufficient');counts[ref]=n+1
    return text,pins,counts

def render(repo,parent):
    text,pins,counts=validate(repo,parent)
    text=once(text,OLD,NEW,3);text=once(text,OLD_MESSAGE,MESSAGE,2);text=once(text,ANCHOR,parent,3)
    text=once(text,'--depth=256','--depth='+str(DEPTH))
    text=once(text,'name: D09 actual dual PDF picker/AX fresh cooperative 180m boundary','name: D09 actual dual PDF picker/AX cooperative strict inventory V2')
    start='          # BEGIN PINNED BASELINE ANCESTRY\n';end='          # END PINNED BASELINE ANCESTRY\n';pre,tail=text.split(start,1);_,after=tail.split(end,1)
    block=''.join(f'          git cat-file -e {r}^{{commit}}\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-list --count {r}..HEAD)" = "{n}"\n' for r,n in counts.items())
    block+=f'          test "$(git rev-parse {ANCHOR}^{{tree}})" = {ANCHOR_TREE}\n          test "$(git rev-parse {FRESH_FREEZE}^{{tree}})" = {FRESH_TREE}\n'
    for folder in (FRESH,V2,FOLDER):block+=f'          test "$(git ls-tree HEAD -- {folder})" = "{entry(repo,parent,folder)}"\n'
    text=pre+start+block+end+after
    pinblock=re.search(r"<<'END'\n(.*?)\n          END",text,re.S)[1];text=once(text,pinblock,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
    marker="          printf 'PDF_DUAL_DEADLINE_REGRESSIONS OK\\n' >&3";text=once(text,marker,"          run_regression INVENTORY-V2 pdf-deadline-inventory-v2-draft/test_coordinator_v2.py python3 -I -B ci/pdf-deadline-inventory-v2-draft/test_coordinator_v2.py -q\n          run_regression INVENTORY-HELPER exact-uuid-cleanup-v2-draft/test_cleanup.py python3 -I -B -m unittest discover -s ci/exact-uuid-cleanup-v2-draft -q\n"+marker)
    text=once(text,'ci/pdf-deadline-coordinator-draft/coordinator.py run-disposable',FOLDER+'/coordinator_v2.py run-disposable')
    text=once(text,'ci/pdf-deadline-coordinator-draft/evidence.py 3>&-',FOLDER+'/evidence_v2.py 3>&-')
    text=once(text,'d09-pdf-dual-deadline-fresh-${{ github.run_id }}','d09-pdf-dual-deadline-inventory-v2-${{ github.run_id }}')
    need(text.count('actions/upload-artifact@')==1 and text.count(FOLDER+'/coordinator_v2.py run-disposable')==1 and text.count(FOLDER+'/evidence_v2.py 3>&-')==1 and 'timeout-minutes: 180' in text and 'duo-d09-root-273' in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'one exact native/cipher route')
    return text

def verify(repo,parent,head):
    need(re.fullmatch(r'[0-9a-f]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent,'exact direct parent')
    need(git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact trigger')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and entry(repo,head,NEW).startswith('100644 blob '),'exact one workflow scope');need(blob(repo,head,NEW)==render(repo,parent).encode(),'exact generated bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('PDF DUAL INVENTORY V2 SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent))
