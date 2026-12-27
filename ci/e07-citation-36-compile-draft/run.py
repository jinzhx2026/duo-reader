"""One new E07 literal citation Character boundary fixture + strict same36 compile."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd();DIR='ci/e07-citation-36-compile-draft';SOURCE='ci/e07-citation-character-boundary-draft'
OLD='ci/combined36-purge-filelist-draft/run.py'
ACTUAL='78e94919ff2500b96f36e271248faf99b0763621';ACTUAL_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
ACTUAL_WORKFLOW='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';ACTUAL_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
SOURCE_FREEZE='ba91c8e6c51942f5189a986386eed3032e2b9bc3';SOURCE_TREE='8935bdecd3bbd841cc996997e10dff3c952991cb'
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='9a19258af5c49bd71a1dc05d6e4a1da2f5bc6f0e3b79a1afe043caccc0a25e7e'
PRODUCT='DuoReader/LocalInsightRequest.swift'
PRE='3edca6c801edd1fc136851c8bc84672f039e01864bd285bf4642b2132a114212';POST='d334319511cfcbd2875f6319af81f719210dbe6b9058a8b43e6577e0e5155bfa'
SUPPORT={'DuoReader/AtlasCard.swift':'9c4bd43f801ef2334327060da8a38797f26e57c176c597f23bcefc0ad70fc737','DuoReader/AtlasTopicCheck.swift':'1bbd911e25520b68e2eeb5b11fd6515fccf06b6130897030baca7fa3247feb9d','DuoReader/StarAtlas.swift':'a6f1fc07f7839655db301d9bcb3fb523e3c2f76070dfe9e5be7f07872c5276e9','DuoReader/LampSettings.swift':'5da9baea3de96b7fffbec278d5d47ddeabfba6224f9ac9b2503ddd3e0e84d0ce'}
HOST_SHA='f2bb527a27adcecc989cb816cb34f8468029af009b420c9f09bfa21f10fec77a'
MARKER='E07_CITATION_BOUNDARY_36_STRICT_COMPILE_ONLY OK';HOST_MARKER='E07_CITATION_CHARACTER_BOUNDARY_HOST_OK'
CHECK='E07_CITATION_BOUNDARY_36_SOURCE_REGRESSIONS OK';PREP='E07_CITATION_BOUNDARY_36_SOURCE_ONLY_OK'
PINS={
 OLD:'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75',
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 SOURCE+'/CitationCharacterBoundaryTests.swift':'f2bb527a27adcecc989cb816cb34f8468029af009b420c9f09bfa21f10fec77a',
 SOURCE+'/README.md':'44e61e9cca74948f146730b4f8b49a47d7b2eca21af9550d3c0bbb606b43e627',
 SOURCE+'/check.py':'95f036f774b6627fa52fca4e7437eb23c44b62506b13a44fcf2f5f06996e086e',
 SOURCE+'/citation-character-boundary.patch':'c9b08e280cc00fd6afe8e768a0a87280e6eb46e8305690867b8b03657b73e166',
 SOURCE+'/manifest.json':'fbe01160cfe4b776018ef299207a0431a43d9a5e54aa0b8c5b95a1aea42dc1c0',
 SOURCE+'/test_source.py':'e3cf17e817f99d9b49b63ec43bd62c4435e266b1de3a142fa44b43c256626cd9',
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
    base=module(root,ref,OLD,'actual_prior_combined36_E07_citation')
    _,_,_,prior,old,previous,m,prior_map,g,first,filelist=base.load(root,ref)
    for commit,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE)):
        g.git(root,'merge-base','--is-ancestor',commit,ref);need(g.git(root,'show','-s','--format=%T',commit).decode().strip()==tree,'exact source freeze')
    need(sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,'actual previous strict workflow')
    for n,h in PINS.items():
        g.source_input(root,ref,n,h);need(sha(g.blob(root,SOURCE_FREEZE,n))==h,'exact frozen support '+n)
    need(g.git(root,'ls-tree','-r',ref,'--',SOURCE)==g.git(root,'ls-tree','-r',SOURCE_FREEZE,'--',SOURCE),'exact candidate folder')
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[PRODUCT]==PRE,'actual prior cue-cleared 36')
    finalmap={**prior_map,PRODUCT:POST};need(len(finalmap)==36 and mapsha(finalmap)==NEW_MAP,'exact independent E07 citation same36')
    source=module(root,ref,SOURCE+'/check.py','reviewed_e07_citation_source')
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            result,initial,final,fixture=source.load(rr,rf)
            need(len(initial)==len(final)==36 and result['oldMap']==prior_map and result['newMap']==finalmap and result['support']==SUPPORT and {n:sha(b) for n,b in final.items()}==finalmap and sha(fixture)==HOST_SHA,'exact E07 citation same36 and genuine host fixture')
            return initial,final
    return base,prior,old,Overlay(),m,finalmap,g,first,filelist
def verify_host_source(source):
    # Entire actual LocalInsightRequest is Foundation-only; all custom
    # consent/evidence/pair/ticket state types in the same source file.
    text=source.decode('utf8','strict')
    need(re.findall(r'(?m)^import ([A-Za-z0-9_]+)$',text)==['Foundation'],'exact self-contained Foundation-only model helper')
    need(all(x in text for x in ('enum LocalInsightConsent','struct LocalInsightEvidenceStamp: Hashable','struct LocalInsightPair: Hashable','struct LocalInsightRequestState')),
         'exact actual internal dependency declarations')
    need(not any(x in text for x in ('import FoundationModels','import SwiftUI','ReadingWindow','ReaderLayout','LanguageModelSession')),
         'no other product type or actual model dependency')
def source_check(root,ref,follow,g):
    _,final=follow.reconstruct(root,ref)
    need(len(final)==36 and sha(final[PRODUCT])==POST and all(sha(final[n])==h for n,h in SUPPORT.items()),'actual E07 citation-only product and unchanged consent/source support')
    verify_host_source(final[PRODUCT])
    need(sha(g.source_input(root,ref,SOURCE+'/CitationCharacterBoundaryTests.swift',HOST_SHA))==HOST_SHA,'exact new pure E07 fixture')
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work):
    # Whole actual pure LocalInsightRequest + sole new fixture. Never
    # FoundationModels/SwiftUI/ReaderLayout or another old pure fixture.
    source=g.regular(root/PRODUCT);need(sha(source)==POST,'exact prepared E07 citation helper');verify_host_source(source)
    fixture=g.source_input(root,ref,SOURCE+'/CitationCharacterBoundaryTests.swift',HOST_SHA)
    need(sha(fixture)==HOST_SHA,'exact E07 citation fixture')
    binary=work/'e07-citation';need(not binary.exists(),'fresh E07 host scratch')
    cmd=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk',sdk,'-parse-as-library',root/PRODUCT,root/SOURCE/'CitationCharacterBoundaryTests.swift','-o',binary]
    if not prior.phase(root,work,'E07-citation-compile',cmd,300):return False
    return prior.phase(root,work,'E07-citation-fixture',[binary],120,HOST_MARKER)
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
        need(set(row)=={'required','matchingFileSHA256'} and type(row['required']) is int and row['required']==count and isinstance(hashes,list) and bool(hashes) and hashes==sorted(set(hashes)) and all(re.fullmatch('[0-9a-f]{64}',x) for x in hashes),'exact E07 citation same36 compiler records')
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith('GENERATED_PLIST '+p+' ')]
        need(seen==['GENERATED_PLIST '+p+' '+h]*2,'exact prior generated plist bytes before/after')
    return report
def aggregate(root,ref,base,prior,old,follow,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print('PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS',flush=True)
    print('PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS',flush=True)
    with tempfile.TemporaryDirectory(prefix='e07-citation36-host-') as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work)
        except Exception as error:print('PRIVATE_E07_CITATION_HOST_FAILURE',repr(error),flush=True)
        print('E07_CITATION_HOST','PASS' if ok else 'FAIL',flush=True)
        app=prior.phase(root,work,'strict-app-execution',[sys.executable,'-I','-B',root/DIR/'run.py','app','--ref',ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report((work/'strict-app-execution.log').read_bytes());print('E07_CITATION_EXACT36_INPUTS',json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print('PRIVATE_E07_CITATION_APP_AUDIT_FAILURE',repr(error),flush=True);app=False
        print('E07_CITATION_STRICT_APP','PASS' if app else 'FAIL',flush=True);need(ok and app,'new E07 citation host or strict app audit failed')
    print(MARKER,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','prepare','compile','app'));p.add_argument('--ref',required=True);a=p.parse_args()
    base,prior,old,follow,m,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=='check':source_check(ROOT,a.ref,follow,g)
    elif a.mode=='prepare':old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=='app':base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
