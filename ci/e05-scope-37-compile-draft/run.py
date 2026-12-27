"""New single E05 pure scope fixture and exact 37-path strict compile, dormant."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/e05-scope-37-compile-draft"
SOURCE="ci/e05-scope-caption-draft"
OLD="ci/combined36-purge-filelist-draft/run.py"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
ACTUAL_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
SOURCE_FREEZE="dde3f7abe621ec000d00b658308b454fcd2f3a6f";SOURCE_TREE="bd5bb5ea9261a3960ae1bdec89ac21848010ff5e"
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="1482f5f190b8ee04965bfc611b09965ffd7a5fc48b785101d897425096fe20f5"
ATLAS="DuoReader/StarAtlas.swift";KNOWLEDGE="DuoReader/KnowledgeMap.swift"
PRE={ATLAS:"a6f1fc07f7839655db301d9bcb3fb523e3c2f76070dfe9e5be7f07872c5276e9",KNOWLEDGE:"ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1"}
POST={ATLAS:"38ff6913bd7ec426f08ddcc44e60503b9ff0f214c110b4e61446cf2927634f0a",KNOWLEDGE:"a367928a70caa9e784328fa302755cb6ebece24db638b4b0ae6cb46af9dce9ed"}
MARKER="E05_SCOPE_37_STRICT_COMPILE_ONLY OK"
HOST_MARKER="E05 truthful local graph scope and progress isolation OK"
CHECK="E05_SCOPE_37_SOURCE_REGRESSIONS OK"
PREP="E05_SCOPE_37_SOURCE_ONLY_OK"
PINS={
 OLD:"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75",
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 SOURCE+"/README.md":"665d102469db5f7cd14181660d602af0526fed4a2ac1251b53ac6bdb0c9e58fd",
 SOURCE+"/E05ScopeProbe.swift":"6409ba270de8a1da7da39a5f0a073b6f29b158b91fd854770e36d0e183b5a34b",
 SOURCE+"/manifest.json":"e89519d82748025f4d10df080ee17571f505d8c2659e4a8c807a55b09249b69e",
 SOURCE+"/scope-caption.patch":"0fdb4bd8985d228e6f0501aa7bfda34f790ea79cd83083b22f93221ba2fbd562",
 SOURCE+"/test_scope.py":"dc246be7e1e9152765f163d943c1a97ef8c0b46f10d8fdf4fd6d0ce19e51c541",
 "DuoReader/LibraryTexts.swift":"051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8",
}
HOST_INPUTS={
 "DuoReader/LibraryTexts.swift":"051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8",
 "DuoReader/ReadingRecord.swift":"fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6",
 "DuoReader/ReadingWindow.swift":"a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff",
 KNOWLEDGE:POST[KNOWLEDGE],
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
        need(sha(g.blob(root,SOURCE_FREEZE,p))==h,"frozen E05 support "+p)
    need(g.git(root,"ls-tree","-r",ref,"--",SOURCE)==g.git(root,"ls-tree","-r",SOURCE_FREEZE,"--",SOURCE),"exact E05 package tree")
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[ATLAS]==PRE[ATLAS] and KNOWLEDGE not in prior_map,"exact actual combined36 source")
    finalmap={**prior_map,**POST}
    need(len(finalmap)==37 and mapsha(finalmap)==NEW_MAP,"exact new37 map")
    m=json.loads(g.blob(root,ref,SOURCE+"/manifest.json"))
    need(m["ordered_after_combined36"]==dict(pre=PRE,post=POST,overlap=[ATLAS],priorMapSHA256=OLD_MAP,resultPaths=37) and m["patchSHA256"]==PINS[SOURCE+"/scope-caption.patch"],"reviewed E05 ordered map")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=previous.reconstruct(rr,rf)
            need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==prior_map,"actual prior 36 source")
            new_before=g.blob(rr,rf,KNOWLEDGE)
            need(sha(new_before)==PRE[KNOWLEDGE] and KNOWLEDGE not in initial and sha(g.regular(rr/KNOWLEDGE)) in (PRE[KNOWLEDGE],POST[KNOWLEDGE]),"existing exact new path preimage")
            patch=g.source_input(rr,rf,SOURCE+"/scope-caption.patch",PINS[SOURCE+"/scope-caption.patch"])
            before={ATLAS:final[ATLAS],KNOWLEDGE:new_before}
            with tempfile.TemporaryDirectory(prefix="e05-scope37-overlay-") as t:
                work=Path(t);tree=work/"tree";pf=work/"candidate.patch";pf.write_bytes(patch)
                for n,b in before.items():
                    f=tree/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b);f.chmod(0o644)
                names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
                need(names==set(PRE)==set(POST),"exact two-path E05 delta")
                g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf))
                for n,h in POST.items():
                    f=tree/n;b=g.regular(f)
                    need(stat.S_IMODE(f.lstat().st_mode)==0o644 and sha(b)==h,"exact E05 postimage "+n);final[n]=b
                need({str(f.relative_to(tree)) for f in tree.rglob("*") if f.is_file() or f.is_symlink()}==names,"exact patch output")
                g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf))
                need({n:g.regular(tree/n) for n in names}==before,"exact E05 reversal")
            initial[KNOWLEDGE]=PRE[KNOWLEDGE]
            need(len(initial)==len(final)==37 and {n:sha(b) for n,b in final.items()}==finalmap,"exact all37")
            return initial,final
    return base,prior,old,Overlay(),finalmap,g,first,filelist
def source_check(root,ref,follow,g):
    _,final=follow.reconstruct(root,ref)
    for n,h in HOST_INPUTS.items():
        b=final[n] if n in final else g.source_input(root,ref,n,h)
        need(sha(b)==h,"exact E05 prepared pure host source "+n)
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work):
    # Only this new pure local scope fixture; no old fixtures, ZIP or network.
    for n,h in HOST_INPUTS.items():need(sha(g.regular(root/n))==h,"exact prepared E05 host input "+n)
    fixture=g.source_input(root,ref,SOURCE+"/E05ScopeProbe.swift",PINS[SOURCE+"/E05ScopeProbe.swift"])
    need(sha(fixture)==PINS[SOURCE+"/E05ScopeProbe.swift"],"exact E05 fixture")
    binary=work/"e05-scope"
    if not prior.phase(root,work,"E05-scope-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,"-parse-as-library",*[root/n for n in HOST_INPUTS],root/SOURCE/"E05ScopeProbe.swift","-o",binary],300):return False
    return prior.phase(root,work,"E05-scope-fixture",[binary],120,HOST_MARKER)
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
    with tempfile.TemporaryDirectory(prefix="e05-scope37-host-") as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work)
        except Exception as error:print("PRIVATE_E05_HOST_FAILURE",repr(error),flush=True)
        print("E05_SCOPE_HOST","PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:
                report=app_report((work/"strict-app-execution.log").read_bytes())
                print("E05_EXACT37_INPUTS",json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:
                print("PRIVATE_E05_APP_AUDIT_FAILURE",repr(error),flush=True);app=False
        print("E05_STRICT_APP","PASS" if app else "FAIL",flush=True)
        need(ok and app,"new E05 host or strict app audit failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    base,prior,old,follow,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=="check":source_check(ROOT,a.ref,follow,g)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=="app":base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
