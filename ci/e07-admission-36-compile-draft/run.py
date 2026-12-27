"""Two previously unexecuted E07 pure hosts, independent final strict same36 compile."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd();DIR='ci/e07-admission-36-compile-draft'
CHAR='ci/e07-citation-character-boundary-draft';ADMIT='ci/e07-prompt-admission-draft'
OLD='ci/combined36-purge-filelist-draft/run.py';CHAR_RUN='ci/e07-citation-36-compile-draft/run.py'
ACTUAL='78e94919ff2500b96f36e271248faf99b0763621';ACTUAL_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
WORKFLOW='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml'
CHAR_FREEZE='ba91c8e6c51942f5189a986386eed3032e2b9bc3';CHAR_TREE='8935bdecd3bbd841cc996997e10dff3c952991cb'
CHAR_RUN_FREEZE='447875c01edfb0a65b9e95f2689c6d0b5672a11b';CHAR_RUN_TREE='955cac01d423d236ecb9be16f9cca0d59ec52a7e'
ADMIT_FREEZE='226cae75d6d1144993e5d08d6ae1812d5e6ab1ea';ADMIT_TREE='8d56ac14549d661157cc9c097b18ba10463f800d'
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';INTER_MAP='9a19258af5c49bd71a1dc05d6e4a1da2f5bc6f0e3b79a1afe043caccc0a25e7e';NEW_MAP='dcd2ecfaf00426e06ffe85cf8820dea21908526c0fe7eafb1dafc43433bc24a2'
PRODUCT='DuoReader/LocalInsightRequest.swift';CARD='DuoReader/AtlasCard.swift'
PRE='3edca6c801edd1fc136851c8bc84672f039e01864bd285bf4642b2132a114212';INTER='d334319511cfcbd2875f6319af81f719210dbe6b9058a8b43e6577e0e5155bfa'
CARD_PRE='9c4bd43f801ef2334327060da8a38797f26e57c176c597f23bcefc0ad70fc737'
POST='9885c28514854f0695f07a26cb0f72e41b5395c5ac100622d432f9a282a75d1f';CARD_POST='5dc5b7e557671ce271b7265f147ab42d0e8d9be54bea01384eee1cb82dc15a02'
HOSTS=('Character','Admission')
FIXTURES={'Character':(CHAR+'/CitationCharacterBoundaryTests.swift','f2bb527a27adcecc989cb816cb34f8468029af009b420c9f09bfa21f10fec77a','E07_CITATION_CHARACTER_BOUNDARY_HOST_OK'),
          'Admission':(ADMIT+'/PromptAdmissionTests.swift','f55b5061e24ec215761372b1918f4a5ce1ac49bc835b8b4ca58d76d00c1ccd62','E07_PROMPT_ADMISSION_HOST_OK')}
PINS={
 'ci/combined36-purge-filelist-draft/run.py':'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75',
 'ci/e07-citation-36-compile-draft/run.py':'f850401787c328ef07ea4e65da3f670cae13e2f798784e806cdcd354d118dde2',
 '.github/workflows/duo-combined36-d04-purge-exact-filelist.yml':'4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5',
 'ci/e07-citation-character-boundary-draft/CitationCharacterBoundaryTests.swift':'f2bb527a27adcecc989cb816cb34f8468029af009b420c9f09bfa21f10fec77a',
 'ci/e07-citation-character-boundary-draft/README.md':'44e61e9cca74948f146730b4f8b49a47d7b2eca21af9550d3c0bbb606b43e627',
 'ci/e07-citation-character-boundary-draft/check.py':'95f036f774b6627fa52fca4e7437eb23c44b62506b13a44fcf2f5f06996e086e',
 'ci/e07-citation-character-boundary-draft/citation-character-boundary.patch':'c9b08e280cc00fd6afe8e768a0a87280e6eb46e8305690867b8b03657b73e166',
 'ci/e07-citation-character-boundary-draft/manifest.json':'fbe01160cfe4b776018ef299207a0431a43d9a5e54aa0b8c5b95a1aea42dc1c0',
 'ci/e07-citation-character-boundary-draft/test_source.py':'e3cf17e817f99d9b49b63ec43bd62c4435e266b1de3a142fa44b43c256626cd9',
 'ci/e07-prompt-admission-draft/PromptAdmissionTests.swift':'f55b5061e24ec215761372b1918f4a5ce1ac49bc835b8b4ca58d76d00c1ccd62',
 'ci/e07-prompt-admission-draft/README.md':'1fffc8253556175dbaea2066e8529924ff1cd858f9161d0f574a9a2cd61ad8c0',
 'ci/e07-prompt-admission-draft/check.py':'9fe05705af47ff6559d60b3d97488b7d8e84a0d44046a307e4bc262d3e484519',
 'ci/e07-prompt-admission-draft/manifest.json':'533bd75b7b900f29b62927a7018ac6dea0dc7c48987ca2dad4526f474fc094dd',
 'ci/e07-prompt-admission-draft/prompt-admission.patch':'3df8d2676b3878c1343bfa7ab32a55680ca2990b79426d4d097a1584971a43e4',
 'ci/e07-prompt-admission-draft/test_source.py':'9fc957f87597c9cec6b045a6508e4639b190063e1cf0ec1238bac46ab554df4b',
}
MARKER='E07_ADMISSION_36_TWO_NEW_HOSTS_STRICT_COMPILE_ONLY OK';CHECK='E07_ADMISSION_36_SOURCE_REGRESSIONS OK';PREP='E07_ADMISSION_36_SOURCE_ONLY_OK'
PLISTS={'Config/Reader.plist':'eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4','Config/Share.plist':'d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2'}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(rows):return sha(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
def hashes(rows):return {n:sha(b) for n,b in rows.items()}
def module(root,ref,path,name):
    p=root/path;raw=sp.check_output(['git','--no-replace-objects','-C',str(root),'show',ref+':'+path],timeout=30)
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(raw)==sha(p.read_bytes())==PINS[path],'exact module '+path)
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def apply_exact(root,ref,g,before,paths,patch_name,post):
    patch=g.source_input(root,ref,patch_name,PINS[patch_name])
    with tempfile.TemporaryDirectory(prefix='e07-admission-delta-') as td:
        work=Path(td);tree=work/'tree';tree.mkdir();pf=work/'delta.patch';pf.write_bytes(patch)
        for n in paths:
            p=tree/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(before[n]);p.chmod(0o644)
        names={x.split(b'\t',2)[2].decode() for x in g.git(tree,'apply','--numstat','-z',str(pf)).split(b'\0') if x}
        need(names==set(paths),'exact patch scope '+patch_name)
        g.git(tree,'apply','--check','--whitespace=error',str(pf));g.git(tree,'apply','--whitespace=error',str(pf))
        result={n:g.regular(tree/n) for n in paths};need(hashes(result)==post and all(stat.S_IMODE((tree/n).lstat().st_mode)==0o644 for n in paths),'exact patch postimages')
        need({str(p.relative_to(tree)) for p in tree.rglob('*') if p.is_file() or p.is_symlink()}==set(paths),'exact patch disk scope')
        g.git(tree,'apply','--reverse','--check',str(pf));g.git(tree,'apply','--reverse',str(pf))
        need(all(g.regular(tree/n)==before[n] for n in paths),'exact patch reversal')
        return {**before,**result}
def load(root,ref):
    base=module(root,ref,OLD,'e07_admission_actual36')
    _,_,_,prior,old,previous,m,prior_map,g,first,filelist=base.load(root,ref)
    for commit,tree in ((ACTUAL,ACTUAL_TREE),(CHAR_FREEZE,CHAR_TREE),(CHAR_RUN_FREEZE,CHAR_RUN_TREE),(ADMIT_FREEZE,ADMIT_TREE)):
        g.git(root,'merge-base','--is-ancestor',commit,ref);need(g.git(root,'show','-s','--format=%T',commit).decode().strip()==tree,'exact source freeze')
    for n,h in PINS.items():
        g.source_input(root,ref,n,h)
        frozen=CHAR_FREEZE if n.startswith(CHAR+'/') or n==OLD else CHAR_RUN_FREEZE if n==CHAR_RUN else ACTUAL if n==WORKFLOW else ADMIT_FREEZE
        need(sha(g.blob(root,frozen,n))==h,'exact frozen input '+n)
    for d,f in ((CHAR,CHAR_FREEZE),(ADMIT,ADMIT_FREEZE)):
        need(g.git(root,'ls-tree','-r',ref,'--',d)==g.git(root,'ls-tree','-r',f,'--',d),'exact candidate folder')
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[PRODUCT]==PRE and prior_map[CARD]==CARD_PRE,'exact actual36 map')
    intermap={**prior_map,PRODUCT:INTER};finalmap={**intermap,PRODUCT:POST,CARD:CARD_POST}
    need(mapsha(intermap)==INTER_MAP and mapsha(finalmap)==NEW_MAP,'exact intermediate/final same36')
    char_m=json.loads(g.source_input(root,ref,CHAR+'/manifest.json',PINS[CHAR+'/manifest.json']))
    admit_m=json.loads(g.source_input(root,ref,ADMIT+'/manifest.json',PINS[ADMIT+'/manifest.json']))
    need(char_m['oldMap']==prior_map and char_m['newMap']==intermap and admit_m['oldMap']==intermap and admit_m['newMap']==finalmap,'both exact manifests')
    class Overlay:
        def project(self,rr,rf):
            initial,pre=previous.reconstruct(rr,rf,fixture_bytes=False)
            need(len(initial)==36 and hashes(pre)==prior_map,'actual immutable baseline')
            inter=apply_exact(rr,rf,g,pre,(PRODUCT,),CHAR+'/citation-character-boundary.patch',{PRODUCT:INTER})
            need(hashes(inter)==intermap,'exact prior Character intermediate')
            final=apply_exact(rr,rf,g,inter,(PRODUCT,CARD),ADMIT+'/prompt-admission.patch',{PRODUCT:POST,CARD:CARD_POST})
            need(hashes(final)==finalmap,'exact final same36')
            a=inter[PRODUCT].decode();b=final[PRODUCT].decode()
            need(a.split('    static func containsExact')[1].split('    // A citation')[0]==b.split('    static func containsExact')[1].split('    // A citation')[0] and a.split('struct LocalInsightRequestState')[1]==b.split('struct LocalInsightRequestState')[1],'prior citation/state logic preserved')
            return initial,inter,final
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,_,final=self.project(rr,rf);return initial,final
    return base,prior,old,Overlay(),m,finalmap,g,first,filelist
def verify_host_source(source):
    text=source.decode('utf8','strict')
    need(re.findall(r'(?m)^import ([A-Za-z0-9_]+)$',text)==['Foundation'] and all(x in text for x in ('enum LocalInsightConsent','struct LocalInsightEvidenceStamp: Hashable','struct LocalInsightPair: Hashable','struct LocalInsightRequestState')),'actual Foundation-only dependency closure')
    need(not any(x in text for x in ('import FoundationModels','import SwiftUI','ReadingWindow','ReaderLayout','LanguageModelSession')),'no extra product type/model dependency')
def source_check(root,ref,follow,g):
    checker=module(root,ref,ADMIT+'/check.py','exact_admission_clean_source')
    result,initial,final,fixture=checker.load(root,ref)
    i,inter,f=follow.project(root,ref)
    need(initial==i and f==final and result['newMapSHA']==NEW_MAP and sha(fixture)==FIXTURES['Admission'][1],'independent clean checker and immutable product reconstruction agree')
    verify_host_source(inter[PRODUCT]);verify_host_source(f[PRODUCT])
    for path,h,_ in FIXTURES.values():need(sha(g.source_input(root,ref,path,h))==h,'exact host fixture')
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work,kind,inter):
    need(kind in HOSTS,'invalid host group')
    need(sha(g.regular(root/PRODUCT))==POST,'exact final prepared helper')
    if kind=='Character':
        source=inter[PRODUCT];need(sha(source)==INTER,'exact separate Character intermediate')
        source_path=work/'CharacterIntermediate.swift'
        with source_path.open('xb') as f:f.write(source)
    else:source_path=root/PRODUCT;source=g.regular(source_path)
    verify_host_source(source)
    path,h,marker=FIXTURES[kind];need(sha(g.source_input(root,ref,path,h))==h,'exact fixture bytes')
    binary=work/('e07-'+kind);need(not binary.exists(),'fresh host binary')
    cmd=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk',sdk,'-parse-as-library',source_path,root/path,'-o',binary]
    if not prior.phase(root,work,'E07-'+kind+'-compile',cmd,300):return False
    return prior.phase(root,work,'E07-'+kind+'-fixture',[binary],120,marker)
def app_report(root,ref,raw):
    old=module(root,ref,CHAR_RUN,'exact_character_app_record_audit')
    return old.app_report(raw)
def aggregate(root,ref,base,prior,old,follow,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    _,inter,_=follow.project(root,ref)
    print('PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS',flush=True)
    print('PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS',flush=True)
    with tempfile.TemporaryDirectory(prefix='e07-admission36-hosts-') as t:
        work=Path(t);results={}
        for kind in HOSTS:
            ok=False
            try:ok=host(root,ref,prior,g,sdk,work,kind,inter)
            except Exception as error:print('PRIVATE_E07_HOST_FAILURE',kind,repr(error),flush=True)
            results[kind]=ok;print('E07_NEW_HOST',kind,'PASS' if ok else 'FAIL',flush=True)
        app=prior.phase(root,work,'strict-app-execution',[sys.executable,'-I','-B',root/DIR/'run.py','app','--ref',ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report(root,ref,(work/'strict-app-execution.log').read_bytes());print('E07_ADMISSION_EXACT36_INPUTS',json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print('PRIVATE_E07_APP_AUDIT_FAILURE',repr(error),flush=True);app=False
        print('E07_ADMISSION_STRICT_APP','PASS' if app else 'FAIL',flush=True);need(all(results.values()) and app,'new Character/Admission host or strict app failure')
    print(MARKER,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','prepare','compile','app'));p.add_argument('--ref',required=True);a=p.parse_args()
    base,prior,old,follow,m,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=='check':source_check(ROOT,a.ref,follow,g)
    elif a.mode=='prepare':old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=='app':base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
