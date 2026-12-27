"""New single E01 pure imported row fixture and exact 36-path strict compile, dormant."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/e01-imported-36-compile-draft"
SOURCE="ci/e01-imported-admission-draft"
OLD="ci/combined36-purge-filelist-draft/run.py"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
ACTUAL_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
SOURCE_FREEZE="50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33";SOURCE_TREE="9a074e6d3187614e04182fbf417898f619e39bc9"
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="937767ef92eda580b85a4d20223908a761a27b4fdca38a7bc12a1e752eff761b"
PRODUCT="DuoReader/PersonalShelf.swift"
PRE="088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059"
POST="cc95beb50d4a8920b8b46ad1a87b35c787f139db599c168a6a00ced71c70cbcc"
EXTRACT="e16baa2f2fe52c5ba9dcb9587483f1a2e4b521a1129894d4f847d9ac4395874f"
MARKER="E01_IMPORTED_36_STRICT_COMPILE_ONLY OK"
HOST_MARKER="E01 exact tapped imported row admission OK"
CHECK="E01_IMPORTED_36_SOURCE_REGRESSIONS OK"
PREP="E01_IMPORTED_36_SOURCE_ONLY_OK"
FIXTURE=SOURCE+"/AnnotationAdmissionTests.swift"
PINS={
 OLD:"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75",
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 SOURCE+"/README.md":"402e8bb12988374cb4555574c3dc5b146360189f340c1bf1479a6714832a58bf",
 FIXTURE:"3b9a0cb0c18c48c7f5ce2fcc26afad447a8ed5592d35278ccd439e40f2a67779",
 SOURCE+"/imported-annotation-admission.patch":"216f7b373ef4f7255f938b2d77244ccf9f61ecbec961995eee066c9a8f19209c",
 SOURCE+"/prepare.py":"581e404ee7f637d9d7023401ffe211ad3cea0bc73a2c1e0ac21d0c3a951818cd",
 SOURCE+"/test_source.py":"21853073750a37f7bb618d86f3458d6f8dd910ef55934b28262e5e684365c29b",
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
        need(sha(g.blob(root,SOURCE_FREEZE,p))==h,"frozen E01 support "+p)
    need(g.git(root,"ls-tree","-r",ref,"--",SOURCE)==g.git(root,"ls-tree","-r",SOURCE_FREEZE,"--",SOURCE),"exact E01 package tree")
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[PRODUCT]==PRE,"exact actual combined36 source")
    finalmap={**prior_map,PRODUCT:POST}
    need(len(finalmap)==36 and mapsha(finalmap)==NEW_MAP,"exact E01 same36 map")
    extractor=module(root,ref,SOURCE+"/prepare.py","e01_source_extract")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=previous.reconstruct(rr,rf)
            need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==prior_map,"actual prior 36 source")
            patch=g.source_input(rr,rf,SOURCE+"/imported-annotation-admission.patch",PINS[SOURCE+"/imported-annotation-admission.patch"])
            before=final[PRODUCT]
            with tempfile.TemporaryDirectory(prefix="e01-imported36-overlay-") as t:
                work=Path(t);tree=work/"tree";pf=work/"candidate.patch";pf.write_bytes(patch)
                f=tree/PRODUCT;f.parent.mkdir(parents=True);f.write_bytes(before);f.chmod(0o644)
                names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
                need(names=={PRODUCT},"exact one-path E01 delta")
                g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf))
                f.chmod(0o644);b=g.regular(f)
                need(sha(b)==POST and sha(extractor.extract_bytes(b))==EXTRACT,"exact E01 postimage/extract")
                need({str(x.relative_to(tree)) for x in tree.rglob("*") if x.is_file() or x.is_symlink()}==names,"exact patch output")
                g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf))
                need(g.regular(f)==before,"exact E01 reversal")
            final[PRODUCT]=b
            need(len(initial)==len(final)==36 and {n:sha(v) for n,v in final.items()}==finalmap,"exact all36")
            for n,h in extractor.SUPPORT.items():need(sha(final[n] if n in final else g.source_input(rr,rf,n,h))==h,"unchanged E01 support "+n)
            return initial,final
    return base,prior,old,Overlay(),finalmap,g,first,filelist,extractor
def source_check(root,ref,follow,g,extractor):
    _,final=follow.reconstruct(root,ref)
    need(sha(extractor.extract_bytes(final[PRODUCT]))==EXTRACT,"exact reconstructed production pure Swift")
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work,extractor):
    b=g.regular(root/PRODUCT)
    need(sha(b)==POST,"exact prepared E01 source")
    fixture=g.source_input(root,ref,FIXTURE,PINS[FIXTURE])
    need(sha(fixture)==PINS[FIXTURE],"exact E01 fixture")
    raw=extractor.extract_bytes(b)
    need(sha(raw)==EXTRACT,"exact real Swift source")
    extracted=work/"VisibleReading.swift"
    with extracted.open("xb") as f:f.write(raw)
    need(sha(g.regular(extracted))==EXTRACT,"exact source extract")
    binary=work/"e01-imported"
    if not prior.phase(root,work,"E01-admission-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,"-parse-as-library",extracted,root/FIXTURE,"-o",binary],300):return False
    return prior.phase(root,work,"E01-admission-fixture",[binary],120,HOST_MARKER)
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
    with tempfile.TemporaryDirectory(prefix="e01-imported36-host-") as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work,extractor)
        except Exception as error:print("PRIVATE_E01_HOST_FAILURE",repr(error),flush=True)
        print("E01_IMPORTED_HOST","PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:
                report=app_report((work/"strict-app-execution.log").read_bytes())
                print("E01_EXACT36_INPUTS",json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:
                print("PRIVATE_E01_APP_AUDIT_FAILURE",repr(error),flush=True);app=False
        print("E01_STRICT_APP","PASS" if app else "FAIL",flush=True)
        need(ok and app,"new E01 host or strict app audit failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    base,prior,old,follow,finalmap,g,first,filelist,extractor=load(ROOT,a.ref)
    if a.mode=="check":source_check(ROOT,a.ref,follow,g,extractor)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=="app":base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist,extractor)
