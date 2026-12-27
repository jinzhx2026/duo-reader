"""One new A06 precise brightness-step fixture + independent strict same36 compile."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd();DIR='ci/a06-precision-36-compile-draft';SOURCE='ci/a06-precision-step-draft'
OLD='ci/combined36-purge-filelist-draft/run.py'
ACTUAL='78e94919ff2500b96f36e271248faf99b0763621';ACTUAL_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
ACTUAL_WORKFLOW='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';ACTUAL_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
SOURCE_FREEZE='b086349f3e96e3dce4c37b755276005bcc203709';SOURCE_TREE='57f4bf4343c9619867e2bb10cc1c93218286a6dd'
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='f30753ca175c671a3f477bc0df8dc176b9b10e2b588b23a67c6388130a4a5ec8'
PRODUCT='DuoReader/LampSettings.swift'
PRE='5da9baea3de96b7fffbec278d5d47ddeabfba6224f9ac9b2503ddd3e0e84d0ce';POST='e5198ef70aea4133968a1df469faf0996f57fcf2eeffc541795c4222bfc24136'
HELPER_SHA='e5765185c41516a98ead13382635a52100e3a8ea304c462ccaf2519e9d8069a6'
HOST_SHA='3b469806dab648e5838fd005f1215c12eadeb3413038274de14fd315b61950be'
MARKER='A06_BRIGHTNESS_PRECISION_36_STRICT_COMPILE_ONLY OK';HOST_MARKER='A06_PAPER_BRIGHTNESS_PRECISION_HOST_OK'
CHECK='A06_BRIGHTNESS_PRECISION_36_SOURCE_REGRESSIONS OK';PREP='A06_BRIGHTNESS_PRECISION_36_SOURCE_ONLY_OK'
PINS={
 OLD:'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75',
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 SOURCE+'/Fixture.swift.in':'c58bd9dc159ffe78e9f7cd75d794de9d093484cbd113317542d1cdf1aa3f5ec3',
 SOURCE+'/README.md':'463e94f7c4663f39956bfe5e909a5826625596066ee14c1a9cbba5bea89592b6',
 SOURCE+'/check.py':'d686507b9f759d4bc1712608d1803fd49c7f408695f4188e446eba5fbc65e9ea',
 SOURCE+'/manifest.json':'b4863e5d5f0e54054f214fbf38cc081feeed0180dbf46c45c8818a56adb6672f',
 SOURCE+'/precision.patch':'09c11dc798a5d10302ceb7cd3dc9fca65a46ee5fc513b14932fe8bc57a5879dd',
 SOURCE+'/test_check.py':'bd5bb4f817a25b4d0e9e3577562044d75ad76546e7dc939aed12e9b8be1f4481',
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
    base=module(root,ref,OLD,'actual_prior_combined36_A06_precision')
    _,_,_,prior,old,previous,m,prior_map,g,first,filelist=base.load(root,ref)
    for commit,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE)):
        g.git(root,'merge-base','--is-ancestor',commit,ref);need(g.git(root,'show','-s','--format=%T',commit).decode().strip()==tree,'exact source freeze')
    need(sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,'actual previous strict workflow')
    for n,h in PINS.items():
        g.source_input(root,ref,n,h);need(sha(g.blob(root,SOURCE_FREEZE,n))==h,'exact frozen support '+n)
    need(g.git(root,'ls-tree','-r',ref,'--',SOURCE)==g.git(root,'ls-tree','-r',SOURCE_FREEZE,'--',SOURCE),'exact candidate folder')
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[PRODUCT]==PRE,'actual prior cue-cleared 36')
    finalmap={**prior_map,PRODUCT:POST};need(len(finalmap)==36 and mapsha(finalmap)==NEW_MAP,'exact independent A06 precision same36')
    source=module(root,ref,SOURCE+'/check.py','reviewed_a06_precision_source')
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            result,initial,final,fixture=source.load(rr,rf)
            need(len(initial)==len(final)==36 and result['oldMap']==prior_map and result['newMap']==finalmap and result['helperSHA']==HELPER_SHA and {n:sha(b) for n,b in final.items()}==finalmap and sha(fixture)==HOST_SHA,'exact A06 precision same36 and generated host source')
            return initial,final
    return base,prior,old,Overlay(),m,finalmap,g,first,filelist
def generated_host(root,ref,g):
    # Independently bind the extracted Swift bytes to the actual prepared
    # product source and the pinned sole fixture, not a replacement policy.
    before=g.regular(root/PRODUCT);need(sha(before)==POST,'exact prepared A06 precision host source')
    text=before.decode('utf8','strict');prefix='private enum PaperBrightnessPrecision {';suffix='struct ReaderServiceDesk: View {'
    need(text.count(prefix)==text.count(suffix)==1 and text.index(prefix)<text.index(suffix),'exact helper boundaries')
    helper=text[text.index(prefix):text.index(suffix)]
    need(sha(helper.encode())==HELPER_SHA,'exact actual prepared brightness helper')
    template=g.source_input(root,ref,SOURCE+'/Fixture.swift.in',PINS[SOURCE+'/Fixture.swift.in']).decode('utf8','strict')
    need(template.count('@@HELPER@@')==1,'exact helper slot')
    data=template.replace('@@HELPER@@',helper.rstrip()).encode()
    need(sha(data)==HOST_SHA,'exact generated A06 pure precision host')
    return data
def source_check(root,ref,follow,g):
    _,final=follow.reconstruct(root,ref)
    need(len(final)==36 and sha(final[PRODUCT])==POST,'actual A06 precision product source')
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work):
    code=work/'a06-precision.swift';binary=work/'a06-precision';need(not code.exists() and not binary.exists(),'fresh A06 host scratch')
    with code.open('xb') as f:f.write(generated_host(root,ref,g))
    cmd=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk',sdk,'-O',code,'-o',binary]
    if not prior.phase(root,work,'A06-precision-compile',cmd,300):return False
    return prior.phase(root,work,'A06-precision-fixture',[binary],120,HOST_MARKER)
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
        need(set(row)=={'required','matchingFileSHA256'} and type(row['required']) is int and row['required']==count and isinstance(hashes,list) and bool(hashes) and hashes==sorted(set(hashes)) and all(re.fullmatch('[0-9a-f]{64}',x) for x in hashes),'exact A06 precision same36 compiler records')
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith('GENERATED_PLIST '+p+' ')]
        need(seen==['GENERATED_PLIST '+p+' '+h]*2,'exact prior generated plist bytes before/after')
    return report
def aggregate(root,ref,base,prior,old,follow,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print('PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS',flush=True)
    print('PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS',flush=True)
    with tempfile.TemporaryDirectory(prefix='a06-precision36-host-') as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work)
        except Exception as error:print('PRIVATE_A06_PRECISION_HOST_FAILURE',repr(error),flush=True)
        print('A06_PRECISION_HOST','PASS' if ok else 'FAIL',flush=True)
        app=prior.phase(root,work,'strict-app-execution',[sys.executable,'-I','-B',root/DIR/'run.py','app','--ref',ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report((work/'strict-app-execution.log').read_bytes());print('A06_PRECISION_EXACT36_INPUTS',json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print('PRIVATE_A06_PRECISION_APP_AUDIT_FAILURE',repr(error),flush=True);app=False
        print('A06_PRECISION_STRICT_APP','PASS' if app else 'FAIL',flush=True);need(ok and app,'new A06 precision host or strict app audit failed')
    print(MARKER,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','prepare','compile','app'));p.add_argument('--ref',required=True);a=p.parse_args()
    base,prior,old,follow,m,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=='check':source_check(ROOT,a.ref,follow,g)
    elif a.mode=='prepare':old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=='app':base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
