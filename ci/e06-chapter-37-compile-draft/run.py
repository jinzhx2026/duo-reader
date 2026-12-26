"""New single E06 snapshot host fixture + exact 37-path strict compile, dormant."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/e06-chapter-37-compile-draft"
SOURCE="ci/e06-chapter-snapshot-provenance-draft"
OLD="ci/combined36-purge-filelist-draft/run.py"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
ACTUAL_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
SOURCE_FREEZE="60809a1d722c8ac40fde4351e8fe1af5db111162";SOURCE_TREE="4567d0affdafec0701dbf2c38fd0c3587386112a"
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66"
SHELF="DuoReader/PersonalShelf.swift"
HELPER="DuoReader/ChapterSnapshotProvenance.swift"
PRE="088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059"
POST="07e4a1a14886eef10530fd3a55aa1d1faba287a242fdf038b7f57200bab4b2f8"
HELPER_SHA="8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983"
OLD_SECOND="ci/second-batch-compile-draft/manifest.json"
EPUB_FIXTURES="ci/epub-chapter-provenance-v2-draft/make_fixtures.py"
ZIP={"commit":"02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0","url":"https://github.com/weichsel/ZIPFoundation.git","version":"0.9.19"}
MARKER="E06_CHAPTER_SNAPSHOT_37_STRICT_COMPILE_ONLY OK"
HOST_MARKER="E06_CHAPTER_SNAPSHOT_PROVENANCE_HOST_OK"
CHECK="E06_CHAPTER_SNAPSHOT_37_SOURCE_REGRESSIONS OK"
PREP="E06_CHAPTER_SNAPSHOT_37_SOURCE_ONLY_OK"
PINS={
 OLD:"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75",
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 OLD_SECOND:"0af7b533ebbb94b6f48da392a44164de55ec98ec208b9e15d6b30d59463ed4b8",
 EPUB_FIXTURES:"c3d9973317cf33487834fff6e59abd562c319db7b0955d908163aaf0917fb8f5",
 SOURCE+"/README.md":"cb7e38c80884b2a7631512d768b51fc82efb9230076530b7d47a1074eb4d0b4c",
 SOURCE+"/ChapterSnapshotChecks.swift":"8367642f54900a73fa62e122916d7cebd54b77b5105c435235c49c4f202891f3",
 SOURCE+"/ChapterSnapshotProvenance.swift":HELPER_SHA,
 SOURCE+"/chapter-snapshot.patch":"2d9fb7920f0474c911cf5b655b05f3ce8afc4ff4cb7d1210bec2be1dcdcee00d",
 SOURCE+"/extract_host.py":"b62e594981c59bac254946b606ed421a0a6720bd238abd06e272a17b28c0e3e5",
 SOURCE+"/test_candidate.py":"fe897599a40f1afc02afdcd34ce27711fd924f6fd6ee70465716052bd1de927b",
}
EXTRACTS={
 "ChapterSnapshotProvenance.swift":HELPER_SHA,
 "CollectionPassagesSource.swift":"9631461b0d81fe468d13fb413dc21fa6fcc72a99f5f491f348219d42b04c62f0",
 "EPUBChapterProvenance.swift":"7039d013e44bb8f8a54ff85a496ddf409084911c79c4681b885dd88764e94f1b",
 "ImportedBook.swift":"160c170de3b04af29d4973af9b025677ac737a592aae5028678f635f21d44e03",
 "ReadingRecord.swift":"fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6",
 "ReadingWindow.swift":"a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff",
 "VolumeSnapshot.swift":"6e883c8fb3a6cd6aa85073f21b6227bb53d95edde573113293587bd7253b55e3",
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
        need(sha(g.blob(root,SOURCE_FREEZE,p))==h,"frozen bridge support "+p)
    need(g.git(root,"ls-tree","-r",ref,"--",SOURCE)==g.git(root,"ls-tree","-r",SOURCE_FREEZE,"--",SOURCE),"exact bridge tree")
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and prior_map[SHELF]==PRE,"exact actual combined36 source")
    finalmap={**prior_map,SHELF:POST,HELPER:HELPER_SHA}
    need(len(finalmap)==37 and mapsha(finalmap)==NEW_MAP,"exact new37 map")
    m=json.loads(g.blob(root,ref,OLD_SECOND))
    need(m["zipfoundation"]==ZIP and len(m["generated_epub_fixtures"]["standard"])==12,"existing exact ZIP/fixture plan")
    extractor=module(root,ref,SOURCE+"/extract_host.py","actual_source_extractor")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=previous.reconstruct(rr,rf)
            need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==prior_map,"actual prior 36 source")
            need(g.blob(rr,rf,HELPER,True) is None and HELPER not in final,"new helper preimage")
            patch=g.source_input(rr,rf,SOURCE+"/chapter-snapshot.patch",PINS[SOURCE+"/chapter-snapshot.patch"])
            with tempfile.TemporaryDirectory(prefix="e06-chapter37-overlay-") as t:
                work=Path(t);tree=work/"tree";pf=work/"candidate.patch";pf.write_bytes(patch)
                f=tree/SHELF;f.parent.mkdir(parents=True);f.write_bytes(final[SHELF]);f.chmod(0o644)
                names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
                need(names=={SHELF,HELPER},"exact two-path E06 delta")
                g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf))
                for n,h in ((SHELF,POST),(HELPER,HELPER_SHA)):
                    f=tree/n;b=g.regular(f)
                    need(stat.S_IMODE(f.lstat().st_mode)==0o644 and sha(b)==h,"exact E06 postimage "+n);final[n]=b
                need(final[HELPER]==g.blob(rr,rf,SOURCE+"/ChapterSnapshotProvenance.swift"),"exact reviewed helper bytes")
                need({str(f.relative_to(tree)) for f in tree.rglob("*") if f.is_file() or f.is_symlink()}==names,"exact patch output")
                g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf))
                need(sha(g.regular(tree/SHELF))==PRE and not (tree/HELPER).exists(),"exact E06 reversal")
            initial[HELPER]=None
            need(len(initial)==len(final)==37 and {n:sha(b) for n,b in final.items()}==finalmap,"exact all37")
            return initial,final
    return base,prior,old,Overlay(),m,finalmap,g,first,filelist,extractor
def verify_fixtures(path,m):
    need(path.is_dir() and not path.is_symlink(),"fixture directory")
    files=list(path.iterdir());need(len(files)==12 and all(f.is_file() and not f.is_symlink() and f.stat().st_nlink==1 for f in files),"fixture member scope")
    need({p.name:sha(p.read_bytes()) for p in files}==m["generated_epub_fixtures"]["standard"],"exact actual prior fixture bytes")
def verify_extract(path):
    files=list(path.iterdir());need(path.is_dir() and not path.is_symlink() and len(files)==len(EXTRACTS) and all(x.is_file() and not x.is_symlink() and x.stat().st_nlink==1 for x in files),"exact real extract scope")
    need({p.name:sha(p.read_bytes()) for p in files}==EXTRACTS,"exact product extract bytes")
def source_check(root,ref,follow,m,g,extractor):
    _,final=follow.reconstruct(root,ref)
    with tempfile.TemporaryDirectory(prefix="e06-chapter37-source-") as t:
        work=Path(t);tree=work/"tree";tree.mkdir()
        for n,h in extractor.PINS.items():
            b=final[n] if n in final else g.source_input(root,ref,n,h)
            need(sha(b)==h,"exact host source "+n)
            p=tree/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        out=work/"extract";out.mkdir()
        for n,b in extractor.render(tree).items():(out/n).write_bytes(b)
        verify_extract(out)
        sp.run([sys.executable,"-I","-B",str(root/EPUB_FIXTURES),str(work/"fixtures")],cwd=root,check=True,timeout=60)
        verify_fixtures(work/"fixtures",m)
    print(CHECK,flush=True)
def host(root,ref,prior,g,m,sdk,work):
    # Only the new E06 host fixture. Existing published ZIPFoundation
    # commit/dependency and 12 old synthetic bytes, not old Swift binaries.
    out=work/"extract";fixtures=work/"fixtures";zipdir=work/"zip";lib=work/"lib"
    if not prior.phase(root,work,"E06-source-extract",[sys.executable,"-I","-B",root/SOURCE/"extract_host.py","--repo",root,"--extract-only",out],60):return False
    verify_extract(out)
    if not prior.phase(root,work,"E06-fixture-bytes",[sys.executable,"-I","-B",root/EPUB_FIXTURES,fixtures],60):return False
    verify_fixtures(fixtures,m)
    zipdir.mkdir();lib.mkdir()
    if not prior.phase(root,work,"ZIP-source-init",["git","-C",zipdir,"init","-q"],30):return False
    if not prior.phase(root,work,"ZIP-source-fetch",["git","-C",zipdir,"-c","credential.helper=","fetch","-q","--no-tags","--depth=1",ZIP["url"],ZIP["commit"]],120):return False
    need(g.git(zipdir,"rev-parse","FETCH_HEAD").decode().strip()==ZIP["commit"],"exact existing ZIP dependency commit")
    if not prior.phase(root,work,"ZIP-source-checkout",["git","-C",zipdir,"checkout","-q","--detach","FETCH_HEAD"],30):return False
    sources=sorted((zipdir/"Sources/ZIPFoundation").glob("*.swift"))
    need(bool(sources) and all(x.is_file() and not x.is_symlink() for x in sources),"ZIP source set")
    if not prior.phase(root,work,"ZIP-module",["xcrun","--sdk","macosx","swiftc","-sdk",sdk,"-O","-parse-as-library","-module-name","ZIPFoundation","-emit-library","-emit-module","-emit-module-path",lib/"ZIPFoundation.swiftmodule",*sources,"-o",lib/"libZIPFoundation.dylib"],300):return False
    binary=work/"chapter-snapshot"
    if not prior.phase(root,work,"E06-snapshot-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,"-I",lib,"-L",lib,"-lZIPFoundation","-Xlinker","-rpath","-Xlinker",lib,*[out/n for n in sorted(EXTRACTS)],root/SOURCE/"ChapterSnapshotChecks.swift","-o",binary],300):return False
    return prior.phase(root,work,"E06-snapshot-fixture",[binary,fixtures],120,HOST_MARKER)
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
def aggregate(root,ref,base,prior,old,follow,m,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS",flush=True)
    print("PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS",flush=True)
    with tempfile.TemporaryDirectory(prefix="e06-chapter37-host-") as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,g,m,sdk,work)
        except Exception as error:print("PRIVATE_E06_HOST_FAILURE",repr(error),flush=True)
        print("E06_SNAPSHOT_HOST","PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:
                report=app_report((work/"strict-app-execution.log").read_bytes())
                print("E06_EXACT37_INPUTS",json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:
                print("PRIVATE_E06_APP_AUDIT_FAILURE",repr(error),flush=True);app=False
        print("E06_STRICT_APP","PASS" if app else "FAIL",flush=True)
        need(ok and app,"new E06 host or strict app audit failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    base,prior,old,follow,m,finalmap,g,first,filelist,extractor=load(ROOT,a.ref)
    if a.mode=="check":source_check(ROOT,a.ref,follow,m,g,extractor)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=="app":base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,m,g,first,filelist)
