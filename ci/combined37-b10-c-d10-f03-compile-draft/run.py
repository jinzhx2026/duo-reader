"""One new F03 cold-count fixture + strict 37-path App compile candidate."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/combined37-b10-c-d10-f03-compile-draft"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
ACTUAL_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
OLD="ci/combined36-purge-filelist-draft/run.py"
OLD_SHA="727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75"
FREEZE="226cae75d6d1144993e5d08d6ae1812d5e6ab1ea"
TREE="8d56ac14549d661157cc9c097b18ba10463f800d"
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="29573c15e7ce401b3d59f9df40496d04bd32ec91d8fef9681d29a6de5d776769"
CLOSE="DuoReader/ClosingJacket.swift";LAMP="DuoReader/LampSettings.swift"
STORE="DuoReader/CollectionStore.swift";WORKER="DuoReader/CollectionPassages.swift";INDEX="DuoReader/PassageIndex.swift"
GROUPS={
 "B10":{CLOSE:"6c8e95807781a5d35fe876f9aede4f5ba95b4f781c62d817973162157c4960d7"},
 "C":{LAMP:"7db093a033bb0f90a4c9b46320e8fb027646f9f45852879b843fdd5b2c70e202"},
 "D10":{STORE:"d8fa78418d6ef9b7175dc5a8e7ee22f609fbfd42e0a76ee50d331a5265ab43a6"},
 "F03":{WORKER:"37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68",
        INDEX:"8ecb9882b44ecec8c7380e7820c614e1a8e4c5ff2323f44433c1c957a1f9813d"},
}
PRE={
 CLOSE:"9717458bb842db7ceaeb6740cf5224a173c7ce6a2925898149601793d2839abb",
 LAMP:"5da9baea3de96b7fffbec278d5d47ddeabfba6224f9ac9b2503ddd3e0e84d0ce",
 STORE:"cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41",
 WORKER:"6df6cc1f17643bb267c7ae6a97af240bb0fcfcb95b8abed325df3e850e99e3c0",
 INDEX:"96bb584a44f0559ed1a71ba9458a7aee437e261c13b4eb59c48d45ee717b452e",
}
MAPS={"B10":"975a41fbf5f438353d6ed6e20a4dbb8cbe4f7be47ecd8a5379f583de924e9d65",
 "C":"df0994c4854f4ba45a82f8882e829028963ef4ecd52f1403c684aa7141527af0",
 "D10":"2b3ef7dcd736dcb8352a2851ae0d963c19b6394aac27d94bc3cb2cd9ffba912d",
 "F03":"5b21bee20d3b16a81aa6239474d785f17f02a4c70b1700a327593810a118a2b7"}
PATCHES={
 "B10":"ci/b10-closing-quiet-draft/closing-quiet.patch",
 "C":"ci/c-preview-lifecycle-draft/preview-route-loss.patch",
 "D10":"ci/d10-history-boundary-draft/history-boundary.patch",
 "F03":"ci/f03-cold-count-draft/cold-count.patch"
}
FIXTURE="ci/f03-cold-count-draft/ColdCountCheck.swift"
PINS={
 "ci/b10-closing-quiet-draft/README.md":"a7e490cd840d23fe65d8bc073dfa560529d878577634177dddde53796ab32273",
 "ci/b10-closing-quiet-draft/closing-quiet.patch":"aa2b43b2c666d03442f687854adddaecc07312e0398b50267bb38d82783875ad",
 "ci/b10-closing-quiet-draft/test_source.py":"52d012006133b5bd75012677a0e52c1262248f290663eb26a5c66b69635a588b",
 "ci/c-preview-lifecycle-draft/README.md":"62fbf1195785b18b52537e84e59b1e10d7ae5cf809bc58d3e00a5476b1a660a6",
 "ci/c-preview-lifecycle-draft/preview-route-loss.patch":"b10257baea6d2e7d5f4aa2d14ec7698939bd6ca1c5ecc34210865956c293af1b",
 "ci/c-preview-lifecycle-draft/test_source.py":"84f747f68060776dcaeae930e970209bd2c0631cb897f9a05cec67c8ba3a41ae",
 "ci/d10-history-boundary-draft/README.md":"3f31c6c6a094238e42afa022243e6f52a74d8301400edc2474fca7626d73a1ba",
 "ci/d10-history-boundary-draft/check.py":"00376dc6d82a17d099f10e5c367cffb9d34a3ef180ab55d8cbc82803e0833f50",
 "ci/d10-history-boundary-draft/history-boundary.patch":"5b976685bfa26a73368e9a5b742ca07de64f5fb83a49902ad6432e9ffc1e5168",
 "ci/d10-history-boundary-draft/test_check.py":"6102a5284089a3756d814a68a54eda12930ca705cb675dae0213bdd57916a615",
 "ci/f03-cold-count-draft/ColdCountCheck.swift":"56a3515d9c7fa1e729d720a6ba358efaea85d9a1ed70dc237dcab22ed3cdbf03",
 "ci/f03-cold-count-draft/README.md":"2772ccae2c9537e003ccff6bcd863b14b53aeef45f15bf99474f63c077c4c735",
 "ci/f03-cold-count-draft/cold-count.patch":"4eda8ff6d7a704abb31b477ca33cc7607bb87dc287b0d4c039cc313f37eb07c2",
 "ci/f03-cold-count-draft/test_cold_count.py":"3e49c33c6c2ba240548075169da685ee59c14b4c86f25039b85dd74e3dba3af9",
}
SUPPORT={
 "DuoReader/ReadingLamp.swift":"a3ce55fb5a9d114f7dadff285f9264b157e3749366995b0c81ec3c3bd93f9e34",
 "DuoReader/StudioPlayer.swift":"00b0a2c2dbb45043142927b1db26e065cb199afa640816cfd05ebab1ef34f8cb",
 "DuoReader/ArchiveRecoveryPlan.swift":"e7eb4bba593b66d440fd4dd7ea153756126852410b93e208d46eb638270cc43f",
 "DuoReader/ImportedBook.swift":"160c170de3b04af29d4973af9b025677ac737a592aae5028678f635f21d44e03",
}
PLISTS={"Config/Reader.plist":"eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4",
 "Config/Share.plist":"d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2"}
HOSTS=("F03",)
HOST_MARKER="F03_COLD_COUNT_SOURCE_REPARSE_OK"
MARKER="COMBINED37_B10_C_D10_F03_NEW1_AND_STRICT_APP_OK"
CHECK="COMBINED37_B10_C_D10_F03_SOURCE_REGRESSIONS_OK"
PREP="COMBINED37_B10_C_D10_F03_SOURCE_ONLY_OK"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def hashes(rows):return {n:sha(b) for n,b in rows.items()}
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=180,umask=0o022)
def module(root,ref,path,want):
    p=root/path
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(p.read_bytes())==sha(git(root,"show",ref+":"+path))==want,"exact module "+path)
    spec=importlib.util.spec_from_file_location("group37_opt_"+Path(path).parent.name.replace("-","_"),p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def verify_packages(root,ref,g):
    for r,t in ((ACTUAL,ACTUAL_TREE),(FREEZE,TREE)):
        git(root,"merge-base","--is-ancestor",r,ref);need(git(root,"show","-s","--format=%T",r).decode().strip()==t,"exact source freeze")
    for n,h in {OLD:OLD_SHA,ACTUAL_WORKFLOW:ACTUAL_SHA}.items():
        need(sha(g.blob(root,ACTUAL,n))==h,"exact actual baseline runner/workflow "+n);g.source_input(root,ref,n,h)
    for d in {p.rsplit("/",1)[0] for p in PINS}:
        need(git(root,"ls-tree","-r",ref,"--",d)==git(root,"ls-tree","-r",FREEZE,"--",d),"exact source package "+d)
        need(set(git(root,"ls-tree","-r","--name-only",FREEZE,"--",d).decode().splitlines())=={p for p in PINS if p.startswith(d+"/")},"exact enumerated package "+d)
    for n,h in PINS.items():
        need(sha(g.blob(root,FREEZE,n))==h,"exact immutable candidate "+n);g.source_input(root,ref,n,h)
def apply_one(root,ref,g,name,prior,delta):
    patch=g.source_input(root,ref,PATCHES[name],PINS[PATCHES[name]])
    with tempfile.TemporaryDirectory(prefix="combined37-optimization-") as t:
        work=Path(t);tree=work/"tree";tree.mkdir();pf=work/"candidate.patch";pf.write_bytes(patch)
        for n in delta:
            p=tree/n;p.parent.mkdir(exist_ok=True);need(sha(prior[n])==PRE[n],"exact candidate preimage "+n);p.write_bytes(prior[n]);p.chmod(0o644)
        names=git(tree,"apply","--numstat","-z",str(pf)).split(b"\0")
        need({r.split(b"\t",2)[2].decode() for r in names if r}==set(delta) and len(names)==len(delta)+1,"exact candidate patch scope")
        git(tree,"apply","--check","--whitespace=error",str(pf));git(tree,"apply","--whitespace=error",str(pf))
        out={n:g.regular(tree/n) for n in delta}
        need(hashes(out)==delta and all(stat.S_IMODE((tree/n).lstat().st_mode)==0o644 for n in delta),"exact candidate postimages")
        git(tree,"apply","--reverse","--check",str(pf));git(tree,"apply","--reverse",str(pf))
        need(all(g.regular(tree/n)==prior[n] for n in delta),"exact reverse preimages")
        git(tree,"apply","--whitespace=error",str(pf));need(all(g.regular(tree/n)==out[n] for n in delta),"exact reapply")
        need({str(p.relative_to(tree)) for p in tree.rglob("*") if p.is_file() or p.is_symlink()}==set(delta),"no extra candidate output")
    return out
def verify_host_source(worker,index,fixture):
    need(hashes({WORKER:worker,INDEX:index})==GROUPS["F03"] and sha(fixture)==PINS[FIXTURE],"exact F03 source and sole fixture")
    w,i,f=(b.decode("utf8","strict") for b in (worker,index,fixture))
    imports=lambda t:re.findall(r"(?m)^import ([A-Za-z0-9_]+)$",t)
    need(imports(w)==["Foundation","CryptoKit","Darwin"] and imports(i)==["Foundation","SQLite3"] and imports(f)==["Foundation","CryptoKit","SQLite3"],"exact F03 host SDK dependencies")
    need(w.count("ImportedBook.open(source.file).paragraphs")==2 and f.count("struct ImportedBook {")==1 and f.count("static func open(_ url: URL) throws -> ImportedBook")==1 and f.count("let paragraphs: [String]")==1,"sole fixture synthetic parser supplies worker's parser interface")
    need(w.count("actor CollectionPassages {")==1 and i.count("final class PassageIndex {")==1 and f.count("@main")==1 and f.count(HOST_MARKER)==1,"exact self-contained source types/fixture marker")
    need(not any(x in w+i+f for x in ("import SwiftUI","import UIKit","import ZIPFoundation","ReadingWindow","ReaderLayout","CollectionStore()")),"no extra product host dependency")
def verify_contracts(root,ref,g,actual,merged):
    need(all(sha(merged[n])==h for n,h in SUPPORT.items()),"unchanged media/archive/parser support")
    a,b=(x.decode("utf8","strict") for x in (actual[CLOSE],merged[CLOSE]))
    need(a.replace('    @Environment(\\.accessibilityReduceMotion) private var reduceMotion\n','    @Environment(\\.accessibilityReduceMotion) private var deviceReduced\n    @AppStorage("desk.quiet") private var quietDesk = false\n    private var reduceMotion: Bool { deviceReduced || quietDesk }\n')==b,"exact B10 system-or-quiet source")
    a,b=(x.decode("utf8","strict") for x in (actual[LAMP],merged[LAMP]))
    cut="    private var tempos: some View {"
    need(a[a.index(cut):]==b[b.index(cut):] and b.count("if sample.playing,")==2 and b.count("sample.stop()")==a.count("sample.stop()")+2 and "AVAudioSession.InterruptionType.ended.rawValue" not in b,"exact C active preview handlers, no auto-resume")
    d10=module(root,ref,"ci/d10-history-boundary-draft/check.py",PINS["ci/d10-history-boundary-draft/check.py"])
    need(d10.guard_contract(actual[STORE],merged[STORE],merged["DuoReader/ArchiveRecoveryPlan.swift"]),"exact D10 publication guard")
    a,b=(x.decode("utf8","strict") for x in (actual[WORKER],merged[WORKER]))
    need(a.split("    func original(",1)[1]==b.split("    func original(",1)[1] and "$0.complete && $0.revision == source.revision" in b and "actual.complete, actual.revision == source.revision" in b,"exact F03 source verification and persisted count gate")
    a,b=(x.decode("utf8","strict") for x in (actual[INDEX],merged[INDEX]))
    need(a.split("    func text(for hit:",1)[1]==b.split("    func text(for hit:",1)[1] and "CREATE TABLE IF NOT EXISTS passage_counts" in b,"exact F03 prior rank1 and literal query unchanged")
    verify_host_source(merged[WORKER],merged[INDEX],g.source_input(root,ref,FIXTURE,PINS[FIXTURE]))
def load(root,ref):
    need(re.fullmatch(r"[0-9a-f]{40}",ref) and git(root,"rev-parse","HEAD").decode().strip()==ref,"exact checked-out ref")
    base=module(root,ref,OLD,OLD_SHA)
    _,_,_,prior,old,previous,_,prior_map,g,first,filelist=base.load(root,ref)
    verify_packages(root,ref,g)
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and CLOSE not in prior_map,"exact prior36")
    need(sha(g.blob(root,ref,CLOSE))==sha(g.blob(root,ACTUAL,CLOSE))==PRE[CLOSE],"exact prior nonaudited B10 formal path")
    union={}
    for name,delta in GROUPS.items():
        need(not set(union)&set(delta),"independent disjoint paths");union.update(delta)
        need(mapsha({**prior_map,**delta})==MAPS[name],"exact isolated variant map "+name)
    need(set(union)==set(PRE) and len(union)==5 and all(prior_map[n]==PRE[n] for n in PRE if n!=CLOSE),"exact group preimages")
    finalmap={**prior_map,**union}
    need(len(finalmap)==37 and mapsha(finalmap)==NEW_MAP and sum(n.startswith("DuoReader/") for n in finalmap)==36 and sum(n.startswith("DuoReaderUITests/") for n in finalmap)==1,"exact 36App+1XCT")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,actual=previous.reconstruct(rr,rf)
            need(len(initial)==len(actual)==36 and hashes(actual)==prior_map,"exact prior source bytes")
            need(CLOSE not in initial and CLOSE not in actual,"B10 not previously audited")
            formal=g.blob(rr,rf,CLOSE);need(sha(formal)==PRE[CLOSE],"B10 formal source")
            start={**initial,CLOSE:PRE[CLOSE]};common={**actual,CLOSE:formal};merged=dict(common)
            for name,delta in GROUPS.items():
                out=apply_one(rr,rf,g,name,common,delta);merged.update(out)
                need(mapsha({**prior_map,**hashes(out)})==MAPS[name],"exact independent candidate map "+name)
            need(len(start)==len(merged)==37 and hashes(merged)==finalmap and {n for n in merged if actual.get(n)!=merged[n]}==set(PRE),"exact grouped37 source scope")
            verify_contracts(rr,rf,g,common,merged)
            return start,merged
    return base,prior,old,Overlay(),finalmap,g,first,filelist
def source_check(root,ref,follow,g):
    _,final=follow.reconstruct(root,ref)
    need(len(final)==37 and sha(final[CLOSE])==GROUPS["B10"][CLOSE],"exact source check")
    print(CHECK,flush=True)
def host(root,ref,prior,g,sdk,work):
    fixture=g.source_input(root,ref,FIXTURE,PINS[FIXTURE])
    verify_host_source(g.regular(root/WORKER),g.regular(root/INDEX),fixture)
    binary=work/"f03-cold-count";need(not binary.exists(),"fresh F03 host scratch")
    cmd=["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,"-parse-as-library",root/WORKER,root/INDEX,root/FIXTURE,"-lsqlite3","-o",binary]
    if not prior.phase(root,work,"F03-cold-count-compile",cmd,300):return False
    return prior.phase(root,work,"F03-cold-count-fixture",[binary],120,HOST_MARKER)
def unique_pairs(pairs):
    data={}
    for k,v in pairs:need(k not in data,"duplicate compiler log JSON key");data[k]=v
    return data
def app_report(raw):
    lines=raw.decode("utf8","strict").splitlines();prefix="STRICT_SWIFT_FILELIST_EXACT_RECORDS OK "
    rows=[line[len(prefix):] for line in lines if line.startswith(prefix)];need(len(rows)==1,"exact compiler record marker")
    report=json.loads(rows[0],object_pairs_hook=unique_pairs);need(set(report)=={"DuoReader","DuoReaderUITests"},"exact compiled target records")
    for target,count in (("DuoReader",36),("DuoReaderUITests",1)):
        row=report[target];h=row.get("matchingFileSHA256")
        need(set(row)=={"required","matchingFileSHA256"} and type(row["required"]) is int and row["required"]==count and isinstance(h,list) and h and h==sorted(set(h)) and all(re.fullmatch("[0-9a-f]{64}",x) for x in h),"exact 37 compiler records")
    for p,h in PLISTS.items():
        seen=[line for line in lines if line.startswith("GENERATED_PLIST "+p+" ")];need(seen==["GENERATED_PLIST "+p+" "+h]*2,"exact prior generated plist bytes")
    return report
def aggregate(root,ref,base,prior,old,follow,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS",flush=True)
    print("PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS",flush=True)
    need(HOSTS==("F03",),"sole new F03 host")
    with tempfile.TemporaryDirectory(prefix="combined37-optimization-host-") as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,sdk,work)
        except Exception as error:print("PRIVATE_COMBINED37_F03_HOST_FAILURE",repr(error),flush=True)
        print("COMBINED37_B10_C_D10_F03_NEW_HOST F03","PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:report=app_report((work/"strict-app-execution.log").read_bytes());print("COMBINED37_B10_C_D10_F03_EXACT_INPUTS",json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:print("PRIVATE_COMBINED37_OPT_APP_FAILURE",repr(error),flush=True);app=False
        print("COMBINED37_B10_C_D10_F03_STRICT_APP","PASS" if app else "FAIL",flush=True)
        need(ok and app,"sole F03 host or strict App failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    base,prior,old,follow,finalmap,g,first,filelist=load(ROOT,a.ref)
    if a.mode=="check":source_check(ROOT,a.ref,follow,g)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=="app":base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
