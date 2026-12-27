"""Exact disjoint D01/E01/E04/E05 combined39; four new hosts and one strict app."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/combined39-d01-e01-e04-e05-compile-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
ACTUAL_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
OLD="ci/combined36-purge-filelist-draft/run.py"
D01="ci/d01-recent-36-compile-draft/run.py"
E01="ci/e01-imported-36-compile-draft/run.py"
E04="ci/e04-motion-38-compile-draft/run.py"
E05="ci/e05-scope-37-compile-draft/run.py"
PINS={
 OLD:"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75",
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 D01:"f3350a171818d6df475001c373117624d6e4c0cead0a3a7426395e229cf0cde2",
 E01:"ec1bb472191a0aa2381484336980e79facfb95a3ccdde99589327cd5d7514194",
 E04:"cc744f43b11d4c5506209e61da9c8a472c81057ac9a2034c8ea10df40401f7b4",
 E05:"153f111085573ed6de73221fa824138f91cd93b491edc7b74408fda41509a36e",
}
FREEZES={
 D01:("4684cd2a7122c6645ff08d50972e7b9168a79f4e","c04b3af57a4716087ab9f4cc39eca9bba4aea5cd"),
 E01:("4684cd2a7122c6645ff08d50972e7b9168a79f4e","c04b3af57a4716087ab9f4cc39eca9bba4aea5cd"),
 E04:("50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33","9a074e6d3187614e04182fbf417898f619e39bc9"),
 E05:("50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33","9a074e6d3187614e04182fbf417898f619e39bc9"),
}
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="8d5e82f8e8d502c9fc6a303e1135139400726e8dce8e87e08975e608794e48e2"
GROUPS={
 "D01":{"DuoReader/LibraryView.swift":"14dacd50bb13bbf0ef2ed7ce62cda5b0a670018a59fafa0cc0eadf7b290dbdf6"},
 "E01":{"DuoReader/PersonalShelf.swift":"cc95beb50d4a8920b8b46ad1a87b35c787f139db599c168a6a00ced71c70cbcc"},
 "E04":{"DuoReader/ReadingNote.swift":"1e09ad63c9bde7b28c5544e0ba9beb859ccfa22a2038226128bcefb034fb6727",
        "DuoReader/Constellation.swift":"51921aba203258d55654a348e300331ed36e49f8d420c8e41b42e86b45e00c77"},
 "E05":{"DuoReader/StarAtlas.swift":"38ff6913bd7ec426f08ddcc44e60503b9ff0f214c110b4e61446cf2927634f0a",
        "DuoReader/KnowledgeMap.swift":"a367928a70caa9e784328fa302755cb6ebece24db638b4b0ae6cb46af9dce9ed"},
}
PRE={
 "DuoReader/LibraryView.swift":"dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc",
 "DuoReader/PersonalShelf.swift":"088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059",
 "DuoReader/ReadingNote.swift":"bc8a7fe3eb4caa108e9a8f0dc2818859003b50e5828af8f2fec06bb8324a633a",
 "DuoReader/Constellation.swift":"82de31894d8485ed5a3233729e8e9b06df1595b25513901e26a24ff94ab06b71",
 "DuoReader/StarAtlas.swift":"a6f1fc07f7839655db301d9bcb3fb523e3c2f76070dfe9e5be7f07872c5276e9",
 "DuoReader/KnowledgeMap.swift":"ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1",
}
PLISTS={"Config/Reader.plist":"eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4",
 "Config/Share.plist":"d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2"}
MARKER="COMBINED39_D01_E01_E04_E05_NEW4_AND_STRICT_APP_OK"
CHECK="COMBINED39_D01_E01_E04_E05_SOURCE_REGRESSIONS_OK"
PREP="COMBINED39_D01_E01_E04_E05_SOURCE_ONLY_OK"
HOSTS=("D01","E01","E04","E05")
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def hashes(rows):return {n:sha(b) for n,b in rows.items()}
def module(root,ref,path,name):
    p=root/path;raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+path],timeout=30)
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(raw)==sha(p.read_bytes())==PINS[path],"exact independent runner "+path)
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def actual_source(root,ref,prior,g,n):
    return prior[n] if n in prior else g.blob(root,ref,n,True)
def prove_delta(prior_initial,prior,initial,variant,wanted):
    changes={n:sha(b) for n,b in variant.items() if prior.get(n)!=b}
    need(changes==wanted,"independent exact changed paths")
    need(set(prior)<=set(variant) and set(initial)==set(variant),"independent exact source scope")
    need(all(initial[n]==h for n,h in prior_initial.items()),"unchanged prior initial map")
    for n in set(initial)-set(prior_initial):need(initial[n]==PRE[n],"exact added source initial")
    return {n:variant[n] for n in wanted}
def pure_e04(raw,e04):
    text=raw.decode("utf8","strict")
    m=re.search(r'(?m)^enum StudyMotionPolicy \{\n    static func suppress\(systemReduced: Bool, quiet: Bool\) -> Bool \{\n        systemReduced \|\| quiet\n    \}\n\}\n',text)
    need(m is not None and text.count("enum StudyMotionPolicy")==1 and sha(m.group().encode())==e04.EXTRACTS["Policy.swift"],"exact E04 actual policy")
    return m.group().encode()
def prove_compatibility(root,ref,merged,g,d01,e01extract,e04,e04source,e05):
    for n,h in {d01.STORE:d01.STORE_SHA,**e01extract.SUPPORT,**e04source.SUPPORT,**e05.HOST_INPUTS}.items():
        data=merged[n] if n in merged else g.source_input(root,ref,n,h)
        need(sha(data)==h,"exact merged host support "+n)
    pure_e04(merged[e04.NOTE],e04)
    need(sha(merged[e04.SKY])==e04.POST[e04.SKY],"exact E04 constellation postimage")
def load(root,ref):
    base=module(root,ref,OLD,"combined_independent_prior36")
    _,_,_,prior,old,previous,_,prior_map,g,first,filelist=base.load(root,ref)
    need(g.git(root,"show","-s","--format=%T",ACTUAL).decode().strip()==ACTUAL_TREE and sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,"actual previous workflow")
    g.git(root,"merge-base","--is-ancestor",ACTUAL,ref)
    for p,(commit,tree) in FREEZES.items():
        g.git(root,"merge-base","--is-ancestor",commit,ref)
        need(g.git(root,"show","-s","--format=%T",commit).decode().strip()==tree and sha(g.blob(root,commit,p))==PINS[p],"exact independent source freeze")
    for p,h in PINS.items():g.source_input(root,ref,p,h)
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP,"exact actually compiled36 source")
    d01=module(root,ref,D01,"combined_independent_d01");e01=module(root,ref,E01,"combined_independent_e01")
    e04=module(root,ref,E04,"combined_independent_e04");e05=module(root,ref,E05,"combined_independent_e05")
    _,_,_,d01follow,_,d01map,_,_,_=d01.load(root,ref)
    _,_,_,e01follow,e01map,_,_,_,e01extract=e01.load(root,ref)
    _,_,_,e04follow,e04map,_,_,_,e04source=e04.load(root,ref)
    _,_,_,e05follow,e05map,_,_,_=e05.load(root,ref)
    union={}
    for name,delta in GROUPS.items():
        need(not set(union)&set(delta),"overlapping independent delta "+name)
        union.update(delta)
    need(len(union)==6 and set(union)==set(PRE),"exact six disjoint paths")
    for n,h in PRE.items():
        need(prior_map[n]==h if n in prior_map else sha(g.blob(root,ref,n))==h,"exact independent preimage "+n)
    finalmap={**prior_map,**union}
    need(len(finalmap)==39 and mapsha(finalmap)==NEW_MAP and len([n for n in finalmap if n.startswith("DuoReader/")])==38,"exact combined39 map")
    for name,independent in (("D01",d01map),("E01",e01map),("E04",e04map),("E05",e05map)):
        need(independent=={**prior_map,**GROUPS[name]},"exact independent prior map "+name)
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,actual=previous.reconstruct(rr,rf)
            need(len(initial)==len(actual)==36 and hashes(actual)==prior_map,"actual previous 36 source")
            start=dict(initial);merged=dict(actual)
            for name,variant in (("D01",d01follow),("E01",e01follow),("E04",e04follow),("E05",e05follow)):
                ii,ff=variant.reconstruct(rr,rf)
                merged.update(prove_delta(initial,actual,ii,ff,GROUPS[name]))
                for n,h in ii.items():
                    if n not in start:start[n]=h
            need(len(start)==len(merged)==39 and hashes(merged)==finalmap,"all exact 39 postimages")
            need(not any(n.startswith("DuoReaderUITests/") and n not in actual for n in merged),"no new diagnostic UI source")
            prove_compatibility(rr,rf,merged,g,d01,e01extract,e04,e04source,e05)
            return start,merged
    return base,prior,old,Overlay(),finalmap,g,first,filelist,d01,e01,e01extract,e04,e05
def source_check(root,ref,follow,g,d01,e01,e01extract,e04,e05):
    initial,final=follow.reconstruct(root,ref)
    class Cached:
        def reconstruct(self,rr,rf):return initial,final
    cached=Cached()
    d01.source_check(root,ref,cached,g)
    e01.source_check(root,ref,cached,g,e01extract)
    e04.source_check(root,ref,cached,g)
    e05.source_check(root,ref,cached,g)
    print(CHECK,flush=True)
def host_e04(root,ref,prior,g,sdk,work,e04):
    # Standalone E04 extraction intentionally demands exact38 scope; instead
    # independently verify both prepared postimages under the combined39 gate.
    for n,h in e04.POST.items():need(sha(g.regular(root/n))==h,"exact prepared E04 postimage "+n)
    out=work/"extract";out.mkdir(mode=0o700)
    with (out/"Policy.swift").open("xb") as f:f.write(pure_e04(g.regular(root/e04.NOTE),e04))
    with (out/"StudyMotionChecks.swift").open("xb") as f:f.write(g.source_input(root,ref,e04.SOURCE+"/StudyMotionChecks.swift",e04.EXTRACTS["StudyMotionChecks.swift"]))
    e04.verify_extract(out)
    binary=work/"study-motion"
    if not prior.phase(root,work,"E04-motion-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,out/"Policy.swift",out/"StudyMotionChecks.swift","-o",binary],120):return False
    return prior.phase(root,work,"E04-motion-fixture",[binary],60,e04.HOST_MARKER)
def unique_pairs(pairs):
    data={}
    for k,v in pairs:need(k not in data,"duplicate log JSON key");data[k]=v
    return data
def app_report(raw):
    lines=raw.decode("utf8","strict").splitlines();prefix="STRICT_SWIFT_FILELIST_EXACT_RECORDS OK "
    rows=[l[len(prefix):] for l in lines if l.startswith(prefix)];need(len(rows)==1,"exact compiler record marker")
    report=json.loads(rows[0],object_pairs_hook=unique_pairs);need(set(report)=={"DuoReader","DuoReaderUITests"},"exact target records")
    for target,count in (("DuoReader",38),("DuoReaderUITests",1)):
        row=report[target];items=row.get("matchingFileSHA256")
        need(set(row)=={"required","matchingFileSHA256"} and type(row["required"]) is int and row["required"]==count and isinstance(items,list) and items and items==sorted(set(items)) and all(re.fullmatch("[0-9a-f]{64}",v) for v in items),"exact 39 compiler inputs")
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith("GENERATED_PLIST "+p+" ")];need(seen==["GENERATED_PLIST "+p+" "+h]*2,"exact prior generated plist bytes")
    return report
def aggregate(root,ref,prior,old,follow,g,first,d01,e01,e01extract,e04,e05):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS",flush=True)
    print("PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS",flush=True)
    with tempfile.TemporaryDirectory(prefix="combined39-hosts-") as t:
        work=Path(t)
        actions={"D01":lambda w:d01.host(root,ref,prior,g,sdk,w),
                 "E01":lambda w:e01.host(root,ref,prior,g,sdk,w,e01extract),
                 "E04":lambda w:host_e04(root,ref,prior,g,sdk,w,e04),
                 "E05":lambda w:e05.host(root,ref,prior,g,sdk,w)}
        need(tuple(actions)==HOSTS,"exact new4 host groups");results={}
        for name,action in actions.items():
            path=work/name;path.mkdir()
            try:ok=bool(action(path))
            except Exception as error:print("PRIVATE_COMBINED39_D01_E01_E04_E05_HOST_FAILURE",name,repr(error),flush=True);ok=False
            results[name]=ok;print("COMBINED39_D01_E01_E04_E05_NEW_HOST",name,"PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report((work/"strict-app-execution.log").read_bytes());print("COMBINED39_D01_E01_E04_E05_EXACT_INPUTS",json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print("PRIVATE_COMBINED39_D01_E01_E04_E05_APP_FAILURE",repr(error),flush=True);app=False
        print("COMBINED39_D01_E01_E04_E05_STRICT_APP","PASS" if app else "FAIL",flush=True)
        need(set(results)==set(HOSTS) and all(results.values()) and app,"new4 host or strict app failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    base,prior,old,follow,finalmap,g,first,filelist,d01,e01,e01extract,e04,e05=load(ROOT,a.ref)
    if a.mode=="check":source_check(ROOT,a.ref,follow,g,d01,e01,e01extract,e04,e05)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=="app":base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,prior,old,follow,g,first,d01,e01,e01extract,e04,e05)
