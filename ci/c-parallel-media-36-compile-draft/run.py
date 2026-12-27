"""One new C parallel recorded-media policy fixture + independent strict same36 compile."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd();DIR='ci/c-parallel-media-36-compile-draft';SOURCE='ci/c-parallel-media-draft'
OLD='ci/combined36-purge-filelist-draft/run.py'
ACTUAL='78e94919ff2500b96f36e271248faf99b0763621';ACTUAL_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
ACTUAL_WORKFLOW='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';ACTUAL_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
SOURCE_FREEZE='a3bf8f829c2edda2188b4dcc9be638b06fb7a265';SOURCE_TREE='4c323661b21cadf09998e5fa5ac7817d2c0b028d'
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='b97368ca8f51d6534dc6a5f0ed883678e5b1bc4200e9056db887867d27b3c15e'
PRODUCT='DuoReader/ParallelReading.swift'
PRE='265d8da43fb25f5109faec6b59367850bc9ca6946dcb08804bc495017622cec5';POST='4339e3a8f694630ae874eb69855206fed5f9eeb30aa01ce93ed4e2e8a96cf477'
STORE='DuoReader/ListeningIntent.swift';STORE_SHA='3631bc8cbf8dd88b14a99d3d00a6d928ab78a1ed5371c67ea6a34904e5a1027e'
HOST_SHA='af6365d403caf937b059bf4027f6728e35a56bc4379992922ff81643f2c48e0a'
MARKER='C_PARALLEL_MEDIA_36_STRICT_COMPILE_ONLY OK';HOST_MARKER='PARALLEL_MEDIA_ADMISSION_HOST_OK'
CHECK='C_PARALLEL_MEDIA_36_SOURCE_REGRESSIONS OK';PREP='C_PARALLEL_MEDIA_36_SOURCE_ONLY_OK'
PINS={
 OLD:'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75',
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 **{SOURCE+'/'+n:h for n,h in {'ParallelMediaCheck.swift.in': '65219b9a24009cd0bc8a9f80fa2eaf2ad604259af101d2a6f3d485818b4ac191', 'README.md': 'c9f5efbf4d166bf26cbe4591f128df7cc45c94e605185cd8be50dedd478ce351', 'check.py': 'a1ee7443a0154504c133463200ef92800d3d843383c58fdb4756085aad316385', 'manifest.json': 'ee27cd173ee20e0a91c41aafd1639a41770b087ea56ca5fc0479f0dedd48aab3', 'parallel-media-after36.patch': '3173b6d31173de46b82bf30b7ddd5f78f072e2b432c0d9cd06cbb1f79805ff9b', 'test_source.py': '2fb5de00a398801fd08d24d9601620b44c03fe7bb5be5ed4cda23c38eba58ab1'}.items()}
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
    base=module(root,ref,OLD,'actual_prior_combined36_C_PARALLEL')
    _,_,_,prior,old,previous,m,prior_map,g,first,filelist=base.load(root,ref)
    for commit,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE)):
        g.git(root,'merge-base','--is-ancestor',commit,ref);need(g.git(root,'show','-s','--format=%T',commit).decode().strip()==tree,'exact source freeze')
    need(sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,'actual previous strict workflow')
    for n,h in PINS.items():
        g.source_input(root,ref,n,h);need(sha(g.blob(root,SOURCE_FREEZE,n))==h,'exact frozen support '+n)
    need(g.git(root,'ls-tree','-r',ref,'--',SOURCE)==g.git(root,'ls-tree','-r',SOURCE_FREEZE,'--',SOURCE),'exact candidate folder')
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[PRODUCT]==PRE and prior_map[STORE]==STORE_SHA,'actual prior cue-cleared 36')
    finalmap={**prior_map,PRODUCT:POST};need(len(finalmap)==36 and mapsha(finalmap)==NEW_MAP,'exact independent C_PARALLEL same36')
    source=module(root,ref,SOURCE+'/check.py','reviewed_c_parallel_source')
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            result,initial,final,before,fixture=source.load(rr,rf)
            need(len(initial)==len(final)==36 and result['previousMap']==prior_map and {n:sha(b) for n,b in final.items()}==finalmap and sha(fixture)==HOST_SHA,'exact C_PARALLEL same36 and generated host source')
            return initial,final
    return base,prior,old,Overlay(),m,finalmap,g,first,filelist
def generated_host(root,ref,g,source):
    # Extract exact real prepared product policy, not recreated/mocked code.
    for n,h in ((PRODUCT,POST),(STORE,STORE_SHA)):need(sha(g.regular(root/n))==h,'exact prepared C_PARALLEL host input '+n)
    product=g.regular(root/PRODUCT);start=b'// PARALLEL_MEDIA_POLICY_BEGIN\n';end=b'// PARALLEL_MEDIA_POLICY_END'
    need(product.count(start)==product.count(end)==1,'exact policy extraction delimiters')
    policy=product.split(start,1)[1].split(end,1)[0]
    need(sha(policy)=='3683a701916f8973362effd6c7347e669bc1bb62287d957c33abf1a2e1140411','exact actual extracted new policy')
    template=g.source_input(root,ref,SOURCE+'/ParallelMediaCheck.swift.in',PINS[SOURCE+'/ParallelMediaCheck.swift.in'])
    need(template.count(b'@@PARALLEL_POLICY@@')==1,'exact new fixture placeholder')
    out=template.replace(b'@@PARALLEL_POLICY@@',policy.rstrip(b'\n'));need(sha(out)==HOST_SHA,'exact generated pure C_PARALLEL host source')
    return out
def source_check(root,ref,follow,g):
    _,final=follow.reconstruct(root,ref)
    need(sha(final[PRODUCT])==POST and sha(final[STORE])==STORE_SHA,'actual C_PARALLEL product source input')
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work):
    source=module(root,ref,SOURCE+'/check.py','actual_prepared_c_parallel_host_source')
    code=work/'c-parallel-media.swift';binary=work/'c-parallel-media';need(not code.exists() and not binary.exists(),'fresh C_PARALLEL host scratch')
    with code.open('xb') as f:f.write(generated_host(root,ref,g,source))
    cmd=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk',sdk,'-O',root/STORE,code,'-o',binary]
    if not prior.phase(root,work,'C-parallel-media-compile',cmd,300):return False
    return prior.phase(root,work,'C-parallel-media-fixture',[binary],120,HOST_MARKER)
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
        need(set(row)=={'required','matchingFileSHA256'} and type(row['required']) is int and row['required']==count and isinstance(hashes,list) and bool(hashes) and hashes==sorted(set(hashes)) and all(re.fullmatch('[0-9a-f]{64}',x) for x in hashes),'exact C_PARALLEL same36 compiler records')
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith('GENERATED_PLIST '+p+' ')]
        need(seen==['GENERATED_PLIST '+p+' '+h]*2,'exact prior generated plist bytes before/after')
    return report
def aggregate(root,ref,base,prior,old,follow,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print('PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS',flush=True)
    print('PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS',flush=True)
    with tempfile.TemporaryDirectory(prefix='c-parallel-media36-host-') as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work)
        except Exception as error:print('PRIVATE_C_PARALLEL_HOST_FAILURE',repr(error),flush=True)
        print('C_PARALLEL_MEDIA_HOST','PASS' if ok else 'FAIL',flush=True)
        app=prior.phase(root,work,'strict-app-execution',[sys.executable,'-I','-B',root/DIR/'run.py','app','--ref',ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report((work/'strict-app-execution.log').read_bytes());print('C_PARALLEL_EXACT36_INPUTS',json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print('PRIVATE_C_PARALLEL_APP_AUDIT_FAILURE',repr(error),flush=True);app=False
        print('C_PARALLEL_STRICT_APP','PASS' if app else 'FAIL',flush=True);need(ok and app,'new C_PARALLEL host or strict app audit failed')
    print(MARKER,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','prepare','compile','app'));p.add_argument('--ref',required=True);a=p.parse_args()
    base,prior,old,follow,m,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=='check':source_check(ROOT,a.ref,follow,g)
    elif a.mode=='prepare':old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=='app':base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
