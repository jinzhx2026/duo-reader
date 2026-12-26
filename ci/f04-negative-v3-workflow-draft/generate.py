"""Exact dormant one-case F04 distinct structural sender, no dispatch."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
TEMPLATE='ci/f04-negative-v2-workflow-draft'
TEMPLATE_PINS={'README.md':'9c0e933691a3c280953508c80d83ea8b90a9d52b1baba388ebef555b291bb82f','generate.py':'c55afd760faa8ed222ed990a57bd6ed3b9c3ecfd825f02eb1457959e2a644a19','test_wiring.py':'3a8af7c2c3e6a5af6a4a5ae83de01248534cdd447cb03eb85da063520a4816a5'}
TEMPLATE_FREEZE='2b414e87acb97a9c6ead1bd21382a58d61ad01d2';TEMPLATE_TREE='893e2bb9e4ece3b071ab43a07b7d434b020b3781'
DIR='ci/f04-negative-v3-workflow-draft'
NEW='.github/workflows/duo-f04-negative-structural-v3.yml'
MESSAGE='Verify F04 negative decision with exact canonical manifest replay [duo-f04-negative-structural-v3]'
TITLE='name: F04 actual negative citation decision structural diagnostic v3'
PREFIX='f04v3'
ARTIFACT='f04-negative-structural-v3'
LABEL='NEGATIVE V3'
SENDER='ci/f04-negative-state-v3-draft'
RECEIPT_FILE='receipt_v3.py'
SOURCES=[('ci/f04-negative-state-v3-draft', '92a5cc2257dfb3f961ef26aa3b45509b243d1e57', {'README.md': '79070829823fc5a27b3c7ecbb62da486168718735083c8027bc2090982ef1c4d', 'run.py': '4dfda999e4dbad00336d1e2ab8d81a66874cd59910beb350fbf2b51a6bb5fef3', 'receipt_v3.py': 'f331581f48b21d077d72cbb712dfbd78921b376c182ab6d16854516c32ba0d99', 'test_receipt.py': '0336daa7792a3835658cf0510c31bf29bf47637221ee21af3f92ac53f32eeef5'})]
FREEZES=(('92a5cc2257dfb3f961ef26aa3b45509b243d1e57', '679d4f1fc31b8c6e65b81a1942c2cec4ad814385'),)
REGRESSIONS=[('DISTINCT-RECEIPT', 'ci/f04-negative-state-v3-draft')]
FILES=('README.md','generate.py','test_wiring.py')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
    need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'unsafe exact source '+p);return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'exact reviewed template anchor '+a[:80]);return s.replace(a,b)
def pin_folder(repo,parent,folder,ref,pins):
    need(row(repo,parent,folder)==row(repo,ref,folder),'reviewed exact tree drift '+folder)
    need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines())=={folder+'/'+n for n in pins},'exact source inventory '+folder)
    return {folder+'/'+n:d for n,d in pins.items()}
def render(repo,parent):
    repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and not row(repo,parent,NEW),'exact fresh F04 path')
    need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete local generator history')
    extra=pin_folder(repo,parent,TEMPLATE,TEMPLATE_FREEZE,TEMPLATE_PINS)
    for folder,ref,pins in SOURCES:extra.update(pin_folder(repo,parent,folder,ref,pins))
    for ref,tree in ((TEMPLATE_FREEZE,TEMPLATE_TREE),*FREEZES):
        need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source freeze tree');git(repo,'merge-base','--is-ancestor',ref,parent)
    own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact generator inventory')
    for p in own:
        raw=blob(repo,parent,p);need((repo/p).read_bytes()==raw,'generator checkout drift');extra[p]=sha(raw)
    for p,d in extra.items():need(sha(blob(repo,parent,p))==d,'exact reviewed input '+p)
    m=types.ModuleType('f04_v2_generator_template');m.__file__=str(repo/TEMPLATE/'generate.py');exec(compile(blob(repo,parent,TEMPLATE+'/generate.py'),m.__file__,'exec'),m.__dict__)
    need(not row(repo,parent,m.NEW),'superseded V2 workflow present')
    text=m.render(repo,parent)
    text=once(text,m.NEW,NEW,3);text=once(text,m.MESSAGE,MESSAGE,2)
    text=once(text,'name: F04 actual negative citation decision structural diagnostic v2',TITLE)
    text=text.replace('f04v2-',PREFIX+'-').replace('f04-negative-structural-v2-',ARTIFACT+'-').replace('F04 V2 REGRESSION','F04 '+LABEL+' REGRESSION')
    text=once(text,'python3 -B '+m.V2+'/run.py --repo','python3 -B '+SENDER+'/run.py --repo')
    a='          # END EXACT V2 ANCESTRY\n';lines=''
    for ref,tree in ((TEMPLATE_FREEZE,TEMPLATE_TREE),*FREEZES):
        d=int(git(repo,'rev-list','--count',ref+'..'+parent));need(d+2<=256,'bounded actual new source ancestry')
        lines+='          git cat-file -e '+ref+'^{commit}\n          git merge-base --is-ancestor '+ref+' HEAD\n          test "$(git rev-list --count '+ref+'..HEAD)" = "'+str(d+1)+'"\n          test "$(git rev-parse '+ref+'^{tree})" = '+tree+'\n'
    text=once(text,a,lines+a)
    text=once(text,'          INPUTS\n          shasum',''.join('          '+d+'  '+p+'\n' for p,d in sorted(extra.items()))+'          INPUTS\n          shasum')
    old_clean='          test -z "$(git status --short --untracked-files=all)"\n'
    new_tests=''.join('          run_regression '+label+' '+folder+' python3 -I -B -m unittest discover -s '+folder+' -v\n' for label,folder in REGRESSIONS)
    text=once(text,old_clean,new_tests+old_clean)
    need(text.count('actions/upload-artifact@')==1 and text.count('F04 CIPHERTEXT SHA256 %s')==1 and text.count('python3 -B '+SENDER+'/run.py --repo')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text,'exact one-case encrypted-only outer')
    return text
def verify(repo,parent,head):
    need(re.fullmatch(r'[a-f0-9]{40}',head),'exact activation');want=render(repo,parent).encode()
    need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and blob(repo,head,NEW)==want,'activation scope/bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F04 DISTINCT WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent))
