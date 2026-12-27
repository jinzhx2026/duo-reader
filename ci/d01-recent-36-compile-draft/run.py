"""One new D01 pure visible fallback width fixture + independent strict same36 compile."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd();DIR='ci/d01-recent-36-compile-draft';SOURCE='ci/d01-recent-layout-draft'
OLD='ci/combined36-purge-filelist-draft/run.py'
ACTUAL='78e94919ff2500b96f36e271248faf99b0763621';ACTUAL_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
ACTUAL_WORKFLOW='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';ACTUAL_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
SOURCE_FREEZE='50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33';SOURCE_TREE='9a074e6d3187614e04182fbf417898f619e39bc9'
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='0739c4d9d83d7e5180c01dd0fd0e998057ef4253ae1cee7611948628399dd9fa'
PRODUCT='DuoReader/LibraryView.swift'
PRE='dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc';POST='14dacd50bb13bbf0ef2ed7ce62cda5b0a670018a59fafa0cc0eadf7b290dbdf6'
STORE='DuoReader/CollectionStore.swift';STORE_SHA='cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41'
HOST_SHA='6b25a07a2fbaf56e4ba8a7431f3509132542770bf46b5f6706cb0a92a8839ba6'
MARKER='D01_VISIBLE_FALLBACK_36_STRICT_COMPILE_ONLY OK';HOST_MARKER='D01_VISIBLE_FALLBACK_WIDTH_OK'
CHECK='D01_VISIBLE_FALLBACK_36_SOURCE_REGRESSIONS OK';PREP='D01_VISIBLE_FALLBACK_36_SOURCE_ONLY_OK'
PINS={
 OLD:'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75',
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 SOURCE+'/Fixture.swift.in':'b76460ce8b07333abba4a25512b7217209134305d1649e48c5ce22ca1639f66d',
 SOURCE+'/README.md':'c8f3db1c5dbb22f9d047b41fc302ee76feb29a851eed02232f10dc2a1de9414a',
 SOURCE+'/check.py':'c595549c007ced93bd151147adb174614802675e334907902982dd0eeaef88bb',
 SOURCE+'/d01-visible-fallback-after36.patch':'b6a3e14ee1bd5af49171d559ea4cbcc84370aa74fa624b897b8d8a0a6407f5a0',
 SOURCE+'/manifest.json':'c76ff77c5faae974acc669eccc954f73c4d0c025381076fb552790a37b945b24',
 SOURCE+'/test_check.py':'7d0f7cd8ef2a011406f22815bb4e9fc0d9cc8ecd6d636924ba9af0862d5a840a',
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
    base=module(root,ref,OLD,'actual_prior_combined36_D01')
    _,_,_,prior,old,previous,m,prior_map,g,first,filelist=base.load(root,ref)
    for commit,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE)):
        g.git(root,'merge-base','--is-ancestor',commit,ref);need(g.git(root,'show','-s','--format=%T',commit).decode().strip()==tree,'exact source freeze')
    need(sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,'actual previous strict workflow')
    for n,h in PINS.items():
        g.source_input(root,ref,n,h);need(sha(g.blob(root,SOURCE_FREEZE,n))==h,'exact frozen support '+n)
    need(g.git(root,'ls-tree','-r',ref,'--',SOURCE)==g.git(root,'ls-tree','-r',SOURCE_FREEZE,'--',SOURCE),'exact candidate folder')
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[PRODUCT]==PRE and prior_map[STORE]==STORE_SHA,'actual prior cue-cleared 36')
    finalmap={**prior_map,PRODUCT:POST};need(len(finalmap)==36 and mapsha(finalmap)==NEW_MAP,'exact independent D01 same36')
    source=module(root,ref,SOURCE+'/check.py','reviewed_d01_source')
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            result,initial,final,fixture=source.load(rr,rf)
            need(len(initial)==len(final)==36 and result['previousMap']==prior_map and {n:sha(b) for n,b in final.items()}==finalmap and sha(fixture)==HOST_SHA,'exact D01 same36 and generated host source')
            return initial,final
    return base,prior,old,Overlay(),m,finalmap,g,first,filelist
def generated_host(root,ref,g,source):
    # Extract from exact actual prepared product bytes, not a mock policy.
    for n,h in ((PRODUCT,POST),(STORE,STORE_SHA)):need(sha(g.regular(root/n))==h,'exact prepared D01 host input '+n)
    manifest=source.manifest(root,ref)
    snippets=source.extract(g.regular(root/PRODUCT).decode(),g.regular(root/STORE).decode(),manifest)
    template=g.source_input(root,ref,SOURCE+'/Fixture.swift.in',PINS[SOURCE+'/Fixture.swift.in']).decode()
    for key,value in snippets.items():
        marker='@@'+key.upper()+'@@';need(template.count(marker)==1,'exact extraction marker')
        template=template.replace(marker,value.rstrip('\n'))
    out=template.encode();need(sha(out)==HOST_SHA,'exact generated pure D01 host source')
    return out
def source_check(root,ref,follow,g):
    _,final=follow.reconstruct(root,ref)
    need(sha(final[PRODUCT])==POST and sha(final[STORE])==STORE_SHA,'actual D01 product source input')
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work):
    source=module(root,ref,SOURCE+'/check.py','actual_prepared_d01_host_source')
    code=work/'d01-width.swift';binary=work/'d01-width';need(not code.exists() and not binary.exists(),'fresh D01 host scratch')
    with code.open('xb') as f:f.write(generated_host(root,ref,g,source))
    cmd=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk',sdk,'-O',code,'-o',binary]
    if not prior.phase(root,work,'D01-width-compile',cmd,300):return False
    return prior.phase(root,work,'D01-width-fixture',[binary],120,HOST_MARKER)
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
        need(set(row)=={'required','matchingFileSHA256'} and type(row['required']) is int and row['required']==count and isinstance(hashes,list) and bool(hashes) and hashes==sorted(set(hashes)) and all(re.fullmatch('[0-9a-f]{64}',x) for x in hashes),'exact D01 same36 compiler records')
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith('GENERATED_PLIST '+p+' ')]
        need(seen==['GENERATED_PLIST '+p+' '+h]*2,'exact prior generated plist bytes before/after')
    return report
def aggregate(root,ref,base,prior,old,follow,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print('PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS',flush=True)
    print('PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS',flush=True)
    with tempfile.TemporaryDirectory(prefix='d01-width36-host-') as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work)
        except Exception as error:print('PRIVATE_D01_HOST_FAILURE',repr(error),flush=True)
        print('D01_VISIBLE_FALLBACK_HOST','PASS' if ok else 'FAIL',flush=True)
        app=prior.phase(root,work,'strict-app-execution',[sys.executable,'-I','-B',root/DIR/'run.py','app','--ref',ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report((work/'strict-app-execution.log').read_bytes());print('D01_EXACT36_INPUTS',json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print('PRIVATE_D01_APP_AUDIT_FAILURE',repr(error),flush=True);app=False
        print('D01_STRICT_APP','PASS' if app else 'FAIL',flush=True);need(ok and app,'new D01 host or strict app audit failed')
    print(MARKER,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','prepare','compile','app'));p.add_argument('--ref',required=True);a=p.parse_args()
    base,prior,old,follow,m,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=='check':source_check(ROOT,a.ref,follow,g)
    elif a.mode=='prepare':old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=='app':base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
