"""One new A05 pure system restore route fixture + independent strict same36 compile."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd();DIR='ci/a05-system-restore-36-compile-draft';SOURCE='ci/a05-system-restore-draft'
OLD='ci/combined36-purge-filelist-draft/run.py'
ACTUAL='78e94919ff2500b96f36e271248faf99b0763621';ACTUAL_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
ACTUAL_WORKFLOW='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';ACTUAL_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
SOURCE_FREEZE='a85cd87f08fc307311276a97049c892d3ae426cd';SOURCE_TREE='66dfea528dae67540a231495d8f22e92a5b7ced6'
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='3f890afcd1fa5dd8300e420c707e93a60dd283370759e1e3e1b1acecf3cd771f'
PRODUCT='DuoReader/LibraryView.swift'
PRE='dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc';POST='5940bdc08b181950835b5c8c9f95f95319c8eb51886606532358e6b2e4863e21'
LAYOUT='DuoReader/ReaderLayout.swift';LAYOUT_SHA='66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06'
SUPPORT='DuoReader/HingeBookWindow.swift';SUPPORT_SHA='8770c001807f378f4c3aa0506c2f7a612a46d8e9a63dde2e637dbda2ea7d301b'
HOST_SHA='15d3348089a88752be673da6cf00f655fa40bf74131979457f6fa42007359223'
MARKER='A05_SYSTEM_RESTORE_36_STRICT_COMPILE_ONLY OK';HOST_MARKER='A05_SYSTEM_RESTORE_ROUTE_HOST_OK'
CHECK='A05_SYSTEM_RESTORE_36_SOURCE_REGRESSIONS OK';PREP='A05_SYSTEM_RESTORE_36_SOURCE_ONLY_OK'
PINS={
 OLD:'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75',
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 SUPPORT:SUPPORT_SHA,
 SOURCE+'/Fixture.swift.in':'e5e8fe77b082adac60e3b9c926d31617eda6ce1e2ff9eaf5c28e9d73427f1e4c',
 SOURCE+'/README.md':'75867d161597c47e5a68fb020b4e958b16b1848bb922a7efd01e3f38acbc5347',
 SOURCE+'/check.py':'91ad44a5332a4bc80da91b080e30ba8d6a73461d2de1e8e19c0d074dd4ee35cf',
 SOURCE+'/manifest.json':'826d5a7425b90c9fba0c73fa88d2666d4c374c1d41e8b8e93195513c9cdd9029',
 SOURCE+'/restore.patch':'87fd70767f09677ee5ffd92e892cb2dab99aeacfdf40ec0cae6c49ecd29b0412',
 SOURCE+'/test_check.py':'4cb7886608441c7d22a1fa3d6f02ca59d659b1b288eb633777a9653378432410',
}
PLISTS={'Config/Reader.plist':'eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4','Config/Share.plist':'d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2'}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(rows):return sha(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
def module(root,ref,path,name):
    p=root/path;raw=sp.check_output(['git','--no-replace-objects','-C',str(root),'show',ref+':'+path],timeout=30)
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(raw)==sha(p.read_bytes())==PINS[path],'exact module '+path)
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def load(root,ref):
    base=module(root,ref,OLD,'actual_prior_combined36_A05')
    _,_,_,prior,old,previous,m,prior_map,g,first,filelist=base.load(root,ref)
    for commit,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE)):
        g.git(root,'merge-base','--is-ancestor',commit,ref);need(g.git(root,'show','-s','--format=%T',commit).decode().strip()==tree,'exact source freeze')
    need(sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,'actual previous strict workflow')
    for n,h in PINS.items():
        g.source_input(root,ref,n,h);need(sha(g.blob(root,SOURCE_FREEZE,n))==h,'exact frozen support '+n)
    need(g.git(root,'ls-tree','-r',ref,'--',SOURCE)==g.git(root,'ls-tree','-r',SOURCE_FREEZE,'--',SOURCE),'exact candidate folder')
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[PRODUCT]==PRE and prior_map[LAYOUT]==LAYOUT_SHA,'actual prior cue-cleared 36')
    finalmap={**prior_map,PRODUCT:POST};need(len(finalmap)==36 and mapsha(finalmap)==NEW_MAP,'exact independent A05 same36')
    source=module(root,ref,SOURCE+'/check.py','reviewed_a05_source')
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            result,initial,final,fixture,layout=source.load(rr,rf)
            need(len(initial)==len(final)==36 and result['oldMap']==prior_map and {n:sha(b) for n,b in final.items()}==finalmap and sha(fixture)==HOST_SHA and sha(layout)==LAYOUT_SHA,'exact A05 same36 and generated host source')
            return initial,final
    return base,prior,old,Overlay(),m,finalmap,g,first,filelist
def generated_host(root,ref,g,source):
    # Actual product bytes in the prepared checkout, not only a model.
    product=g.regular(root/PRODUCT);layout=g.regular(root/LAYOUT)
    for n,raw,h in ((PRODUCT,product,POST),(LAYOUT,layout,LAYOUT_SHA)):
        need(sha(raw)==h,'exact prepared A05 host input '+n)
    support=g.source_input(root,ref,SUPPORT,SUPPORT_SHA)
    manifest=json.loads(g.source_input(root,ref,SOURCE+'/manifest.json',PINS[SOURCE+'/manifest.json']))
    before=product.replace(source.NEW_SHOWN,source.OLD_SHOWN).replace(source.NEW_RESTORE,source.OLD_RESTORE)
    need(sha(before)==PRE,'exact independently reversed prior36 LibraryView')
    snippets=source.exact_expression(before,product,support,manifest)
    template=g.source_input(root,ref,SOURCE+'/Fixture.swift.in',PINS[SOURCE+'/Fixture.swift.in']).decode()
    for key,value in snippets.items():
        marker='@@'+key.upper()+'@@';need(template.count(marker)==1,'exact extraction marker')
        template=template.replace(marker,value)
    out=template.encode();need(sha(out)==HOST_SHA and '@@' not in template,'exact generated A05 host source')
    return out,layout
def source_check(root,ref,follow,g):
    _,final=follow.reconstruct(root,ref)
    need(sha(final[PRODUCT])==POST and sha(final[LAYOUT])==LAYOUT_SHA,'actual A05 product source input')
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work):
    source=module(root,ref,SOURCE+'/check.py','actual_prepared_a05_host_source')
    code=work/'A05Fixture.swift';layout=work/'ReaderLayout.swift';binary=work/'a05-restore'
    need(not code.exists() and not layout.exists() and not binary.exists(),'fresh A05 host scratch')
    fixture,actual_layout=generated_host(root,ref,g,source)
    with code.open('xb') as f:f.write(fixture)
    with layout.open('xb') as f:f.write(actual_layout)
    cmd=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk',sdk,'-O',layout,code,'-o',binary]
    if not prior.phase(root,work,'A05-restore-compile',cmd,300):return False
    if not prior.phase(root,work,'A05-restore-fixture',[binary],120,HOST_MARKER):return False
    return (work/'A05-restore-fixture.log').read_text().splitlines()==[HOST_MARKER]
def unique_pairs(pairs):
    data={}
    for k,v in pairs:need(k not in data,'duplicate log JSON key');data[k]=v
    return data
def app_report(raw):
    lines=raw.decode('utf8','strict').splitlines();prefix='STRICT_SWIFT_FILELIST_EXACT_RECORDS OK ';rows=[l[len(prefix):] for l in lines if l.startswith(prefix)]
    need(len(rows)==1,'exact compiler record marker');report=json.loads(rows[0],object_pairs_hook=unique_pairs)
    need(set(report)=={'DuoReader','DuoReaderUITests'},'exact compiled target records')
    for target,count in (('DuoReader',35),('DuoReaderUITests',1)):
        row=report[target];hashes=row.get('matchingFileSHA256')
        need(set(row)=={'required','matchingFileSHA256'} and type(row['required']) is int and row['required']==count and isinstance(hashes,list) and bool(hashes) and hashes==sorted(set(hashes)) and all(re.fullmatch('[0-9a-f]{64}',x) for x in hashes),'exact A05 same36 compiler records')
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith('GENERATED_PLIST '+p+' ')]
        need(seen==['GENERATED_PLIST '+p+' '+h]*2,'exact prior generated plist bytes before/after')
    return report
def aggregate(root,ref,base,prior,old,follow,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print('PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS',flush=True)
    print('PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS',flush=True)
    with tempfile.TemporaryDirectory(prefix='a05-restore36-host-') as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work)
        except Exception as error:print('PRIVATE_A05_HOST_FAILURE',repr(error),flush=True)
        print('A05_SYSTEM_RESTORE_HOST','PASS' if ok else 'FAIL',flush=True)
        app=prior.phase(root,work,'strict-app-execution',[sys.executable,'-I','-B',root/DIR/'run.py','app','--ref',ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report((work/'strict-app-execution.log').read_bytes());print('A05_EXACT36_INPUTS',json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print('PRIVATE_A05_APP_AUDIT_FAILURE',repr(error),flush=True);app=False
        print('A05_STRICT_APP','PASS' if app else 'FAIL',flush=True);need(ok and app,'new A05 host or strict app audit failed')
    print(MARKER,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','prepare','compile','app'));p.add_argument('--ref',required=True);a=p.parse_args()
    base,prior,old,follow,m,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=='check':source_check(ROOT,a.ref,follow,g)
    elif a.mode=='prepare':old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=='app':base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
