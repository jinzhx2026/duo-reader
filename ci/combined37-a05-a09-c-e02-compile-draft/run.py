"""Exact disjoint A05/A09/C parallel/E02 quote grouped37, source-only until actual compile."""
import argparse,hashlib,importlib.util,json,re,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/combined37-a05-a09-c-e02-compile-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
ACTUAL_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
FREEZE="072bda5992d480102ea73c7c31cc1d7041792131";FREEZE_TREE="70f8e27b873ece16d973ade623a5a1bc3dd3bc8c"
OLD="ci/combined36-purge-filelist-draft/run.py"
RUNNERS={
 "A05":"ci/a05-system-restore-36-compile-draft/run.py",
 "A09":"ci/a09-fixed-trail-36-compile-draft/run.py",
 "C-PARALLEL":"ci/c-parallel-media-36-compile-draft/run.py",
 "E02":"ci/e02-original-37-compile-draft/run.py",
}
PINS={
 OLD:"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75",
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 RUNNERS["A05"]:"5250b808b92ff8d1f2d51c014e3aca61a61a691ba9155610e04c6821878e495c",
 RUNNERS["A09"]:"b375bf83f7a684196f29bebc776388a36d657c24c51cba7e981b24aeaad25ed1",
 RUNNERS["C-PARALLEL"]:"cee7deeb95ffdb5a6b65a52d6a11cb910ce1b62c259095518acc09aef9f3ac73",
 RUNNERS["E02"]:"f99d924158a7f82eb5ef3f672403add5da43d6955fc82818ffa6c8f78f0985d8",
}
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="68bd283e77b108a645af3f1999307c82685f76625d74ab6616aef5e66034de11"
GROUPS={
 "A05":{"DuoReader/LibraryView.swift":"5940bdc08b181950835b5c8c9f95f95319c8eb51886606532358e6b2e4863e21"},
 "A09":{"DuoReader/SpreadReader.swift":"5b29b8eea056e4f0fa2cb6a8b7473de66eb6ef347a53cf7f6ea55e9026421292"},
 "C-PARALLEL":{"DuoReader/ParallelReading.swift":"4339e3a8f694630ae874eb69855206fed5f9eeb30aa01ce93ed4e2e8a96cf477"},
 "E02":{"DuoReader/KnowledgeMap.swift":"63bc12f70be4649f86ec75ce7b0afcf855792694ecac75b7e8ef34a4a986a757"},
}
PRE={
 "DuoReader/LibraryView.swift":"dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc",
 "DuoReader/SpreadReader.swift":"14046b24fbcd0c716b7aa4d2153794264bc651f52a9d88bce7163b3f40c33cde",
 "DuoReader/ParallelReading.swift":"265d8da43fb25f5109faec6b59367850bc9ca6946dcb08804bc495017622cec5",
 "DuoReader/KnowledgeMap.swift":"ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1",
}
HOSTS=("A05","A09","C-PARALLEL","E02")
LAYOUT="DuoReader/ReaderLayout.swift";LAYOUT_SHA="66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06"
WINDOW="DuoReader/ReadingWindow.swift";WINDOW_SHA="a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff"
RECORD="DuoReader/ReadingRecord.swift";RECORD_SHA="fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6"
LIBRARY_TEXTS="DuoReader/LibraryTexts.swift";LIBRARY_TEXTS_SHA="051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8"
LISTENING="DuoReader/ListeningIntent.swift";LISTENING_SHA="3631bc8cbf8dd88b14a99d3d00a6d928ab78a1ed5371c67ea6a34904e5a1027e"

PLISTS={"Config/Reader.plist":"eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4",
 "Config/Share.plist":"d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2"}
MARKER="COMBINED37_A05_A09_C_E02_NEW4_AND_STRICT_APP_OK"
CHECK="COMBINED37_A05_A09_C_E02_SOURCE_REGRESSIONS_OK"
PREPARE="COMBINED37_A05_A09_C_E02_SOURCE_ONLY_OK"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def hashes(rows):return {n:sha(b) for n,b in rows.items()}
def module(root,ref,path,name):
    p=root/path;raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+path],timeout=30)
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(raw)==sha(p.read_bytes())==PINS[path],"exact independent runner "+path)
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def actual_source(root,ref,rows,g,n):
    return rows[n] if n in rows else g.blob(root,ref,n)
def prove_delta(prior_initial,prior,initial,variant,wanted):
    changed={n:sha(b) for n,b in variant.items() if prior.get(n)!=b}
    need(changed==wanted,"independent actual exact changed path")
    need(set(prior)<=set(variant) and set(initial)==set(variant),"exact independent prior and delta scope")
    need(all(initial[n]==h for n,h in prior_initial.items()),"unchanged prior initial map")
    for n in set(initial)-set(prior_initial):
        need(initial[n]==PRE[n],"exact prior new tracked source preimage")
    return {n:variant[n] for n in wanted}
def exact_host_inputs(name,m):
    # The prior actual combined39 failure established a full-source
    # dependency: ReadingWindow references TurnPickup AND ReaderLayout.
    # Both are declared by the actual prepared ReaderLayout file.
    if name=="A05":
        need(m.LAYOUT==LAYOUT and m.LAYOUT_SHA==LAYOUT_SHA,"A05 existing complete layout source")
        return {LAYOUT:LAYOUT_SHA}
    if name=="A09":
        need(m.SUPPORT=={RECORD:RECORD_SHA,WINDOW:WINDOW_SHA},"A09 exact earlier incomplete full-source list")
        return {**m.SUPPORT,LAYOUT:LAYOUT_SHA}
    if name=="C-PARALLEL":
        need(m.STORE==LISTENING and m.STORE_SHA==LISTENING_SHA,"C existing complete listening source")
        return {LISTENING:LISTENING_SHA}
    need(name=="E02" and m.HOST_INPUTS=={LIBRARY_TEXTS:LIBRARY_TEXTS_SHA,RECORD:RECORD_SHA,WINDOW:WINDOW_SHA,m.PRODUCT:m.POST},"E02 exact earlier incomplete full-source list")
    return {**m.HOST_INPUTS,LAYOUT:LAYOUT_SHA}
def prove_full_source_dependencies(root,ref,merged,g,mods):
    for name in HOSTS:
        for n,h in exact_host_inputs(name,mods[name]).items():
            need(sha(actual_source(root,ref,merged,g,n))==h,"exact complete host input "+name+" "+n)
    window=actual_source(root,ref,merged,g,WINDOW);layout=actual_source(root,ref,merged,g,LAYOUT)
    # Bind the actual transitive symbols, rather than copying a mock type,
    # stripping the whole-file definitions, or reusing an earlier success.
    need(sha(window)==WINDOW_SHA and re.search(rb"\bTurnPickup\s*\(",window) and re.search(rb"\bReaderLayout\b",window),"actual full ReadingWindow dependencies")
    need(sha(layout)==LAYOUT_SHA and re.search(rb"(?m)^struct ReaderLayout\b",layout) and re.search(rb"(?m)^struct TurnPickup\b",layout),"actual full ReaderLayout definitions")
class HostAdapter:
    def __init__(self,name,mod):self.name=name;self.mod=mod
    def __getattr__(self,k):return getattr(self.mod,k)
    def host(self,root,ref,prior,g,sdk,work):
        name=self.name;m=self.mod
        complete=exact_host_inputs(name,m)
        for n,h in complete.items():need(sha(g.regular(root/n))==h,"exact prepared closure host input "+name+" "+n)
        if name in ("A05","C-PARALLEL"):
            # Original exact adapter is already closed over actual inputs.
            return m.host(root,ref,prior,g,sdk,work)
        if name=="A09":
            # Original A09 extraction and fixture stay byte-identical. The
            # only new compiler input is full actual ReaderLayout.swift.
            source=m.module(root,ref,m.SOURCE+"/check.py","actual_prepared_a09_grouped_closure")
            code=work/"A09FixedTrailProbe.swift";binary=work/"a09-trail"
            need(not code.exists() and not binary.exists(),"fresh A09 host scratch")
            with code.open("xb") as f:f.write(m.generated_host(root,ref,g,source))
            inputs=[]
            for n,h in complete.items():
                dest=work/Path(n).name;raw=g.regular(root/n)
                need(sha(raw)==h,"exact A09 extracted support")
                with dest.open("xb") as f:f.write(raw)
                inputs.append(dest)
            need(sha(g.regular(code))==m.HOST_SHA,"exact A09 generated host source")
            cmd=["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,"-parse-as-library",*inputs,code,"-o",binary]
            if not prior.phase(root,work,"A09-trail-compile",cmd,300):return False
            return prior.phase(root,work,"A09-trail-fixture",[binary],120,m.HOST_MARKER)
        # Original E02 host fixture and all prior input bytes unchanged;
        # append actual ReaderLayout to satisfy whole ReadingWindow.
        fixture=g.source_input(root,ref,m.SOURCE+"/OriginalQuoteTests.swift",m.PINS[m.SOURCE+"/OriginalQuoteTests.swift"])
        need(sha(fixture)==m.PINS[m.SOURCE+"/OriginalQuoteTests.swift"],"exact E02 fixture")
        binary=work/"e02-original";need(not binary.exists(),"fresh E02 precision host binary")
        cmd=["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,"-parse-as-library",*[root/n for n in complete],root/m.SOURCE/"OriginalQuoteTests.swift","-o",binary]
        if not prior.phase(root,work,"E02-original-compile",cmd,300):return False
        return prior.phase(root,work,"E02-original-fixture",[binary],120,m.HOST_MARKER)
def prove_compatibility(root,ref,prior,merged,mods,g):
    a05,a09,c,e02=(mods[k] for k in HOSTS)
    # Actual standalone support constraints remain literal, not an assertion
    # that a combined SwiftUI, audio or reading result has been observed.
    support={}
    for row in ({a05.LAYOUT:a05.LAYOUT_SHA,a05.SUPPORT:a05.SUPPORT_SHA},a09.SUPPORT,{c.STORE:c.STORE_SHA},e02.HOST_INPUTS):
        for n,h in row.items():
            need(n not in support or support[n]==h,"independent host support pin conflict "+n);support[n]=h
    need(set(support)&set(PRE)=={"DuoReader/KnowledgeMap.swift"},"no cross-feature host support changed")
    for n,h in support.items():need(sha(actual_source(root,ref,merged,g,n))==h,"exact grouped host support "+n)
    prove_full_source_dependencies(root,ref,merged,g,mods)
    am=a09.manifest(root,ref,g)
    for n,h in am["postAudit"].items():need(sha(actual_source(root,ref,merged,g,n))==h,"A09 untouched actual support "+n)
    cm=json.loads(g.source_input(root,ref,c.SOURCE+"/manifest.json",c.PINS[c.SOURCE+"/manifest.json"]))
    need(sha(merged["DuoReader/StudioPlayer.swift"])==cm["studioSHA"],"C unchanged compiled StudioPlayer")
    for n,h in PRE.items():
        need(sha(actual_source(root,ref,prior,g,n))==h,"exact independent source preimage "+n)
def load(root,ref):
    base=module(root,ref,OLD,"combined37_prior36")
    _,_,_,prior,old,previous,_,prior_map,g,first,filelist=base.load(root,ref)
    for commit,tree in ((ACTUAL,ACTUAL_TREE),(FREEZE,FREEZE_TREE)):
        g.git(root,"merge-base","--is-ancestor",commit,ref)
        need(g.git(root,"show","-s","--format=%T",commit).decode().strip()==tree,"exact actual/individual compiler freeze")
    need(sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,"prior actual compiler workflow")
    for p,h in PINS.items():
        g.source_input(root,ref,p,h)
        need(sha(g.blob(root,FREEZE,p))==h,"exact frozen grouped input "+p)
    for path in RUNNERS.values():
        pkg=str(Path(path).parent)
        need(g.git(root,"ls-tree","-r",ref,"--",pkg)==g.git(root,"ls-tree","-r",FREEZE,"--",pkg),"exact individual compiler package "+pkg)
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP,"exact actually compiled36")
    mods={k:HostAdapter(k,module(root,ref,p,"combined37_"+k.lower().replace("-","_"))) for k,p in RUNNERS.items()}
    a05,a09,c,e02=(mods[k] for k in HOSTS)
    _,_,_,a05follow,_,a05map,_,_,_=a05.load(root,ref)
    _,_,_,a09follow,_,a09map,_,_,_=a09.load(root,ref)
    _,_,_,cfollow,_,cmap,_,_,_=c.load(root,ref)
    _,_,_,e02follow,e02map,_,_,_=e02.load(root,ref)
    variants={"A05":a05follow,"A09":a09follow,"C-PARALLEL":cfollow,"E02":e02follow}
    deltas={};all_paths=set()
    for name,delta in GROUPS.items():
        need(not all_paths.intersection(delta),"overlapping independent product delta "+name)
        all_paths.update(delta);deltas.update(delta)
    need(len(all_paths)==4 and all_paths==set(PRE),"exact four disjoint changes")
    finalmap={**prior_map,**deltas}
    need(len(finalmap)==37 and mapsha(finalmap)==NEW_MAP and len([n for n in finalmap if n.startswith("DuoReader/")])==36,"exact distinct grouped37 map")
    for name,independent in zip(HOSTS,(a05map,a09map,cmap,e02map)):
        need(independent=={**prior_map,**GROUPS[name]},"exact standalone map "+name)
    class Overlay:
        def assemble(self,rr,rf):
            initial,actual=previous.reconstruct(rr,rf)
            need(len(initial)==len(actual)==36 and hashes(actual)==prior_map,"actual prior36 source")
            start=dict(initial);merged=dict(actual);isolated={}
            for name in HOSTS:
                ii,ff=variants[name].reconstruct(rr,rf)
                delta=prove_delta(initial,actual,ii,ff,GROUPS[name]);merged.update(delta)
                isolated[name]=(ii,ff)
                for n,h in ii.items():
                    if n not in start:start[n]=h
            need(len(start)==len(merged)==37 and hashes(merged)==finalmap,"all exact grouped37 postimages")
            need({n for n in merged if n.startswith("DuoReaderUITests/")}=={n for n in actual if n.startswith("DuoReaderUITests/")},"no new diagnostic UI source")
            prove_compatibility(rr,rf,actual,merged,mods,g)
            return start,merged,isolated
        def reconstruct(self,rr,rf,fixture_bytes=False):
            i,f,_=self.assemble(rr,rf);return i,f
    return base,prior,old,Overlay(),finalmap,g,first,filelist,mods
def source_check(root,ref,follow,g,mods):
    _,_,isolated=follow.assemble(root,ref)
    # A09 standalone source check validates its own exact map on clean disk,
    # rather than requiring its old standalone map to equal the grouped map.
    for name,(initial,final) in isolated.items():
        class Cached:
            def reconstruct(self,rr,rf):return initial,final
        mods[name].source_check(root,ref,Cached(),g)
    print(CHECK,flush=True)
def unique_pairs(pairs):
    data={}
    for k,v in pairs:need(k not in data,"duplicate log JSON key");data[k]=v
    return data
def app_report(raw):
    lines=raw.decode("utf8","strict").splitlines();prefix="STRICT_SWIFT_FILELIST_EXACT_RECORDS OK "
    rows=[l[len(prefix):] for l in lines if l.startswith(prefix)];need(len(rows)==1,"exact compiler record marker")
    report=json.loads(rows[0],object_pairs_hook=unique_pairs);need(set(report)=={"DuoReader","DuoReaderUITests"},"exact target records")
    for target,count in (("DuoReader",36),("DuoReaderUITests",1)):
        row=report[target];items=row.get("matchingFileSHA256")
        need(set(row)=={"required","matchingFileSHA256"} and type(row["required"]) is int and row["required"]==count and isinstance(items,list) and items and items==sorted(set(items)) and all(re.fullmatch("[0-9a-f]{64}",x) for x in items),"exact 37 compiler inputs")
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith("GENERATED_PLIST "+p+" ")];need(seen==["GENERATED_PLIST "+p+" "+h]*2,"exact prior generated plist bytes")
    return report
def aggregate(root,ref,prior,old,follow,g,first,mods):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS",flush=True)
    print("PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS",flush=True)
    need(tuple(mods)==HOSTS,"exact four new groups")
    with tempfile.TemporaryDirectory(prefix="combined37-new4-hosts-") as t:
        work=Path(t);results={}
        for name in HOSTS:
            path=work/name;path.mkdir()
            try:ok=bool(mods[name].host(root,ref,prior,g,sdk,path))
            except Exception as error:print("PRIVATE_COMBINED37_HOST_FAILURE",name,repr(error),flush=True);ok=False
            results[name]=ok;print("COMBINED37_NEW_HOST",name,"PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report((work/"strict-app-execution.log").read_bytes());print("COMBINED37_EXACT_INPUTS",json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print("PRIVATE_COMBINED37_APP_FAILURE",repr(error),flush=True);app=False
        print("COMBINED37_STRICT_APP","PASS" if app else "FAIL",flush=True)
        need(set(results)==set(HOSTS) and all(results.values()) and app,"new4 hosts or strict app failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    base,prior,old,follow,finalmap,g,first,filelist,mods=load(ROOT,a.ref)
    if a.mode=="check":source_check(ROOT,a.ref,follow,g,mods)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print(PREPARE,flush=True)
    elif a.mode=="app":base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,prior,old,follow,g,first,mods)
