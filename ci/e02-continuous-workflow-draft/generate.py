"""One dormant actual E02 curated Canvas native route, exact source and ciphertext only."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
BASE='e2be4d64de7d4eff213ed6a2c18efb1f1f6e5f2f';BASE_TREE='a5514adbd22a842e77d1150a563517110a9bf7a2';OLD_PARENT='06647d9c3fa3db9af53fc47f727f9ba8caab8c6d'
OLD='.github/workflows/duo-d10-archive-live-callback-v6.yml';OLD_SHA='002aa7a4b327c371d6658381cf2dcc96a032ecf34948f6321230616b5dba762c'
OLD_MESSAGE='Verify actual D10 Files archive recover live callback stream v6 [duo-d10-archive-live-callback-v6]'
NEW='.github/workflows/duo-e02-continuous-canvas-native.yml';MESSAGE='Verify actual E02 curated continuous Canvas note reflow cold reopen [duo-e02-continuous-canvas-native]'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';FORMAL_SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
COMBINED='309772d881636411de67cb51c08b1f59875b6793';COMBINED_TREE='9a07f457eb430cd68e54d307e9f3ba06d4c235e3';COMBINED_GENERATOR='ci/combined35-workflow-draft/build_wiring.py';COMBINED_SHA='834aca476fac8a3b0e88817ff9a20654391882570b7b514f485142fe4a965d41'
SOURCE='ci/e02-continuous-native-draft';SOURCE_FREEZE='ddc343e7588b15163ce095b8be16c9a2234762ca';SOURCE_TREE='a29f49d278fa0dd6fcdf6990e9bc154d10ad9c31';SOURCE_FOLDER_TREE='2f215f2c56b9b44061abb4c635968187e2636517'
HOST_FREEZE='e1c543ee41c47b3080e4e9ba226cd25d01571984';HOST_TREE='2880d448818689dca4c794ad86469f529070b471';HOST_FOLDER_TREE='ff68b14434de9c1f61ade5681cd785cc7a811bd8'
HOST='ci/e02-continuous-host-draft';FOLDER='ci/e02-continuous-workflow-draft'
HOST_PINS={'README.md':'1a56db0eb1b0105e8b4705280dd9ea6620f988059a0243532512e869b84a1a9e','capture_signal.swift.txt':'3e33a70bda30f76b54e616817751a1a120ec1f758fdd523e9dee9cec29d49e31','host.py':'bfaeee7c0e44bbaa56adbc49752c59c3aab040b4fe10fc9238a1aadde1e530bc','receipt.py':'4e1972f17b1f4bfd32f5e01ab62713b1e1affd08b7daf13b14aba06c04d42568','run.sh':'9b9852d4de552ae092f848fd28b5e447dea44eecc651472a0154c468d663adfd','seal.sh':'c2440cdd78ca5e875fb1e05f33ad17cd13b4d431d8cfe1d1e3597d03e0c90df5','test_host.py':'b8322a86f0e8a97ae35fc034ce55df8e4ecc73dc7994bfe483f2a12fef63bc27'}
EXTRA={OLD:OLD_SHA,COMBINED_GENERATOR:COMBINED_SHA,'ci/a03-geometry-receipt-draft/receipt.py':'9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2','ci/receipt/verify.py':'3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1','ci/archive-live-generated-v5-draft/cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c','ci/test_d09_original_gate.py':'b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8','ci/exact-uuid-cleanup-v2-draft/test_cleanup.py':'dfa98e84fa2615e09200f219c7198a19efa68feeffef3c972fb17cc049e9a754','ci/cancel-decoder-preflight-draft/test_decoder.py':'fc134f4d622bc4ef718a01ba04f0b1974571cb3cffc50c1119b301ab3b6d843d','ci/d09/run.sh':'e58309c96d72dbfcbddaf3b6ba22fa3eaf0296fff880d96b722d225f41a00d00','ci/cancel-decoder-preflight-draft/run.sh':'6737ed3eec1c104434161303ab8421117ebcb975af55f394128b808aaa2e8b74'}
LABELS=('COMBINED-SOURCE','E02-SOURCE','E02-HOST','ORIGINAL','CLEANUP','DECODER','CLEAN')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(s):need(re.fullmatch(r'[0-9a-f]{40}',s) is not None,'exact full SHA required')
def entry(repo,ref,path):return git(repo,'ls-tree',ref,'--',path).decode().strip()
def blob(repo,ref,path):
    row=entry(repo,ref,path);need(re.fullmatch(r'100(?:644|755) blob [0-9a-f]{40}\t'+re.escape(path),row) is not None,'unsafe source '+path);return git(repo,'show',ref+':'+path)
def replace(s,a,b,count=1):
    need(s.count(a)==count,'exact historical shell anchor drift '+a[:80]);return s.replace(a,b)
def section(s,start,end,new):
    need(s.count(start)==s.count(end)==1,'exact historical section drift');a=s.index(start);b=s.index(end,a);return s[:a]+new+s[b:]
def merge(dst,src):
    for p,h in src.items():need(p not in dst or dst[p]==h,'conflicting exact dependency '+p);dst[p]=h
def folder(repo,ref,path,pins):
    rows=git(repo,'ls-tree','-r',ref,'--',path).decode().splitlines();need({s.split('\t',1)[1] for s in rows}=={path+'/'+n for n in pins},'exact folder inventory drift '+path)
    for name,digest in pins.items():
        p=path+'/'+name;need(entry(repo,ref,p).startswith('100644 blob ') and sha(blob(repo,ref,p))==digest,'exact folder source drift '+p)
    return {path+'/'+n:h for n,h in pins.items()}
def combined(repo,parent):
    raw=blob(repo,parent,COMBINED_GENERATOR);need(sha(raw)==COMBINED_SHA,'reviewed combined35 generator drift')
    m=types.ModuleType('reviewed_combined35_wiring');m.__file__=COMBINED_GENERATOR;exec(compile(raw,COMBINED_GENERATOR,'exec'),m.__dict__);m.git=lambda *a:git(repo,*a)
    need(git(repo,'rev-parse',COMBINED+'^{tree}').decode().strip()==COMBINED_TREE,'exact reviewed combined35 source tree drift')
    _,pins,ancestors=m.render(COMBINED);need(len(pins)==114 and len(ancestors)==17 and FORMAL in ancestors,'exact reviewed 114-pin inventory/ancestry')
    for path,digest in pins.items():need(sha(blob(repo,parent,path))==digest and entry(repo,parent,path)==entry(repo,COMBINED,path),'exact combined35 input drift '+path)
    return pins,tuple(ancestors)
def validate(repo,parent):
    exact(parent);need(git(repo,'rev-parse','--verify',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete exact parent required')
    need(not entry(repo,parent,NEW),'one-time E02 workflow already exists')
    need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*FORMAL_SCOPE),'formal product drift')
    need(git(repo,'rev-parse',BASE+'^{tree}').decode().strip()==BASE_TREE,'actual shell template tree drift')
    need(git(repo,'show','-s','--format=%P',BASE).decode().strip()==OLD_PARENT and git(repo,'show','-s','--format=%B',BASE).decode().rstrip('\n')==OLD_MESSAGE,'actual shell activation identity')
    need(git(repo,'diff','--no-renames','--name-status',OLD_PARENT,BASE,'--').decode().strip()=='A\t'+OLD,'actual previous activation scope')
    template=blob(repo,BASE,OLD);need(sha(template)==OLD_SHA and blob(repo,parent,OLD)==template,'actual shell template drift')
    need(git(repo,'rev-parse',SOURCE_FREEZE+'^{tree}').decode().strip()==SOURCE_TREE and entry(repo,parent,SOURCE)=='040000 tree '+SOURCE_FOLDER_TREE+'\t'+SOURCE,'actual E02 source freeze/tree drift')
    freeze=HOST_FREEZE;freeze_tree=HOST_TREE
    need(git(repo,'rev-parse',freeze+'^{tree}').decode().strip()==freeze_tree and entry(repo,freeze,HOST)==entry(repo,parent,HOST)=='040000 tree '+HOST_FOLDER_TREE+'\t'+HOST,'exact public host freeze/tree drift')
    pins,refs=combined(repo,parent)
    merge(pins,EXTRA);merge(pins,folder(repo,parent,HOST,HOST_PINS))
    raw=blob(repo,parent,HOST+'/host.py');need(sha(raw)==HOST_PINS['host.py'],'exact host source drift')
    m=types.ModuleType('reviewed_e02_host_pins');m.__file__=HOST+'/host.py';exec(compile(raw,m.__file__,'exec'),m.__dict__)
    hp={'ci/'+p:h for p,h in m.PINS.items()};need(m.CASE=='DuoReaderUITests/E02ContinuousNoteTests/testActualCanvasNoteSaveReflowColdReopen' and m.GENERATED=='cd4f84e7dcab05bcb89632a56000de230a806b9f3a98b02a57697d28c5bc6605' and m.FREEZE==SOURCE_FREEZE,'exact E02 case/source drift')
    sourcepins={p.removeprefix(SOURCE+'/'):h for p,h in hp.items() if p.startswith(SOURCE+'/')};need(len(sourcepins)==6,'exact E02 six source inventory');folder(repo,parent,SOURCE,sourcepins);merge(pins,hp)
    own={n:sha(blob(repo,parent,FOLDER+'/'+n)) for n in ('README.md','generate.py','test_wiring.py')};need(blob(repo,parent,FOLDER+'/generate.py')==Path(__file__).read_bytes(),'generator not exact committed bytes');merge(pins,folder(repo,parent,FOLDER,own))
    for path,digest in pins.items():need(re.fullmatch(r'[A-Za-z0-9_./-]+',path) and re.fullmatch(r'[0-9a-f]{64}',digest) and sha(blob(repo,parent,path))==digest,'exact E02 preflight pin drift '+path)
    ancestry={}
    for ref in dict.fromkeys((*refs,BASE,SOURCE_FREEZE,freeze)):
        git(repo,'merge-base','--is-ancestor',ref,parent);n=int(git(repo,'rev-list','--count',ref+'..'+parent));need(n+2+8<=256,'bounded depth256 insufficient');ancestry[ref]=n+1
    trees=set(pins)|set(FORMAL_SCOPE)|{SOURCE,HOST,FOLDER,'ci/combined35-compile-draft','ci/third-batch-compile-draft'}
    rows=sorted([entry(repo,parent,p) for p in trees],key=lambda x:x.split('\t',1)[1]);need(len(rows)==len(trees) and all(rows),'exact source tree inventory')
    return template.decode(),pins,ancestry,trees,rows,freeze,freeze_tree

def render(repo,parent):
    text,pins,ancestry,trees,rows,freeze,freeze_tree=validate(repo,parent)
    text=replace(text,OLD,NEW,3);text=replace(text,OLD_MESSAGE,MESSAGE,2);text=replace(text,OLD_PARENT,parent,2)
    text=replace(text,'name: D10 actual Files archive structural native diagnostic v6 live callback stream','name: E02 actual curated continuous Canvas note reflow cold reopen')
    text=replace(text,'Exact D10 structural diagnostic and ciphertext','Exact E02 actual note and ciphertext')
    text=replace(text,'d10v6-native.','e02-native.');text=replace(text,'d10v6-transfer-','e02-transfer-',4);text=replace(text,'d10v6-failed-','e02-failed-',3);text=replace(text,'d10-archive-live-callback-v6-${{ github.run_id }}','e02-continuous-canvas-${{ github.run_id }}')
    checks=[]
    for ref,n in ancestry.items():checks.extend([f'git cat-file -e {ref}^{{commit}}',f'git merge-base --is-ancestor {ref} HEAD',f'test "$(git rev-list --count {ref}..HEAD)" = "{n}"'])
    checks.extend([f'test "$(git rev-parse {SOURCE_FREEZE}^{{tree}})" = {SOURCE_TREE}',f'test "$(git rev-parse {freeze}^{{tree}})" = {freeze_tree}',f'git diff --quiet {FORMAL} HEAD -- '+ ' '.join(FORMAL_SCOPE),"cat > ../trees <<'TREE_PINS'",*rows,'TREE_PINS','for p in '+' '.join(sorted(trees))+'; do git ls-tree HEAD -- "$p"; done | LC_ALL=C sort -k4,4 | cmp - ../trees',"cat > ../inputs <<'INPUTS'",*[h+'  '+path for path,h in sorted(pins.items())],'INPUTS','shasum -a 256 -c ../inputs',f'grep -Fq "VERSION=\'E02-CANVAS-1\'" {HOST}/receipt.py'])
    text=section(text,'          git merge-base --is-ancestor c74c2854dcfa178ec747aff22891efd97efe8e44 HEAD\n','          phase=REGRESSIONS\n',''.join('          '+x+'\n' for x in checks))
    suites=[f'run_regression COMBINED-SOURCE combined35-compile-draft/run.py python3 -I -B ci/combined35-compile-draft/run.py check --ref "$GITHUB_SHA"',f'run_regression E02-SOURCE e02-continuous-native-draft/test_draft.py python3 -I -B {SOURCE}/test_draft.py "$PWD" "$GITHUB_SHA" -q',f'run_regression E02-HOST e02-continuous-host-draft/test_host.py python3 -I -B {HOST}/test_host.py "$PWD" "$GITHUB_SHA" -q','run_regression ORIGINAL test_d09_original_gate.py python3 -I -B -m unittest discover -s ci -p test_d09_original_gate.py -q','run_regression CLEANUP exact-uuid-cleanup-v2-draft/test_cleanup.py python3 -I -B -m unittest discover -s ci/exact-uuid-cleanup-v2-draft -q','run_regression DECODER cancel-decoder-preflight-draft/test_decoder.py python3 -I -B -m unittest discover -s ci/cancel-decoder-preflight-draft -q','run_regression CLEAN git-status bash -c \'test -z "$(git status --short --untracked-files=all)"\'','printf \'E02 SOURCE REGRESSIONS OK\\n\' >&3']
    text=section(text,'          run_regression CANDIDATE archive-live-native-draft/test_candidate.py python3 -B ci/archive-live-native-draft/test_candidate.py "$PWD"\n','          phase=TOOLCHAIN\n',''.join('          '+x+'\n' for x in suites));text=replace(text,'D10 V3 REGRESSION','E02 REGRESSION',3)
    native='''          phase=NATIVE
          result=pass
          env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 \\
            bash ci/e02-continuous-host-draft/run.sh "$GITHUB_SHA" 3>&- || result=fail
          printf 'E02 NATIVE OUTCOME %s\\n' "$result" >&3
          phase=SEAL
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" GIT_NO_REPLACE_OBJECTS=1 GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA" \\
            bash ci/e02-continuous-host-draft/seal.sh "$result" "$temp/age/age" "$transfer" 3>&-
'''
    text=section(text,'          phase=NATIVE\n','          phase=SEALED\n',native)
    text=replace(text,'test "$result" = 0 || test "$result" = 1','test "$result" = pass || test "$result" = fail');text=replace(text,'if [[ "$result" = 1 ]];','if [[ "$result" = fail ]];');text=replace(text,'D10 CIPHERTEXT','E02 CIPHERTEXT',2)
    need(text.count('actions/upload-artifact@')==1 and text.count(HOST+'/run.sh "$GITHUB_SHA"')==1 and text.count(HOST+'/seal.sh "$result"')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text,'one-case native/cipher invariant')
    return text

def verify(repo,parent,head):
    exact(head);want=render(repo,parent).encode();need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'E02 activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and entry(repo,head,NEW).startswith('100644 blob '),'E02 exact activation scope');need(blob(repo,head,NEW)==want,'E02 exact activation bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('E02 WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent))
