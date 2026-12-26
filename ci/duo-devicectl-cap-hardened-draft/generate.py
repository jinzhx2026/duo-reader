"""Distinct hardened simulator-only read-only stage0. No dispatch."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
ANCHOR='7c36343c3d39267d6c605fa9ceb74d2f65502483';ANCHOR_TREE='4d33339dd0dbc10c1084f0c51997e6ed6818928c'
REVIEW='88650543f2780bcae73545e36ee1ea97d72eefc5';REVIEW_TREE='be284ea317388861e7665eec2cf3b0ca6caf0751'
OLD_DIR='ci/duo-devicectl-cap-rebind-draft';OLD_GENERATOR=OLD_DIR+'/generate.py';OLD_SHA='da3ac0c09c4136498a3e2da3f7d2dc148674af554ff3b6c9656e463ceb9f206c';OLD_TREE='5f63b9737b5e7d9f4a0611cf4865c58f76b7f2ad'
OLD='.github/workflows/duo-devicectl-capability-fresh-d09.yml';OLD_MESSAGE='Discover exact Duo CoreDevice capability in fresh allocation read-only [duo-devicectl-capability-fresh]'
NEW='.github/workflows/duo-devicectl-capability-hardened-d09.yml';MESSAGE='Discover exact fresh Duo simulator CoreDevice capability with strict identity [duo-devicectl-capability-hardened]'
DIR='ci/duo-devicectl-cap-hardened-draft';V2='ci/exact-uuid-cleanup-v2-draft';BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';DEPTH=512;RESERVE=8
PINS={OLD_GENERATOR:OLD_SHA,V2+'/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',V2+'/test_cleanup.py':'dfa98e84fa2615e09200f219c7198a19efa68feeffef3c972fb17cc049e9a754','ci/archive-live-generated-v5-draft/cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c',DIR+'/host_hardened.py':'565371bceef0c7fea5d38186c56c93fd9baa651b2340b65ace880cc1e62f43bd',DIR+'/diagnostic.py':'9d59a61eaffe77d85a0da3b993e7b1d85127774a44e2e80a3a1505ceceaebe1b',DIR+'/test_hardened.py':'ae4ac236e250bf160533c2fbc7808be825e7df259fb4a3c5ba8506c53cb303ac'}
FILES=('README.md','diagnostic.py','generate.py','host_hardened.py','test_generate.py','test_hardened.py')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(x):return hashlib.sha256(x).hexdigest()
def entry(repo,ref,path):return git(repo,'ls-tree',ref,'--',path).decode().strip()
def blob(repo,ref,path):
    need(re.fullmatch(r'100644 blob [0-9a-f]{40}\t'+re.escape(path),entry(repo,ref,path)) is not None,'unsafe source '+path);return git(repo,'show',ref+':'+path)
def once(s,a,b):need(s.count(a)==1,'exact historical template anchor '+a[:80]);return s.replace(a,b)
def render(repo,parent):
    need(re.fullmatch(r'[0-9a-f]{40}',parent) is not None and git(repo,'rev-parse',parent).decode().strip()==parent,'exact parent')
    need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete history required')
    need(not entry(repo,parent,OLD) and not entry(repo,parent,NEW),'prior/new stage0 rebind exists; do not repeat')
    need(not git(repo,'diff','--name-only',BASE,parent,'--','DuoReader','Config','Share','DuoReaderUITests','project.yml'),'formal product drift')
    for ref,tree in ((ANCHOR,ANCHOR_TREE),(REVIEW,REVIEW_TREE)):
        need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'historical tree drift');git(repo,'merge-base','--is-ancestor',ref,parent)
    need(entry(repo,parent,OLD_DIR)=='040000 tree '+OLD_TREE+'\t'+OLD_DIR,'exact earlier dormant rebind source drift')
    raw=blob(repo,parent,OLD_GENERATOR);need(sha(raw)==OLD_SHA,'earlier generator drift');m=types.ModuleType('reviewed_stage0_generator');exec(compile(raw,OLD_GENERATOR,'exec'),m.__dict__)
    text=m.render(repo,ANCHOR)
    pins={}
    pinblock=re.search(r"<<'END'\n(.*?)\n          END",text,re.S)[1]
    for line in pinblock.splitlines():
        h,p=line.strip().split('  ',1);need(p not in pins and sha(blob(repo,parent,p))==h,'exact earlier input drift '+p);pins[p]=h
    need(len(pins)==12,'reviewed historical pin count')
    for folder in m.DIRS:need(git(repo,'ls-tree','-r',parent,'--',folder)==git(repo,'ls-tree','-r',m.ACTUAL,'--',folder),'exact earlier support tree drift '+folder)
    for path,h in PINS.items():need(path not in pins and sha(blob(repo,parent,path))==h,'reviewed hardened pin drift '+path);pins[path]=h
    rows=git(repo,'ls-tree',parent+':'+DIR).decode().splitlines();need(len(rows)==len(FILES) and all(row.startswith('100644 blob ') for row in rows) and sorted(row.split('\t')[1] for row in rows)==list(FILES),'exact hardened source inventory')
    for name in FILES:
        path=DIR+'/'+name
        if path not in pins:pins[path]=sha(blob(repo,parent,path))
    need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator required')
    refs=[r for _,r in re.findall(r'HEAD~(\d+)\)" = "([0-9a-f]{40})"',text)]+[ANCHOR,REVIEW]
    need(len(refs)==6 and len(set(refs))==6,'exact earlier ancestor inventory');chain=git(repo,'rev-list','--first-parent','--max-count='+str(DEPTH-1),parent).decode().splitlines();distances={}
    for ref in refs:
        need(ref in chain,'bounded depth insufficient');git(repo,'merge-base','--is-ancestor',ref,parent);distance=chain.index(ref)+1;need(distance+RESERVE<DEPTH,'bounded depth reserve insufficient');distances[ref]=distance
    text=text.replace(ANCHOR,parent).replace(OLD,NEW).replace(OLD_MESSAGE,MESSAGE)
    text=once(text,'--depth=256','--depth='+str(DEPTH));text=once(text,'timeout-minutes: 18','timeout-minutes: 25')
    text=once(text,'name: D09 Duo CoreDevice fresh read-only capability (not a product pass)','name: D09 Duo fresh simulator-only hardened read-only capability (not a product pass)')
    text=text.replace('cap-fresh-transfer','cap-hardened-transfer').replace('$RUNNER_TEMP/cap-fresh.','$RUNNER_TEMP/cap-hardened.');text=once(text,'name: d09-duo-devicectl-capability-fresh-','name: d09-duo-devicectl-capability-hardened-')
    start='          test "$(git rev-parse --verify HEAD~';end="          cat > ../inputs <<'END'\n"
    need(text.count(start)==4 and text.count(end)==1,'exact ancestor template');pre,tail=text.split(start,1);_,rest=tail.split(end,1)
    block=[]
    for ref,dist in distances.items():block.extend([f'test "$(git rev-parse --verify HEAD~{dist})" = "{ref}"',f'git merge-base --is-ancestor {ref} HEAD'])
    block.extend([f'test "$(git rev-parse {m.ACTUAL}^{{tree}})" = {m.TREE}',f'test "$(git rev-parse {REVIEW}^{{tree}})" = {REVIEW_TREE}',f'test "$(git rev-parse {ANCHOR}^{{tree}})" = {ANCHOR_TREE}',f'test "$(git ls-tree HEAD -- {NEW} | cut -d\' \' -f1)" = 100644'])
    for folder in m.DIRS:block.append(f'git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {m.ACTUAL} -- {folder})')
    for folder in (OLD_DIR,V2,DIR):block.append(f'test "$(git ls-tree HEAD -- {folder})" = "{entry(repo,parent,folder)}"')
    text=pre+''.join('          '+x+'\n' for x in block)+end+rest
    pinold=re.search(r"<<'END'\n(.*?)\n          END",text,re.S)[1];text=once(text,pinold,'\n'.join('          '+h+'  '+p for p,h in sorted(pins.items())))
    text=once(text,'          test -z "$(git status --short --untracked-files=all)"','          python3 -I -B -m unittest discover -s '+V2+' -q 3>&-\n          python3 -I -B -m unittest discover -s '+DIR+' -p test_hardened.py -q 3>&-\n          test -z "$(git status --short --untracked-files=all)"')
    text=once(text,'ci/duo-devicectl-cap-workflow-draft/host.py 3>&-',DIR+'/host_hardened.py 3>&-')
    text=once(text,'"stage":"host-interrupted","fullEvidencePass":False,','"stage":"host-interrupted","deviceScope":"fresh-disposable-simulator-only","physicalDeviceEvidence":False,"nativeHingeVerified":False,"sameCaseEvidence":False,"fullEvidencePass":False,')
    text=once(text,'          printf \'SEALED %s\\n\' "$(shasum -a 256 "$RUNNER_TEMP/cap-hardened-transfer/object.age" | cut -d\' \' -f1)" >&3','          test "$(find "$RUNNER_TEMP/cap-hardened-transfer" -mindepth 1 -maxdepth 1 | wc -l | tr -d \' \')" = 1\n          cipher_sha="$(python3 -I -B ci/archive-live-generated-v5-draft/cipher_sha.py "$RUNNER_TEMP/cap-hardened-transfer/object.age" 3>&-)"\n          [[ "$cipher_sha" =~ ^[0-9a-f]{64}$ ]]\n          printf \'SEALED %s\\n\' "$cipher_sha" >&3')
    need('ci/d09/seal.py fail ' in text and 'run: exit 1' in text and 'recordVideo' not in text and 'xcodebuild' not in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'strict diagnostic-only workflow')
    return text

def verify(repo,parent,head):
    need(re.fullmatch(r'[0-9a-f]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent,'exact direct parent')
    need(git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact trigger')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'exact child scope')
    need(blob(repo,head,NEW)==render(repo,parent).encode(),'exact child bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('DUO_STAGE0_HARDENED_SCOPE_ONLY_OK')
    else:sys.stdout.write(render(a.repo,a.parent))
