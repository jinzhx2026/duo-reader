"""One new A09 pure fixed trail caption fixture + independent strict same36 compile."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd();DIR='ci/a09-fixed-trail-36-compile-draft';SOURCE='ci/a09-fixed-trail-draft'
OLD='ci/combined36-purge-filelist-draft/run.py'
ACTUAL='78e94919ff2500b96f36e271248faf99b0763621';ACTUAL_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
ACTUAL_WORKFLOW='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';ACTUAL_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
SOURCE_FREEZE='a85cd87f08fc307311276a97049c892d3ae426cd';SOURCE_TREE='66dfea528dae67540a231495d8f22e92a5b7ced6'
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='f0340f46d62038fb208d3f0556199eb8ea74a1a8736984949820ccb091f75214'
PRODUCT='DuoReader/SpreadReader.swift'
PRE='14046b24fbcd0c716b7aa4d2153794264bc651f52a9d88bce7163b3f40c33cde';POST='5b29b8eea056e4f0fa2cb6a8b7473de66eb6ef347a53cf7f6ea55e9026421292'
SUPPORT={
 'DuoReader/ReadingRecord.swift':'fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6',
 'DuoReader/ReadingWindow.swift':'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff',
}
HOST_SHA='1419ecda6de9856b26e54f82a07574eae96c8a79a3925d43b12a05c9810ab553'
MARKER='A09_FIXED_TRAIL_36_STRICT_COMPILE_ONLY OK';HOST_MARKER='A09_FIXED_TRAIL_ACTUAL_CAPTION_OK'
CHECK='A09_FIXED_TRAIL_36_SOURCE_REGRESSIONS OK';PREP='A09_FIXED_TRAIL_36_SOURCE_ONLY_OK'
PINS={
 OLD:'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75',
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 SOURCE+'/Fixture.swift.in':'2a184ebead909bf6455af80c8acfd902aae9a18eb856522f93e877eb27fa8047',
 SOURCE+'/README.md':'967299688a07cd334c40a79ab43b86cf775127f266afe64db80e27a2afa5d9ac',
 SOURCE+'/check.py':'fa6f4375a86328761638d2ca7054d4f52cad9f3b620c2d22133ccfa9dd1f8ab6',
 SOURCE+'/fixed-trail-caption.patch':'3a75e936334db52cfb67bdbe6716e0cf59ac169c783912c1f70a8f701f6de393',
 SOURCE+'/manifest.json':'269e652f72bca1f49e5d05cbd962583173092c9a9042c8f9e06294b7cfbe52f6',
 SOURCE+'/test_check.py':'e80cbcc9bdc491535961162235bdf77f87d89e20ac9b20c7504a4c2a6968aa8e',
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
def manifest(root,ref,g):
    return json.loads(g.source_input(root,ref,SOURCE+'/manifest.json',PINS[SOURCE+'/manifest.json']))
def formal_inputs(root,ref,g,m):
    g.git(root,'merge-base','--is-ancestor',m['anchor'],ref)
    need(g.git(root,'show','-s','--format=%T',m['anchor']).decode().strip()==m['tree'],'exact A09 source anchor tree')
    need(not g.git(root,'diff','--name-only',m['formal'],ref,'--','DuoReader','Config','Share','DuoReaderUITests','project.yml'),'formal product path drift')
    # Reconstruct from immutable formal blobs, not already-prepared disk.
    # The old prepare/verify gates separately enforce exact disk scope.
    rows={PRODUCT:m['formalPreSHA'],**m['formalAudit']}
    result={}
    for n,h in rows.items():
        raw=g.blob(root,ref,n)
        need(sha(raw)==h and raw==g.blob(root,m['anchor'],n),'exact formal audit source '+n)
        result[n]=raw
    return result
def fixture(g,root,ref,source,m,post):
    caption=source.extract(post,m)
    template=g.source_input(root,ref,SOURCE+'/Fixture.swift.in',PINS[SOURCE+'/Fixture.swift.in']).decode()
    need(template.count('@@CAPTION@@')==1,'exact actual fixture insertion spot')
    out=template.replace('@@CAPTION@@',caption.rstrip('\n')).encode()
    need(sha(out)==HOST_SHA,'exact actual generated A09 pure source');return out
def load(root,ref):
    base=module(root,ref,OLD,'actual_prior_combined36_A09')
    _,_,_,prior,old,previous,m,prior_map,g,first,filelist=base.load(root,ref)
    for commit,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE)):
        g.git(root,'merge-base','--is-ancestor',commit,ref);need(g.git(root,'show','-s','--format=%T',commit).decode().strip()==tree,'exact frozen tree')
    need(sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,'actual previous strict workflow')
    for n,h in PINS.items():
        g.source_input(root,ref,n,h);need(sha(g.blob(root,SOURCE_FREEZE,n))==h,'exact frozen support '+n)
    need(g.git(root,'ls-tree','-r',ref,'--',SOURCE)==g.git(root,'ls-tree','-r',SOURCE_FREEZE,'--',SOURCE),'exact candidate folder')
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[PRODUCT]==PRE and all(prior_map[n]==h for n,h in SUPPORT.items()),'actual prior cue-cleared 36')
    finalmap={**prior_map,PRODUCT:POST};need(len(finalmap)==36 and mapsha(finalmap)==NEW_MAP,'exact independent A09 same36')
    source=module(root,ref,SOURCE+'/check.py','reviewed_a09_source')
    m=manifest(root,ref,g)
    need(m['version']=='A09-FIXED-TRAIL-36-1' and m['product']==PRODUCT and m['previousMap']==prior_map and m['newMap']==finalmap and m['previousMapSHA']==OLD_MAP and m['newMapSHA']==NEW_MAP and m['patchSHA']==PINS[SOURCE+'/fixed-trail-caption.patch'] and m['fixtureSHA']==PINS[SOURCE+'/Fixture.swift.in'] and m['priorRunnerSHA']==PINS[OLD],'exact A09 manifest')
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=previous.reconstruct(rr,rf)
            need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==prior_map,'exact actual previous source36')
            patch=g.source_input(rr,rf,SOURCE+'/fixed-trail-caption.patch',m['patchSHA'])
            before=final[PRODUCT];post=source.patch_image(before,patch,PRODUCT)
            caption=source.transform_check(before,post,m)
            final[PRODUCT]=post
            need({n:sha(b) for n,b in final.items()}==finalmap,'exact independent A09 same36 postimages')
            formal=formal_inputs(rr,rf,g,m);formalpost=source.patch_image(formal[PRODUCT],patch,PRODUCT)
            need(sha(formalpost)==m['formalPostSHA'] and source.transform_check(formal[PRODUCT],formalpost,m)==caption,'exact formal patch replay and reversal')
            need({n:sha(final[n]) for n in m['postAudit']}==m['postAudit'],'exact prior source support')
            source.audit(formal[PRODUCT],formal['DuoReader/ContinuousReader.swift'],formal['DuoReader/PersonalShelf.swift'],formal['DuoReader/ShelfView.swift'],formal['DuoReader/PDFVolume.swift'])
            source.audit(post,final['DuoReader/ContinuousReader.swift'],final['DuoReader/PersonalShelf.swift'],formal['DuoReader/ShelfView.swift'],formal['DuoReader/PDFVolume.swift'])
            fixture(g,rr,rf,source,m,post)
            return initial,final
    return base,prior,old,Overlay(),m,finalmap,g,first,filelist
def generated_host(root,ref,g,source):
    # Extract only from exact actual prepared SpreadReader bytes.
    post=g.regular(root/PRODUCT);need(sha(post)==POST,'exact prepared A09 host input '+PRODUCT)
    for n,h in SUPPORT.items():need(sha(g.regular(root/n))==h,'exact prepared A09 host input '+n)
    return fixture(g,root,ref,source,manifest(root,ref,g),post)
def source_check(root,ref,follow,g):
    initial,final=follow.reconstruct(root,ref)
    source=module(root,ref,SOURCE+'/check.py','actual_clean_a09_source')
    # Exact standalone A09 source gate checks the untouched formal disk.
    # It is deliberately not invoked on the prepared product checkout.
    m,aa,bb,probe=source.load(root,ref)
    need(aa==initial and bb==final and sha(probe)==HOST_SHA,'independent standalone A09 source proof')
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work):
    source=module(root,ref,SOURCE+'/check.py','actual_prepared_a09_host_source')
    code=work/'A09FixedTrailProbe.swift';binary=work/'a09-trail';need(not code.exists() and not binary.exists(),'fresh A09 host scratch')
    with code.open('xb') as f:f.write(generated_host(root,ref,g,source))
    inputs=[]
    for n,h in SUPPORT.items():
        dest=work/Path(n).name;raw=g.regular(root/n);need(sha(raw)==h,'exact A09 extracted support')
        with dest.open('xb') as f:f.write(raw)
        inputs.append(dest)
    need(sha(g.regular(code))==HOST_SHA,'exact A09 generated host source')
    cmd=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk',sdk,'-parse-as-library',*inputs,code,'-o',binary]
    if not prior.phase(root,work,'A09-trail-compile',cmd,300):return False
    return prior.phase(root,work,'A09-trail-fixture',[binary],120,HOST_MARKER)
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
        need(set(row)=={'required','matchingFileSHA256'} and type(row['required']) is int and row['required']==count and isinstance(hashes,list) and bool(hashes) and hashes==sorted(set(hashes)) and all(re.fullmatch('[0-9a-f]{64}',x) for x in hashes),'exact A09 same36 compiler records')
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith('GENERATED_PLIST '+p+' ')]
        need(seen==['GENERATED_PLIST '+p+' '+h]*2,'exact prior generated plist bytes before/after')
    return report
def aggregate(root,ref,base,prior,old,follow,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print('PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS',flush=True)
    print('PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS',flush=True)
    with tempfile.TemporaryDirectory(prefix='a09-trail36-host-') as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work)
        except Exception as error:print('PRIVATE_A09_HOST_FAILURE',repr(error),flush=True)
        print('A09_FIXED_TRAIL_HOST','PASS' if ok else 'FAIL',flush=True)
        app=prior.phase(root,work,'strict-app-execution',[sys.executable,'-I','-B',root/DIR/'run.py','app','--ref',ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report((work/'strict-app-execution.log').read_bytes());print('A09_EXACT36_INPUTS',json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print('PRIVATE_A09_APP_AUDIT_FAILURE',repr(error),flush=True);app=False
        print('A09_STRICT_APP','PASS' if app else 'FAIL',flush=True);need(ok and app,'new A09 host or strict app audit failed')
    print(MARKER,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','prepare','compile','app'));p.add_argument('--ref',required=True);a=p.parse_args()
    base,prior,old,follow,m,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=='check':source_check(ROOT,a.ref,follow,g)
    elif a.mode=='prepare':old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=='app':base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
