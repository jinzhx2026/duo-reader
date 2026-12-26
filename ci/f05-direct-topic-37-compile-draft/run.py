"""One new F05 pure topic-source host fixture + independent strict37 compile."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd();DIR='ci/f05-direct-topic-37-compile-draft';SOURCE='ci/f05-direct-topic-source-draft'
OLD='ci/combined36-purge-filelist-draft/run.py'
ACTUAL='78e94919ff2500b96f36e271248faf99b0763621';ACTUAL_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
ACTUAL_WORKFLOW='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';ACTUAL_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
SOURCE_FREEZE='078d29d84bf12ff9511c70002a9b97445f40bdc9';SOURCE_TREE='5b63ef15bb3cc5f2c0db96dd075bf59ef0534551'
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='36b4a8f5f15e465eff279bf420ea02630d92cfe7317e4b2cd9cfc8a871d62c98'
STAR='DuoReader/StarAtlas.swift';HELPER='DuoReader/AtlasTopicSourceRoute.swift'
PRE='a6f1fc07f7839655db301d9bcb3fb523e3c2f76070dfe9e5be7f07872c5276e9';POST='e7f4fae283bd52f65e291021346b2b1c99f0822a6817c61b901b28fb8f9bf9e0';HELPER_SHA='e112b90e40396883738dd8a840056617ee68ead42f8d3ef8f79473b40bd6cca2'
MARKER='F05_DIRECT_TOPIC_37_STRICT_COMPILE_ONLY OK';HOST_MARKER='F05_DIRECT_TOPIC_SOURCE_ROUTE_OK'
CHECK='F05_DIRECT_TOPIC_37_SOURCE_REGRESSIONS OK';PREP='F05_DIRECT_TOPIC_37_SOURCE_ONLY_OK'
PINS={
 OLD:'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75',
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 SOURCE+'/README.md':'ffd246ae7a218783e0e754e98db2435be0f7c1281fc7f884f35853ac4a78cd0f',
 SOURCE+'/TopicSourceRouteTests.swift':'489c3bc80034396525ba16bf5c4ab9d7e4a3303aa7fd2a9ac13c51bc0425f4e0',
 SOURCE+'/AtlasTopicSourceRoute.swift':HELPER_SHA,
 SOURCE+'/topic-source.patch':'06871978866bfd5febf61b69d2b33ccb52814d33e19f50ef088e3672566ab8ba',
 SOURCE+'/prepare.py':'43762b0d7ff3fc78b16c986cfdd53b640369f9d795639ffc30f8afcff1115114',
 SOURCE+'/test_candidate.py':'bc365618abb79adca1a9d3f5e8d84e803d086d3e975b7da1c923518ab590cd21'}
HOST_SOURCES={
 'DuoReader/KnowledgeMap.swift':'ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1',
 'DuoReader/LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8',
 'DuoReader/ReadingRecord.swift':'fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6',
 'DuoReader/ReadingWindow.swift':'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff',
 'DuoReader/ReaderLayout.swift':'66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06',
 HELPER:HELPER_SHA,
 SOURCE+'/TopicSourceRouteTests.swift':PINS[SOURCE+'/TopicSourceRouteTests.swift']}
UNCHANGED_VALIDATOR='DuoReader/AtlasTopicCheck.swift';VALIDATOR_SHA='1bbd911e25520b68e2eeb5b11fd6515fccf06b6130897030baca7fa3247feb9d'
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
    base=module(root,ref,OLD,'actual_prior_combined36_F05')
    _,_,_,prior,old,previous,m,prior_map,g,first,filelist=base.load(root,ref)
    for commit,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE)):
        g.git(root,'merge-base','--is-ancestor',commit,ref);need(g.git(root,'show','-s','--format=%T',commit).decode().strip()==tree,'exact source freeze')
    need(sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,'actual previous strict workflow')
    for n,h in PINS.items():
        g.source_input(root,ref,n,h);need(sha(g.blob(root,SOURCE_FREEZE,n))==h,'exact frozen support '+n)
    need(g.git(root,'ls-tree','-r',ref,'--',SOURCE)==g.git(root,'ls-tree','-r',SOURCE_FREEZE,'--',SOURCE),'exact candidate folder')
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[STAR]==PRE and prior_map[UNCHANGED_VALIDATOR]==VALIDATOR_SHA and prior_map['DuoReader/LibraryView.swift']=='dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc','actual prior cue-cleared 36')
    finalmap={**prior_map,STAR:POST,HELPER:HELPER_SHA};need(len(finalmap)==37 and mapsha(finalmap)==NEW_MAP,'exact independent F05 37')
    source=module(root,ref,SOURCE+'/prepare.py','reviewed_f05_source')
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=previous.reconstruct(rr,rf)
            need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==prior_map and HELPER not in final and g.blob(rr,rf,HELPER,True) is None,'exact 36 predecessor/new helper absent')
            before=final[STAR];patch=g.source_input(rr,rf,SOURCE+'/topic-source.patch',PINS[SOURCE+'/topic-source.patch'])
            after=source.transform(before,patch);need(sha(after)==POST,'exact F05 StarAtlas patch')
            # Prior A08 comparison and subsequent code up to new chooser insertion remain byte exact.
            need(before.split(b'    private func pairedSources(',1)[1].split(b'private struct TopicDirectory:',1)[0]==after.split(b'    private func pairedSources(',1)[1].split(b'// Only book identity',1)[0],'unchanged actual A08 comparison')
            helper=g.source_input(rr,rf,SOURCE+'/AtlasTopicSourceRoute.swift',HELPER_SHA)
            initial[HELPER]=None;final[STAR]=after;final[HELPER]=helper
            need(len(initial)==len(final)==37 and {n:sha(b) for n,b in final.items()}==finalmap,'all exact F05 37 source paths')
            return initial,final
    return base,prior,old,Overlay(),m,finalmap,g,first,filelist
def source_check(root,ref,follow,g):
    _,final=follow.reconstruct(root,ref)
    for n,h in {**HOST_SOURCES,UNCHANGED_VALIDATOR:VALIDATOR_SHA}.items():
        raw=final[n] if n in final else g.source_input(root,ref,n,h)
        need(sha(raw)==h,'actual F05 host/source input '+n)
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work):
    # Actual new host fixture only; no dependency fetch, no old15 execution.
    for n,h in HOST_SOURCES.items():need(sha(g.regular(root/n))==h,'exact prepared F05 host input '+n)
    binary=work/'topic-source-route'
    cmd=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk',sdk,*[root/n for n in sorted(HOST_SOURCES)],'-o',binary]
    if not prior.phase(root,work,'F05-topic-source-compile',cmd,300):return False
    return prior.phase(root,work,'F05-topic-source-fixture',[binary],120,HOST_MARKER)
def unique_pairs(pairs):
    data={}
    for k,v in pairs:need(k not in data,'duplicate log JSON key');data[k]=v
    return data
def app_report(raw):
    lines=raw.decode('utf8','strict').splitlines();prefix='STRICT_SWIFT_FILELIST_EXACT_RECORDS OK ';rows=[l[len(prefix):] for l in lines if l.startswith(prefix)]
    need(len(rows)==1,'exact compiler record marker');report=json.loads(rows[0],object_pairs_hook=unique_pairs)
    need(set(report)=={'DuoReader','DuoReaderUITests'},'exact compiled target records')
    for target,count in (('DuoReader',36),('DuoReaderUITests',1)):
        row=report[target];hashes=row.get('matchingFileSHA256')
        need(set(row)=={'required','matchingFileSHA256'} and type(row['required']) is int and row['required']==count and isinstance(hashes,list) and bool(hashes) and hashes==sorted(set(hashes)) and all(re.fullmatch('[0-9a-f]{64}',x) for x in hashes),'exact F05 37 compiler records')
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith('GENERATED_PLIST '+p+' ')]
        need(seen==['GENERATED_PLIST '+p+' '+h]*2,'exact prior generated plist bytes before/after')
    return report
def aggregate(root,ref,base,prior,old,follow,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print('PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS',flush=True)
    print('PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS',flush=True)
    with tempfile.TemporaryDirectory(prefix='f05-topic37-host-') as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work)
        except Exception as error:print('PRIVATE_F05_HOST_FAILURE',repr(error),flush=True)
        print('F05_TOPIC_SOURCE_HOST','PASS' if ok else 'FAIL',flush=True)
        app=prior.phase(root,work,'strict-app-execution',[sys.executable,'-I','-B',root/DIR/'run.py','app','--ref',ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report((work/'strict-app-execution.log').read_bytes());print('F05_EXACT37_INPUTS',json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print('PRIVATE_F05_APP_AUDIT_FAILURE',repr(error),flush=True);app=False
        print('F05_STRICT_APP','PASS' if app else 'FAIL',flush=True);need(ok and app,'new F05 host or strict app audit failed')
    print(MARKER,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','prepare','compile','app'));p.add_argument('--ref',required=True);a=p.parse_args()
    base,prior,old,follow,m,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=='check':source_check(ROOT,a.ref,follow,g)
    elif a.mode=='prepare':old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=='app':base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
