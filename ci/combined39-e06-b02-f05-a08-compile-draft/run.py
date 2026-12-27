"""Exact disjoint E06/B02/F05/A08 combined39; three new hosts and one strict app."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/combined39-e06-b02-f05-a08-compile-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
ACTUAL_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
OLD="ci/combined36-purge-filelist-draft/run.py"
E06="ci/e06-chapter-37-compile-draft/run.py"
B02="ci/b02-canopy-37-compile-draft/run.py"
F05="ci/f05-direct-topic-37-compile-draft/run.py"
A08="ci/a08-direct-entry-draft/prepare.py"
A08_PATCH="ci/a08-direct-entry-draft/direct-note-entry.patch"
A08_FIXTURE="ci/a08-direct-entry-draft/A08DirectEntryUITests.swift"
PINS={
 OLD:"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75",
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 E06:"baa3ff10ca47b8f828773287efc5c8559be0c5065e8f87fe7330fd387ba3024c",
 B02:"f499ae1d57b1bca2ab18693d4781c30481bcbd57655a0859c9a4f0370dfe6601",
 F05:"685941f7994769f142b897c9dd364c5668b01e0dbd84e63d0985d31001c082e8",
 A08:"9872e0a69e1e70b670c4dccea83acf32c21abc67dafe3e2de995fefe613307ff",
 A08_PATCH:"6540e9b017d5aed8d0ff698423548683477597e0b48af6a4574258276d84d205",
 A08_FIXTURE:"9e4538a83480c6b334466ff931c84a341aa265639428fb741775135b53766a63",
}
FREEZES={
 E06:("75afccbcf3c34518a845a7911b86097cb147c7d1","3c51ef6a57be20feabbcba241f3c4dc1b1589d6c"),
 B02:("3ad69e3740e5b8a511213b250d434ad4452cbe85","54d830f19e7c8b46cd4fd9cd2c3bcecace4b534f"),
 F05:("e8dfde6bf21f73a98031a93ffd0305e3948d333e","2c81bd0dd16f766dd4d657b9d32929017b3bf1a9"),
 A08:("078d29d84bf12ff9511c70002a9b97445f40bdc9","5b63ef15bb3cc5f2c0db96dd075bf59ef0534551"),
}
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="1afdd74549c79f2edd94e0afd8d3b87869a4a3e7de77fc9bb9b1790c93a54544"
GROUPS={
 "E06": {"DuoReader/PersonalShelf.swift":"07e4a1a14886eef10530fd3a55aa1d1faba287a242fdf038b7f57200bab4b2f8",
          "DuoReader/ChapterSnapshotProvenance.swift":"8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983"},
 "B02": {"DuoReader/LibraryThreshold.swift":"36c22612419ed867089b042d3ece7b4892f36d850487d67966f5ef4c848057fb"},
 "F05": {"DuoReader/StarAtlas.swift":"e7f4fae283bd52f65e291021346b2b1c99f0822a6817c61b901b28fb8f9bf9e0",
          "DuoReader/AtlasTopicSourceRoute.swift":"e112b90e40396883738dd8a840056617ee68ead42f8d3ef8f79473b40bd6cca2"},
 "A08": {"DuoReader/ReaderScreen.swift":"edb3a5fad3830855c2f16d9b8d5de132fba20ad0ea471f30ffdf8a81c0b38aa3"},
}
PRE={
 "DuoReader/PersonalShelf.swift":"088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059",
 "DuoReader/ChapterSnapshotProvenance.swift":None,
 "DuoReader/LibraryThreshold.swift":"35cc12bf53e408274ca85ea8effac6373e81863e6a317a6e6f9e377ba0dc962b",
 "DuoReader/StarAtlas.swift":"a6f1fc07f7839655db301d9bcb3fb523e3c2f76070dfe9e5be7f07872c5276e9",
 "DuoReader/AtlasTopicSourceRoute.swift":None,
 "DuoReader/ReaderScreen.swift":"0a15a1036836b55a3dc5cb0a2e9c6a5e1bd3817b12302615e7de412ae2174b91",
}
PLISTS={"Config/Reader.plist":"eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4",
 "Config/Share.plist":"d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2"}
MARKER="COMBINED39_E06_B02_F05_A08_NEW3_AND_STRICT_APP_OK"
CHECK="COMBINED39_E06_B02_F05_A08_SOURCE_REGRESSIONS_OK"
PREP="COMBINED39_E06_B02_F05_A08_SOURCE_ONLY_OK"
HOSTS=("E06","B02","F05")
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
def apply_a08(root,ref,prior,g,a08):
    need(a08.COMPILED==ACTUAL and a08.PRE==PRE["DuoReader/ReaderScreen.swift"] and a08.POST==GROUPS["A08"]["DuoReader/ReaderScreen.swift"],"exact A08 reviewed scope")
    need(a08.TEST_SHA==PINS[A08_FIXTURE] and a08.PATCH_SHA==PINS[A08_PATCH],"exact A08 independent UI source")
    # Verify standalone exact old36 support, including old StarAtlas. Its
    # standalone diagnostic prepare cannot be reused on the merged source.
    for n,h in a08.SUPPORT.items():
        raw=actual_source(root,ref,prior,g,n);need(raw is not None and sha(raw)==h,"A08 exact old36 support "+n)
    product=a08.PRODUCT;before=prior[product]
    patch=g.source_input(root,ref,A08_PATCH,PINS[A08_PATCH])
    g.source_input(root,ref,A08_FIXTURE,PINS[A08_FIXTURE])
    need(g.blob(root,ref,a08.DEST,True) is None and a08.DEST not in prior,"A08 diagnostic excluded from combined compile")
    with tempfile.TemporaryDirectory(prefix="combined39-a08-product-") as t:
        work=Path(t);tree=work/"tree";p=tree/product;p.parent.mkdir(parents=True);p.write_bytes(before);p.chmod(0o644)
        pf=work/"a08.patch";pf.write_bytes(patch)
        names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
        need(names=={product},"exact A08 product-only patch")
        g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf))
        after=g.regular(p);need(sha(after)==a08.POST and stat.S_IMODE(p.lstat().st_mode)==0o644,"exact A08 product postimage")
        g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf));need(g.regular(p)==before,"exact A08 reversal")
    only={**hashes(prior),product:sha(after)}
    need(mapsha(only)==a08.NEW_MAP,"exact independent A08 product map")
    return {product:after}
def prove_compatibility(root,ref,prior,merged,g,e06,b02,f05):
    star="DuoReader/StarAtlas.swift"
    before,after=prior[star],merged[star]
    # F05 adds a distinct source chooser; its actual comparison and
    # companion mode handling used by A08 remain byte identical. This is
    # source compatibility, NOT a merged native A08/UI assertion.
    needed=((b"    private func pairedSources(",b"private struct TopicDirectory:",b"// Only book identity"),
            (b"        .onChange(of: companion?.mode.wrappedValue)",b"        .statusBarHidden",b"        .statusBarHidden"))
    for start,old_end,new_end in needed:
        need(before.count(start)==after.count(start)==1 and old_end in before and new_end in after,"exact comparison anchors")
        need(before.split(start,1)[1].split(old_end,1)[0]==after.split(start,1)[1].split(new_end,1)[0],"F05 must preserve A08 comparison/companion body")
    for n,h in {**f05.HOST_SOURCES,f05.UNCHANGED_VALIDATOR:f05.VALIDATOR_SHA}.items():
        data=actual_source(root,ref,merged,g,n);need(data is not None and sha(data)==h,"exact F05 host/source support "+n)
    for n,h in e06.items():
        data=actual_source(root,ref,merged,g,n);need(data is not None and sha(data)==h,"exact E06 extracted host support "+n)
    need(sha(merged[b02.PRODUCT])==b02.POST,"exact B02 extracted host support")
def load(root,ref):
    base=module(root,ref,OLD,"combined39_prior36")
    _,_,_,prior,old,previous,_,prior_map,g,first,filelist=base.load(root,ref)
    need(g.git(root,"show","-s","--format=%T",ACTUAL).decode().strip()==ACTUAL_TREE and sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,"actual previous workflow")
    g.git(root,"merge-base","--is-ancestor",ACTUAL,ref);g.source_input(root,ref,ACTUAL_WORKFLOW,ACTUAL_SHA)
    for p,(commit,tree) in FREEZES.items():
        g.git(root,"merge-base","--is-ancestor",commit,ref)
        need(g.git(root,"show","-s","--format=%T",commit).decode().strip()==tree and sha(g.blob(root,commit,p))==PINS[p],"exact independent runner freeze")
    for p,h in PINS.items():g.source_input(root,ref,p,h)
    for p in (A08_PATCH,A08_FIXTURE):need(sha(g.blob(root,FREEZES[A08][0],p))==PINS[p],"exact A08 reviewed input")
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP,"exact actually compiled36 source")
    e06=module(root,ref,E06,"combined39_e06");b02=module(root,ref,B02,"combined39_b02");f05=module(root,ref,F05,"combined39_f05");a08=module(root,ref,A08,"combined39_a08")
    _,_,_,e06follow,e06m,e06map,_,_,_,e06extract=e06.load(root,ref)
    _,_,_,b02follow,b02map,_,_,_,b02extract=b02.load(root,ref)
    _,_,_,f05follow,_,f05map,_,_,_=f05.load(root,ref)
    union={};all_paths=set()
    for group,delta in GROUPS.items():
        need(not all_paths.intersection(delta),"overlapping independent product delta "+group)
        all_paths.update(delta);union.update(delta)
    need(len(all_paths)==6,"exact six disjoint paths")
    finalmap={**prior_map,**union}
    need(len(finalmap)==39 and mapsha(finalmap)==NEW_MAP and len([n for n in finalmap if n.startswith("DuoReader/")])==38,"exact combined39 map")
    for delta,expected in ((e06map,"E06"),(b02map,"B02"),(f05map,"F05")):
        need(delta=={**prior_map,**GROUPS[expected]},"exact independent prior map "+expected)
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,actual=previous.reconstruct(rr,rf)
            need(len(initial)==len(actual)==36 and hashes(actual)==prior_map,"actual previous 36 source")
            start=dict(initial);merged=dict(actual)
            for name,variant in (("E06",e06follow),("B02",b02follow),("F05",f05follow)):
                ii,ff=variant.reconstruct(rr,rf)
                delta=prove_delta(initial,actual,ii,ff,GROUPS[name])
                merged.update(delta)
                for n,h in ii.items():
                    if n not in start:start[n]=h
            merged.update(apply_a08(rr,rf,actual,g,a08))
            need(len(start)==len(merged)==39 and hashes(merged)==finalmap,"all exact 39 postimages")
            need(a08.DEST not in merged and not any(n.startswith("DuoReaderUITests/") and n not in actual for n in merged),"no new diagnostic UI source")
            prove_compatibility(rr,rf,actual,merged,g,e06extract.PINS,b02,f05)
            return start,merged
    return base,prior,old,Overlay(),finalmap,g,first,filelist,e06,e06m,e06extract,b02,b02extract,f05
def source_check(root,ref,follow,g,e06,e06m,e06extract,b02,b02extract,f05):
    initial,final=follow.reconstruct(root,ref)
    class Cached:
        def reconstruct(self,rr,rf):return initial,final
    cached=Cached()
    e06.source_check(root,ref,cached,e06m,g,e06extract)
    b02.source_check(root,ref,cached,b02extract)
    f05.source_check(root,ref,cached,g)
    print(CHECK,flush=True)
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
def aggregate(root,ref,prior,old,follow,g,first,e06,e06m,b02,f05):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS",flush=True)
    print("PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS",flush=True)
    with tempfile.TemporaryDirectory(prefix="combined39-hosts-") as t:
        work=Path(t)
        actions={"E06":lambda w:e06.host(root,ref,prior,g,e06m,sdk,w),
                 "B02":lambda w:b02.host(root,prior,sdk,w),
                 "F05":lambda w:f05.host(root,ref,prior,g,sdk,w)}
        need(tuple(actions)==HOSTS,"exact new3 host groups");results={}
        for name,action in actions.items():
            path=work/name;path.mkdir()
            try:ok=bool(action(path))
            except Exception as error:print("PRIVATE_COMBINED39_HOST_FAILURE",name,repr(error),flush=True);ok=False
            results[name]=ok;print("COMBINED39_NEW_HOST",name,"PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report((work/"strict-app-execution.log").read_bytes());print("COMBINED39_EXACT_INPUTS",json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print("PRIVATE_COMBINED39_APP_FAILURE",repr(error),flush=True);app=False
        print("COMBINED39_STRICT_APP","PASS" if app else "FAIL",flush=True)
        need(set(results)==set(HOSTS) and all(results.values()) and app,"new3 host or strict app failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    base,prior,old,follow,finalmap,g,first,filelist,e06,e06m,e06extract,b02,b02extract,f05=load(ROOT,a.ref)
    if a.mode=="check":source_check(ROOT,a.ref,follow,g,e06,e06m,e06extract,b02,b02extract,f05)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=="app":base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,prior,old,follow,g,first,e06,e06m,b02,f05)
