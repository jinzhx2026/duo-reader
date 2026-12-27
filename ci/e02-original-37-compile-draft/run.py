"""New single E02 curated exact original-quote fixture and independent strict37 compile, dormant."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/e02-original-37-compile-draft"
SOURCE="ci/e02-original-quote-draft"
OLD="ci/combined36-purge-filelist-draft/run.py"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
ACTUAL_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
SOURCE_FREEZE="a3bf8f829c2edda2188b4dcc9be638b06fb7a265";SOURCE_TREE="4c323661b21cadf09998e5fa5ac7817d2c0b028d"
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="fe7e29e92efea8f793deec685c36e249b142046b79abb6ac908558174dc092f9"
PRODUCT="DuoReader/KnowledgeMap.swift"
PRE="ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1"
POST="63bc12f70be4649f86ec75ce7b0afcf855792694ecac75b7e8ef34a4a986a757"
MARKER="E02_CURATED_ORIGINAL_QUOTE_37_STRICT_COMPILE_ONLY OK"
HOST_MARKER="E02_CURATED_EXACT_ORIGINAL_QUOTE_HOST_OK"
CHECK="E02_CURATED_ORIGINAL_QUOTE_37_SOURCE_REGRESSIONS OK"
PREP="E02_CURATED_ORIGINAL_QUOTE_37_SOURCE_ONLY_OK"
PINS={
 OLD:"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75",
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 SOURCE+"/OriginalQuoteTests.swift":"4269b0634ed960fab9c17c375fab7391be4539787f0b050cebaf535172d26715",
 SOURCE+"/README.md":"a645a96f82d7bd548e8b2266d5c2774ef4ec1c88a9c6ad80c8d20cfe20f7cd09",
 SOURCE+"/check.py":"fb8cca404cbc7623af35a794832e5d0790bfab519745c4cf7f0f31603e66ef29",
 SOURCE+"/exact-quote.patch":"ec7b8a4138c57de5ef83f987415f6038a29c4d293342ec2ac9de2afa23a3d0c9",
 SOURCE+"/manifest.json":"f697455309095826e0abdbf5f3d5c5870df6eca86dc9d2a913fdc35e7d38baba",
 SOURCE+"/test_source.py":"6d62604f8e7d08423f5501755c36c22ce2d9b3c3bdba4dedd3cb195c31339c45",
 "DuoReader/LibraryTexts.swift":"051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8",
}
HOST_INPUTS={
 "DuoReader/LibraryTexts.swift":"051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8",
 "DuoReader/ReadingRecord.swift":"fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6",
 "DuoReader/ReadingWindow.swift":"a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff",
 PRODUCT:POST,
}
PLISTS={"Config/Reader.plist":"eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4",
 "Config/Share.plist":"d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2"}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def module(root,ref,path,name):
    file=root/path;raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+path],timeout=30)
    need(file.is_file() and not file.is_symlink() and file.stat().st_nlink==1 and sha(file.read_bytes())==sha(raw)==PINS[path],"exact module "+path)
    s=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def load(root,ref):
    base=module(root,ref,OLD,"actual_prior_combined36")
    _,_,_,prior,old,previous,_,prior_map,g,first,filelist=base.load(root,ref)
    for commit,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE)):
        g.git(root,"merge-base","--is-ancestor",commit,ref)
        need(g.git(root,"show","-s","--format=%T",commit).decode().strip()==tree,"exact frozen tree")
    need(sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,"actual prior workflow")
    for p,h in PINS.items():
        g.source_input(root,ref,p,h)
        need(sha(g.blob(root,SOURCE_FREEZE,p))==h,"frozen E02 original-quote support "+p)
    need(g.git(root,"ls-tree","-r",ref,"--",SOURCE)==g.git(root,"ls-tree","-r",SOURCE_FREEZE,"--",SOURCE),"exact E02 original-quote package tree")
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and PRODUCT not in prior_map,"exact actual combined36 source")
    finalmap={**prior_map,PRODUCT:POST}
    need(len(finalmap)==37 and mapsha(finalmap)==NEW_MAP,"exact independent E02 new37 map")
    source=module(root,ref,SOURCE+"/check.py","reviewed_e02_original_source")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            m,initial,final,fixture=source.load(rr,rf)
            need(m["oldMap"]==prior_map and m["newMap"]==finalmap and m["pre"]==PRE and m["post"]==POST and m["hostInputs"]==HOST_INPUTS,
                 "exact reviewed E02 original-quote source")
            need(len(initial)==len(final)==37 and {n:sha(b) for n,b in final.items()}==finalmap and sha(fixture)==PINS[SOURCE+"/OriginalQuoteTests.swift"],
                 "exact E02 overlay and fixture")
            return initial,final
    return base,prior,old,Overlay(),finalmap,g,first,filelist
def source_check(root,ref,follow,g):
    _,final=follow.reconstruct(root,ref)
    for n,h in HOST_INPUTS.items():
        b=final[n] if n in final else g.source_input(root,ref,n,h)
        need(sha(b)==h,"exact E02 prepared pure host source "+n)
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work):
    # Only this new pure curated exact original-quote fixture; no old fixtures, ZIP or network.
    for n,h in HOST_INPUTS.items():need(sha(g.regular(root/n))==h,"exact prepared E02 host input "+n)
    fixture=g.source_input(root,ref,SOURCE+"/OriginalQuoteTests.swift",PINS[SOURCE+"/OriginalQuoteTests.swift"])
    need(sha(fixture)==PINS[SOURCE+"/OriginalQuoteTests.swift"],"exact E02 fixture")
    binary=work/"e02-original";need(not binary.exists(),"fresh E02 precision host binary")
    if not prior.phase(root,work,"E02-original-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,"-parse-as-library",*[root/n for n in HOST_INPUTS],root/SOURCE/"OriginalQuoteTests.swift","-o",binary],300):return False
    return prior.phase(root,work,"E02-original-fixture",[binary],120,HOST_MARKER)
def unique_pairs(pairs):
    data={}
    for k,v in pairs:
        need(k not in data,"duplicate log JSON key");data[k]=v
    return data
def app_report(raw):
    lines=raw.decode("utf8","strict").splitlines()
    prefix="STRICT_SWIFT_FILELIST_EXACT_RECORDS OK "
    rows=[l[len(prefix):] for l in lines if l.startswith(prefix)]
    need(len(rows)==1,"exact compiler record marker")
    report=json.loads(rows[0],object_pairs_hook=unique_pairs)
    need(set(report)=={"DuoReader","DuoReaderUITests"},"exact compiled target records")
    for target,count in (("DuoReader",36),("DuoReaderUITests",1)):
        row=report[target];hashes=row.get("matchingFileSHA256")
        need(set(row)=={"required","matchingFileSHA256"} and type(row["required"]) is int and row["required"]==count and isinstance(hashes,list) and bool(hashes) and hashes==sorted(set(hashes)) and all(re.fullmatch("[0-9a-f]{64}",x) for x in hashes),"exact 37 compiled records")
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith("GENERATED_PLIST "+p+" ")]
        need(seen==["GENERATED_PLIST "+p+" "+h]*2,"exact prior generated plist bytes before/after")
    return report
def aggregate(root,ref,base,prior,old,follow,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS",flush=True)
    print("PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS",flush=True)
    with tempfile.TemporaryDirectory(prefix="e02-original37-host-") as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work)
        except Exception as error:print("PRIVATE_E02_ORIGINAL_HOST_FAILURE",repr(error),flush=True)
        print("E02_ORIGINAL_QUOTE_HOST","PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:
                report=app_report((work/"strict-app-execution.log").read_bytes())
                print("E02_ORIGINAL_EXACT37_INPUTS",json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:
                print("PRIVATE_E02_ORIGINAL_APP_AUDIT_FAILURE",repr(error),flush=True);app=False
        print("E02_ORIGINAL_STRICT_APP","PASS" if app else "FAIL",flush=True)
        need(ok and app,"new E02 original quote host or strict app audit failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    base,prior,old,follow,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=="check":source_check(ROOT,a.ref,follow,g)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=="app":base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
