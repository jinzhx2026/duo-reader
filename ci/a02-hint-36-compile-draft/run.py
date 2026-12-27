"""New single A02 first mounted hint preference fixture and exact 36-path strict compile, dormant."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/a02-hint-36-compile-draft"
SOURCE="ci/a02-first-hint-persistence-draft"
OLD="ci/combined36-purge-filelist-draft/run.py"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
ACTUAL_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
SOURCE_FREEZE="37f6f1cc5aa9b64b36d424a9ac968fb81e977ea4";SOURCE_TREE="b129a27b6e386da3472de7ca1e7ee1a78b8724b1"
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="cd3c8fb3484e096e80addd13103289b5bbcc73d54b1e420d736c4d55f809d5f7"
PRODUCT="DuoReader/PaperTools.swift"
PRE="c41520a086601fdf4e093d54c8b34255c8a84765ac4bb23a0135482bd3d5f9ed"
POST="eda15c4ff424950f7c1de4e32a7ba389d2ca416d7fafac31af51864be0be18a0"
EXTRACT="6810f31fae5b803b935a325c0cc8cb7c11178af35c0bda869f085b13a185b7d9"
MARKER="A02_HINT_36_STRICT_COMPILE_ONLY OK"
HOST_MARKER="A02_FIRST_HINT_ADMISSION_HOST_OK"
CHECK="A02_HINT_36_SOURCE_REGRESSIONS OK"
PREP="A02_HINT_36_SOURCE_ONLY_OK"
FIXTURE=SOURCE+"/PaperHintChecks.swift"
PINS={
 OLD:"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75",
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 SOURCE+"/README.md":"b0151cb87c00a9b84400247c16ded450de6d4f6eed81b1c594d7d9b70a62be48",
 FIXTURE:"f50408bd4b2f0f85868ab27d4ad58822e1b854e3a1a48b620504dd7b47dbef56",
 SOURCE+"/a02-first-hint-after36.patch":"975a819c816df3dd28e5392292b2057afbffea00d1ecb28af1edec6f3218c3bf",
 SOURCE+"/prepare.py":"94b40af1309eb368aab0360427870caf4b53b37d70475a73822cc612a739041e",
 SOURCE+"/test_source.py":"19f7f2b096a9f4bae3302976846d2879e2627c9a38c8af5da0ea7387a13668ac",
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
        need(sha(g.blob(root,SOURCE_FREEZE,p))==h,"frozen A02 support "+p)
    need(g.git(root,"ls-tree","-r",ref,"--",SOURCE)==g.git(root,"ls-tree","-r",SOURCE_FREEZE,"--",SOURCE),"exact A02 package tree")
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[PRODUCT]==PRE,"exact actual combined36 source")
    finalmap={**prior_map,PRODUCT:POST}
    need(len(finalmap)==36 and mapsha(finalmap)==NEW_MAP,"exact A02 same36 map")
    extractor=module(root,ref,SOURCE+"/prepare.py","a02_source_extract")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=previous.reconstruct(rr,rf)
            need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==prior_map,"actual prior 36 source")
            patch=g.source_input(rr,rf,SOURCE+"/a02-first-hint-after36.patch",PINS[SOURCE+"/a02-first-hint-after36.patch"])
            before=final[PRODUCT]
            with tempfile.TemporaryDirectory(prefix="a02-hint36-overlay-") as t:
                work=Path(t);tree=work/"tree";pf=work/"candidate.patch";pf.write_bytes(patch)
                f=tree/PRODUCT;f.parent.mkdir(parents=True);f.write_bytes(before);f.chmod(0o644)
                names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
                need(names=={PRODUCT},"exact one-path A02 delta")
                g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf))
                f.chmod(0o644);b=g.regular(f)
                need(sha(b)==POST and sha(extractor.extract_bytes(b))==EXTRACT,"exact A02 postimage/extract")
                need({str(x.relative_to(tree)) for x in tree.rglob("*") if x.is_file() or x.is_symlink()}==names,"exact patch output")
                g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf))
                need(g.regular(f)==before,"exact A02 reversal")
            final[PRODUCT]=b
            need(len(initial)==len(final)==36 and {n:sha(v) for n,v in final.items()}==finalmap,"exact all36")
            for n,h in extractor.SUPPORT.items():need(sha(final[n] if n in final else g.source_input(rr,rf,n,h))==h,"unchanged A02 support "+n)
            return initial,final
    return base,prior,old,Overlay(),finalmap,g,first,filelist,extractor
def source_check(root,ref,follow,g,extractor):
    _,final=follow.reconstruct(root,ref)
    need(sha(extractor.extract_bytes(final[PRODUCT]))==EXTRACT,"exact reconstructed production pure Swift")
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work,extractor):
    b=g.regular(root/PRODUCT)
    need(sha(b)==POST,"exact prepared A02 source")
    fixture=g.source_input(root,ref,FIXTURE,PINS[FIXTURE])
    need(sha(fixture)==PINS[FIXTURE],"exact A02 fixture")
    raw=extractor.extract_bytes(b)
    need(sha(raw)==EXTRACT,"exact real Swift source")
    extracted=work/"PaperHintAdmission.swift"
    with extracted.open("xb") as f:f.write(raw)
    need(sha(g.regular(extracted))==EXTRACT,"exact source extract")
    binary=work/"a02-first-hint"
    if not prior.phase(root,work,"A02-admission-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,"-parse-as-library",extracted,root/FIXTURE,"-o",binary],300):return False
    return prior.phase(root,work,"A02-admission-fixture",[binary],120,HOST_MARKER)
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
    for target,count in (("DuoReader",35),("DuoReaderUITests",1)):
        row=report[target];hashes=row.get("matchingFileSHA256")
        need(set(row)=={"required","matchingFileSHA256"} and type(row["required"]) is int and row["required"]==count and isinstance(hashes,list) and bool(hashes) and hashes==sorted(set(hashes)) and all(re.fullmatch("[0-9a-f]{64}",x) for x in hashes),"exact 36 compiled records")
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith("GENERATED_PLIST "+p+" ")]
        need(seen==["GENERATED_PLIST "+p+" "+h]*2,"exact prior generated plist bytes before/after")
    return report
def aggregate(root,ref,base,prior,old,follow,g,first,filelist,extractor):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS",flush=True)
    print("PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS",flush=True)
    with tempfile.TemporaryDirectory(prefix="a02-first-hint36-host-") as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work,extractor)
        except Exception as error:print("PRIVATE_A02_HOST_FAILURE",repr(error),flush=True)
        print("A02_HINT_HOST","PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:
                report=app_report((work/"strict-app-execution.log").read_bytes())
                print("A02_EXACT36_INPUTS",json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:
                print("PRIVATE_A02_APP_AUDIT_FAILURE",repr(error),flush=True);app=False
        print("A02_STRICT_APP","PASS" if app else "FAIL",flush=True)
        need(ok and app,"new A02 host or strict app audit failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    base,prior,old,follow,finalmap,g,first,filelist,extractor=load(ROOT,a.ref)
    if a.mode=="check":source_check(ROOT,a.ref,follow,g,extractor)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=="app":base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist,extractor)
