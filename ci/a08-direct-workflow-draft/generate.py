"""Exact dormant one-case A08 direct notes/Atlas native workflow, no dispatch."""
import argparse,hashlib,re,subprocess as sp,types
from pathlib import Path
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
COMPILED='78e94919ff2500b96f36e271248faf99b0763621';COMPILED_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';COMPILED_PARENT='92a5cc2257dfb3f961ef26aa3b45509b243d1e57';COMPILED_WORKFLOW='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';COMPILED_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5';COMPILED_MESSAGE='Compile combined 36 cue-cleared paths and exact SwiftFileList records [duo-combined36-d04-purge-exact-filelist]'
TEMPLATE_REF='e2be4d64de7d4eff213ed6a2c18efb1f1f6e5f2f';TEMPLATE_TREE='a5514adbd22a842e77d1150a563517110a9bf7a2';TEMPLATE_PARENT='06647d9c3fa3db9af53fc47f727f9ba8caab8c6d';TEMPLATE='.github/workflows/duo-d10-archive-live-callback-v6.yml';TEMPLATE_SHA='002aa7a4b327c371d6658381cf2dcc96a032ecf34948f6321230616b5dba762c';TEMPLATE_MESSAGE='Verify actual D10 Files archive recover live callback stream v6 [duo-d10-archive-live-callback-v6]'
SOURCE='ci/a08-direct-entry-draft';SOURCE_FREEZE='078d29d84bf12ff9511c70002a9b97445f40bdc9';SOURCE_TREE='5b63ef15bb3cc5f2c0db96dd075bf59ef0534551';HOST='ci/a08-direct-native-draft';HOST_FREEZE='3ad69e3740e5b8a511213b250d434ad4452cbe85';HOST_TREE='54d830f19e7c8b46cd4fd9cd2c3bcecace4b534f';FOLDER='ci/a08-direct-workflow-draft'
HOST_PINS={'README.md':'72b532d89fe66e6d2cbe653efcc716c12f2a4829f191adef4abfef65975dc3eb','capture.py':'89190d796db2e6bdb24ae441df5d3d24daa886794bc6862daddd7e8764e78608','receipt.py':'795c00fb3dc96b3ea243a9a40375db9daaab904d9ce32ece69be16a25c2a8484','run.sh':'cb0f7fe18802ca71bcb2e32e611945b1d9928c96da917c27129c51fe99fbed82','seal.sh':'3e92542e215e761b8a8e09a5e8410ba6a9b2ccbbf63d03198369a2bc9618528e','test_runner.py':'73ad9c5e5ed72d841306235d9339a598baeeb07ae103b26d75197992b14ee78d'}
EXTRA={TEMPLATE:TEMPLATE_SHA,COMPILED_WORKFLOW:COMPILED_SHA,'ci/archive-live-generated-v5-draft/cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c','ci/receipt/verify.py':'3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1','ci/a03-geometry-receipt-draft/receipt.py':'9407d887834b9a9a1f6888cdd1a89d52cc78272d3258e0a6b51e5ff3fee955a2','ci/test_d09_original_gate.py':'b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8','ci/exact-uuid-cleanup-v2-draft/test_cleanup.py':'dfa98e84fa2615e09200f219c7198a19efa68feeffef3c972fb17cc049e9a754','ci/cancel-decoder-preflight-draft/test_decoder.py':'fc134f4d622bc4ef718a01ba04f0b1974571cb3cffc50c1119b301ab3b6d843d'}
SUPPORT=('ci/combined36-purge-filelist-draft','ci/combined36-compile-draft','ci/combined36-d04-consumer-draft','ci/combined35-compile-draft','ci/third-batch-compile-draft')
CASE='DuoReaderUITests/A08DirectEntryUITests/testDirectNoteEditorAndAtlasInitialFocusReturn';GENERATED='3aaf99ce9a256bdd1c56a4f768f81802aefa4e700472ab004bb998e6a1e69ea2';RECORDER='e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02';DECODER='68f9b3e901ebe1f162d3cfe3a0dec3ad46a4e7e5a9c6f257c9cf3991c8ab69a2';NEW='.github/workflows/duo-a08-direct-comparison-native.yml';MESSAGE='Verify actual A08 direct note editor and Atlas initial focus [duo-a08-direct-comparison-native]';LABELS=('A08-SOURCE','A08-HOST','ORIGINAL','CLEANUP','DECODER','CLEAN')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=90)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def exact(s):need(re.fullmatch('[0-9a-f]{40}',s) is not None,'exact full SHA')
def entry(repo,ref,path):return git(repo,'ls-tree',ref,'--',path).decode().strip()
def blob(repo,ref,path):
    row=entry(repo,ref,path);need(re.fullmatch(r'100(?:644|755) blob [0-9a-f]{40}\t'+re.escape(path),row) is not None,'unsafe exact input '+path);return git(repo,'show',ref+':'+path)
def replace(t,a,b,count=1):need(t.count(a)==count,'exact historic template drift '+a[:80]);return t.replace(a,b)
def section(s,a,b,new):need(s.count(a)==s.count(b)==1,'exact template boundary');i=s.index(a);j=s.index(b,i);return s[:i]+new+s[j:]
def merge(dst,src):
    for n,h in src.items():need(n not in dst or dst[n]==h,'conflicting actual source pin '+n);dst[n]=h

def historical(repo,ref,tree,parent,path,msg,digest):
    need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree and git(repo,'show','-s','--format=%P',ref).decode().strip()==parent and git(repo,'show','-s','--format=%B',ref).decode().rstrip('\n')==msg and git(repo,'diff','--no-renames','--name-status',parent,ref,'--').decode().strip()=='A\t'+path,'exact historical workflow identity');raw=blob(repo,ref,path);need(sha(raw)==digest,'exact historical workflow bytes');return raw.decode()
def folder(repo,parent,path,pins,freeze=None):
    rows=git(repo,'ls-tree','-r',parent,'--',path).decode().splitlines();need({x.split('\t',1)[1] for x in rows}=={path+'/'+n for n in pins} and all(x.startswith('100644 blob ') for x in rows),'exact folder inventory/mode '+path)
    if freeze:need(entry(repo,parent,path)==entry(repo,freeze,path),'exact frozen folder tree '+path)
    for n,h in pins.items():need(sha(blob(repo,parent,path+'/'+n))==h and (not freeze or sha(blob(repo,freeze,path+'/'+n))==h),'exact folder byte '+path+'/'+n)
    return {path+'/'+n:h for n,h in pins.items()}
def compiled_inputs(repo,parent):
    text=historical(repo,COMPILED,COMPILED_TREE,COMPILED_PARENT,COMPILED_WORKFLOW,COMPILED_MESSAGE,COMPILED_SHA);need(blob(repo,parent,COMPILED_WORKFLOW)==text.encode(),'actual compiled workflow drift');a="          cat > ../inputs <<'END'\n";b='          END\n';need(text.count(a)==text.count(b)==1,'exact compiled source input block');rows=text.split(a,1)[1].split(b,1)[0].splitlines();pins={}
    for row in rows:
        m=re.fullmatch(r'          ([0-9a-f]{64})  ([A-Za-z0-9_./-]+)',row);need(m is not None and m[2] not in pins,'exact prior compiler pin inventory');pins[m[2]]=m[1]
    refs=tuple(re.findall(r'^          git cat-file -e ([0-9a-f]{40})\^\{commit\}$',text,re.M));need(len(pins)==126 and len(refs)==20 and len(set(refs))==20 and FORMAL in refs,'exact validated 126-input/20-ancestor inventory');
    for path,h in pins.items():need(sha(blob(repo,parent,path))==h and entry(repo,parent,path)==entry(repo,COMPILED,path),'validated combined36 dependency drift '+path)
    for path in SUPPORT:need(entry(repo,parent,path)==entry(repo,COMPILED,path),'exact prior compiler support folder drift '+path)
    return pins,refs

def validate(repo,parent):
    repo=Path(repo).resolve();exact(parent);need(git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false' and not entry(repo,parent,NEW),'exact complete unique parent');need(not git(repo,'diff','--name-only',FORMAL,parent,'--',*SCOPE),'formal product drift')
    text=historical(repo,TEMPLATE_REF,TEMPLATE_TREE,TEMPLATE_PARENT,TEMPLATE,TEMPLATE_MESSAGE,TEMPLATE_SHA);need(blob(repo,parent,TEMPLATE)==text.encode(),'exact native template remains frozen')
    pins,refs=compiled_inputs(repo,parent);merge(pins,EXTRA)
    for freeze,tree in ((SOURCE_FREEZE,SOURCE_TREE),(HOST_FREEZE,HOST_TREE)):
        exact(freeze);need(git(repo,'rev-parse',freeze+'^{tree}').decode().strip()==tree,'exact A08 source/host freeze')
    merge(pins,folder(repo,parent,HOST,HOST_PINS,HOST_FREEZE));raw=blob(repo,parent,HOST+'/capture.py');c=types.ModuleType('reviewed_a08_capture');c.__file__=str(repo/HOST/'capture.py');exec(compile(raw,c.__file__,'exec'),c.__dict__);need(c.CASE==CASE and c.GENERATED==GENERATED and c.RECORDER==RECORDER and c.DECODER==DECODER and c.CLIPS==('01-note','02-atlas') and c.EXPERIMENT=='actual-a08-direct-comparison-v1' and c.SOURCE_FREEZE==SOURCE_FREEZE and c.SOURCE_TREE==SOURCE_TREE,'exact A08 native case/source scope');sourcepins={n.removeprefix(SOURCE+'/'):h for n,h in c.PINS.items() if n.startswith(SOURCE+'/')};need(len(sourcepins)==5,'exact original A08 five source inventory');merge(pins,folder(repo,parent,SOURCE,sourcepins,SOURCE_FREEZE));merge(pins,c.PINS)
    own={n:sha(blob(repo,parent,FOLDER+'/'+n)) for n in ('README.md','generate.py','test_wiring.py')};need(blob(repo,parent,FOLDER+'/generate.py')==Path(__file__).read_bytes(),'exact new outer source bytes');merge(pins,folder(repo,parent,FOLDER,own))
    for path,h in pins.items():need(re.fullmatch(r'[A-Za-z0-9_./-]+',path) and re.fullmatch('[0-9a-f]{64}',h) and sha(blob(repo,parent,path))==h,'exact all native preparation pins '+path)
    anc={}
    for r in dict.fromkeys((*refs,COMPILED,TEMPLATE_REF,SOURCE_FREEZE,HOST_FREEZE)):
        git(repo,'merge-base','--is-ancestor',r,parent);anc[r]=int(git(repo,'rev-list','--count',r+'..'+parent))
    depth=next((n for n in (128,256,512) if max(anc.values())+2+8<=n),None);need(depth is not None,'bounded native ancestor distance exceeds512');trees=set(pins)|set(SCOPE)|set(SUPPORT)|{SOURCE,HOST,FOLDER};rows=sorted((entry(repo,parent,n) for n in trees),key=lambda x:x.split('\t',1)[1]);need(all(rows),'exact full tree/leaf pins');return text,pins,anc,depth,trees,rows

def render(repo,parent):
    text,pins,anc,depth,trees,rows=validate(repo,parent)
    for a,b,c in ((TEMPLATE,NEW,3),(TEMPLATE_PARENT,parent,2),(TEMPLATE_MESSAGE,MESSAGE,2),('name: D10 actual Files archive structural native diagnostic v6 live callback stream','name: A08 actual direct note editor and Atlas initial focus',1),('Exact D10 structural diagnostic and ciphertext','Exact A08 actual comparison fixture and ciphertext',1),('d10v6-native.','a08-native.',1),('d10v6-transfer-','a08-transfer-',4),('d10v6-failed-','a08-failed-',3),('d10-archive-live-callback-v6-${{ github.run_id }}','a08-direct-comparison-${{ github.run_id }}',1),('--depth=256','--depth='+str(depth),1)):
        text=replace(text,a,b,c)
    checks=[]
    for r,n in anc.items():checks.extend([f'git cat-file -e {r}^{{commit}}',f'git merge-base --is-ancestor {r} HEAD',f'test "$(git rev-list --count {r}..HEAD)" = "{n+1}"'])
    for r,tree in ((COMPILED,COMPILED_TREE),(TEMPLATE_REF,TEMPLATE_TREE),(SOURCE_FREEZE,SOURCE_TREE),(HOST_FREEZE,HOST_TREE)):checks.append(f'test "$(git rev-parse {r}^{{tree}})" = {tree}')
    checks.extend(['git diff --quiet '+FORMAL+' HEAD -- '+' '.join(SCOPE),"cat > ../trees <<'TREE_PINS'",*rows,'TREE_PINS','for p in '+' '.join(sorted(trees))+'; do git ls-tree HEAD -- "$p"; done | LC_ALL=C sort -k4,4 | cmp - ../trees',"cat > ../inputs <<'INPUTS'",*[h+'  '+p for p,h in sorted(pins.items())],'INPUTS','shasum -a 256 -c ../inputs',f'grep -Fq "VERSION=\'A08-DIRECT-1\'" {HOST}/receipt.py'])
    text=section(text,'          git merge-base --is-ancestor c74c2854dcfa178ec747aff22891efd97efe8e44 HEAD\n','          phase=REGRESSIONS\n',''.join('          '+x+'\n' for x in checks))
    suites=[f'run_regression A08-SOURCE a08-direct-entry-draft/test_source.py python3 -I -B {SOURCE}/test_source.py "$PWD" "$GITHUB_SHA" -q',f'run_regression A08-HOST a08-direct-native-draft/test_runner.py python3 -I -B {HOST}/test_runner.py "$PWD" "$GITHUB_SHA" -q','run_regression ORIGINAL test_d09_original_gate.py python3 -I -B -m unittest discover -s ci -p test_d09_original_gate.py -q','run_regression CLEANUP exact-uuid-cleanup-v2-draft/test_cleanup.py python3 -I -B -m unittest discover -s ci/exact-uuid-cleanup-v2-draft -q','run_regression DECODER cancel-decoder-preflight-draft/test_decoder.py python3 -I -B -m unittest discover -s ci/cancel-decoder-preflight-draft -q','run_regression CLEAN git-status bash -c \'test -z "$(git status --short --untracked-files=all)"\'','printf \'A08 SOURCE REGRESSIONS OK\\n\' >&3']
    text=section(text,'          run_regression CANDIDATE archive-live-native-draft/test_candidate.py python3 -B ci/archive-live-native-draft/test_candidate.py "$PWD"\n','          phase=TOOLCHAIN\n',''.join('          '+x+'\n' for x in suites));text=replace(text,'D10 V3 REGRESSION','A08 REGRESSION',3)
    native=f'''          phase=NATIVE
          result=pass
          env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 \\
            bash {HOST}/run.sh 3>&- || result=fail
          printf 'A08 NATIVE OUTCOME %s\\n' "$result" >&3
          phase=SEAL
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" GIT_NO_REPLACE_OBJECTS=1 GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA" \\
            bash {HOST}/seal.sh "$result" "$temp/age/age" "$transfer" 3>&-
'''
    text=section(text,'          phase=NATIVE\n','          phase=SEALED\n',native);text=replace(text,'test "$result" = 0 || test "$result" = 1','test "$result" = pass || test "$result" = fail');text=replace(text,'if [[ "$result" = 1 ]];','if [[ "$result" = fail ]];');text=replace(text,'D10 CIPHERTEXT','A08 CIPHERTEXT',2)
    need(text.count('actions/upload-artifact@')==1 and text.count(HOST+'/run.sh 3>&- || result=fail')==1 and text.count(HOST+'/seal.sh "$result"')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text and 'run_regression CANDIDATE archive-live' not in text,'one actual A08 case/cipher only');return text

def verify(repo,parent,head):
    exact(head);want=render(repo,parent).encode();need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity');need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and entry(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==want,'exact one activation path/bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');x=p.parse_args()
    if x.verify_head:verify(x.repo,x.parent,x.verify_head);print('A08 WORKFLOW SCOPE ONLY OK')
    else:print(render(x.repo,x.parent),end='')
