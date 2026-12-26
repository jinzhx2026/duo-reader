"""Dormant exact-parent D10-ARCHIVE-3 activation; reviewed v2 template untouched."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
BASE='95ec3533440d8fd68b6b02a990a85b24d90d3f36'
REVIEW='b3ad938dc1978f110277209fa1833790e3e6681b'
TEMPLATE='ci/archive-live-workflow-draft/generate.py'
TEMPLATE_SHA='7328881ca96e637e551d75b800af1dcab8b5d07acde829758524ada8799ac06f'
FOLDER='ci/archive-live-workflow-v3-draft'
STRUCT='ci/archive-live-structural-v3-draft'
PATH='.github/workflows/duo-d10-archive-live-structural-v3.yml'
WRAPPER=FOLDER+'/run.py'
MESSAGE='Verify actual D10 Files archive recover structural evidence v3 [duo-d10-archive-live-structural-v3]'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
FIXED={
 WRAPPER:'f8fbfb19cd78a04dc500c970181d929bf1adc5bc976b5c9db57a269effc0faf3',
 STRUCT+'/structural.py':'3b4401adf5bf5e0a807eed6df1fa33a75912270382f765bb9d3456c762931a8c',
 STRUCT+'/test_review.py':'a46983d0b56a21d96b525fb69608524638a922a19eb974973cc88ce7214c47c5',
 STRUCT+'/test_structural.py':'a4f50fefbfd078c1aa7ec8799bfe88f1931dcb3078d2aea9f03d96752d886cf8',
 STRUCT+'/README.md':'63f1b8d8e05be85876003f72faaa756e2781d07f67d5f31aa72c5c4bfe0f92f7',
 STRUCT+'/structural-review.patch':'4edec523c8b699c94eaae389366971c92454e92b3b4b366dc92c2949622cb73b',
 TEMPLATE:TEMPLATE_SHA,
}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(b):return hashlib.sha256(b).hexdigest()
def entry(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def exact_replace(s,a,b,count=1):
    need(s.count(a)==count,'reviewed template anchor drift: '+a[:80]);return s.replace(a,b)
def load_template(repo,parent):
    raw=git(repo,'show',parent+':'+TEMPLATE)
    need(sha(raw)==TEMPLATE_SHA and entry(repo,parent,TEMPLATE).startswith('100644 blob '),'old template drift')
    m=types.ModuleType('d10_v3_old_template');m.__file__=str(repo/TEMPLATE);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def pin_inputs(repo,parent):
    need(re.fullmatch(r'[0-9a-f]{40}',parent) and git(repo,'rev-parse','--verify',parent+'^{commit}').decode().strip()==parent,'exact v3 parent')
    need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full v3 generator history required')
    need(not entry(repo,parent,PATH),'v3 activation workflow already exists')
    for ancestor in (BASE,REVIEW):
        git(repo,'merge-base','--is-ancestor',ancestor,parent)
        need(int(git(repo,'rev-list','--count',ancestor+'..'+parent))+2<=256,'depth256 insufficient for v3 tests')
    expected={FOLDER+'/'+n for n in ('generate.py','run.py','test_wiring.py','README.md')}|{STRUCT+'/'+n for n in ('structural.py','test_review.py','test_structural.py','README.md','structural-review.patch')}
    actual={r.split('\t',1)[1] for r in git(repo,'ls-tree','-r',parent,'--',FOLDER,STRUCT).decode().splitlines()}
    need(actual==expected,'unexpected v3 source inventory')
    pins={}
    for path in sorted(expected|{TEMPLATE}):
        need(entry(repo,parent,path).startswith('100644 blob '),'unsafe v3 source mode')
        raw=git(repo,'show',parent+':'+path);digest=sha(raw)
        if path in FIXED:need(digest==FIXED[path],'reviewed v3 input drift '+path)
        if path==FOLDER+'/generate.py':need(raw==Path(__file__).read_bytes(),'generator differs from committed source')
        pins[path]=digest
    data=git(repo,'show',parent+':'+STRUCT+'/structural.py').decode()
    need("VERSION='D10-ARCHIVE-3'" in data and "KIND='archive-live-structural'" in data and re.findall(r"^RECIPIENT='([^']+)'$",data,re.M)==[RECIPIENT],'v3 receipt scope/recipient drift')
    need("FAIL_ONLY={'build.log':32<<20,'archive-partial-state.json':56<<20}" in data,'v3 fail allowlist drift')
    return pins
def render(repo,parent):
    repo=Path(repo).resolve();pins=pin_inputs(repo,parent);old=load_template(repo,parent)
    # The old exact template remains responsible for all reviewed v2 source
    # trees, wrapper, ancestor and native-toolchain pins. It is not modified.
    text=old.render(repo,parent)
    text=exact_replace(text,old.PATH,PATH,3)
    text=exact_replace(text,old.MESSAGE,MESSAGE,2)
    text=exact_replace(text,'name: D10 actual Files archive structural native diagnostic','name: D10 actual Files archive structural native diagnostic v3')
    text=exact_replace(text,'d10-transfer-','d10v3-transfer-',4)
    text=exact_replace(text,'d10-failed-','d10v3-failed-',3)
    text=exact_replace(text,'d10-native.','d10v3-native.')
    text=exact_replace(text,'d10-archive-live-structural-${{ github.run_id }}','d10-archive-live-structural-v3-${{ github.run_id }}')
    text=exact_replace(text,'python3 -I -B '+old.WRAPPER,'python3 -I -B '+WRAPPER)
    ancestry='          git merge-base --is-ancestor '+old.ANCESTORS[-1]+' HEAD'
    text=exact_replace(text,ancestry,ancestry+'\n'+''.join('          git merge-base --is-ancestor '+a+' HEAD\n' for a in (BASE,REVIEW)).rstrip('\n'))
    pin_lines=''.join('          '+digest+'  '+path+'\n' for path,digest in sorted(pins.items()))
    text=exact_replace(text,'          INPUTS\n          shasum',pin_lines+'          INPUTS\n          shasum')
    recipient_line='          test "$(grep \'^RECIPIENT=\' ci/archive-live-structural-draft/structural.py)" = "RECIPIENT=\''+RECIPIENT+'\'"'
    text=exact_replace(text,recipient_line,recipient_line+'\n          test "$(grep \'^RECIPIENT=\' '+STRUCT+'/structural.py)" = "RECIPIENT=\''+RECIPIENT+'\'"\n          grep -Fq "VERSION=\'D10-ARCHIVE-3\'" '+STRUCT+'/structural.py')
    clean='          test -z "$(git status --short --untracked-files=all)"'
    text=exact_replace(text,clean,'          python3 -B '+STRUCT+'/test_structural.py "$PWD" 3>&-\n          D10_REPO="$PWD" python3 -B '+STRUCT+'/test_review.py 3>&-\n'+clean)
    text=exact_replace(text,'D10 SOURCE REGRESSIONS OK','D10 V3 SOURCE REGRESSIONS OK')
    # Same single free lease, native toolchain, cleanup, transfer and exact
    # one-case lifecycle. A wrapper status 2 never transfers any ciphertext.
    need('python3 -I -B '+old.WRAPPER not in text and text.count('python3 -I -B '+WRAPPER)==1,'wrong sender invocation')
    return text
def verify_activation(repo,parent,head):
    expected=render(repo,parent).encode();need(re.fullmatch(r'[0-9a-f]{40}',head),'exact v3 head')
    need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'v3 activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+PATH and entry(repo,head,PATH).startswith('100644 blob '),'v3 activation scope')
    need(git(repo,'show',head+':'+PATH)==expected,'v3 activation bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify_activation(a.repo,a.parent,a.verify_head);print('D10 ARCHIVE V3 STRUCTURAL WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent))
