"""E06 host-only exact dependency repair after actual combined39 compile."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/e06-chapter-host-dependency-draft"
PRIOR="ci/e06-chapter-37-compile-draft/run.py"
COMBINED="ci/combined39-e06-b02-f05-a08-compile-draft/run.py"
FAILED="922ce6d263fb3f6fbbc8596d92365a7570ec26f7"
FAILED_TREE="b9942e0fde48b382f1dd550fdc5bb9f7a66c34bc"
FAILED_WORKFLOW=".github/workflows/duo-combined39-e06-b02-f05-a08-strict-compile.yml"
PINS={
 PRIOR:"baa3ff10ca47b8f828773287efc5c8559be0c5065e8f87fe7330fd387ba3024c",
 COMBINED:"82943130b6f1fd8da91910c52c52d6f53389c9c72ab448ab15353aa055e76951",
 FAILED_WORKFLOW:"e58f017bd4b5514e85540a5713de4b0d2d31303628131002e7c0b77e5fb6ca7b",
}
SOURCE="ci/e06-chapter-snapshot-provenance-draft"
LAYOUT="DuoReader/ReaderLayout.swift"
LAYOUT_SHA="66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06"
FORMAL_LAYOUT_SHA="bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54"
MAP37="c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66"
MAP39="1afdd74549c79f2edd94e0afd8d3b87869a4a3e7de77fc9bb9b1790c93a54544"
OTHER_POSTIMAGES={
 "DuoReader/LibraryThreshold.swift":"36c22612419ed867089b042d3ece7b4892f36d850487d67966f5ef4c848057fb",
 "DuoReader/StarAtlas.swift":"e7f4fae283bd52f65e291021346b2b1c99f0822a6817c61b901b28fb8f9bf9e0",
 "DuoReader/AtlasTopicSourceRoute.swift":"e112b90e40396883738dd8a840056617ee68ead42f8d3ef8f79473b40bd6cca2",
 "DuoReader/ReaderScreen.swift":"edb3a5fad3830855c2f16d9b8d5de132fba20ad0ea471f30ffdf8a81c0b38aa3",
}
CHECK="E06_CHAPTER_HOST_DEPENDENCY_SOURCE_ONLY_OK"
MARKER="E06_CHAPTER_HOST_DEPENDENCY_REPAIR_OK"
HOST_MARKER="E06_CHAPTER_SNAPSHOT_PROVENANCE_HOST_OK"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(rows):return sha(json.dumps(rows,sort_keys=True,separators=(",",":")).encode())
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=120)
def tracked(root,ref,p,zip_source=False):
    row=git(root,"ls-tree","-z",ref,"--",p)
    need(re.fullmatch((rb"100(?:644|755)" if zip_source else rb"100644")+rb" blob [a-f0-9]{40}\t"+re.escape(p.encode())+rb"\0",row) is not None,"exact tracked regular path "+p)
    return git(root,"show",ref+":"+p)
def regular(path):
    st=path.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and path.resolve()==path,"regular exact source")
    return path.read_bytes()
def pin(root,ref,p,h):
    raw=tracked(root,ref,p)
    need(sha(raw)==sha(regular(root/p))==h,"exact frozen input "+p)
    return raw
def module(root,ref,p,h,label):
    pin(root,ref,p,h)
    s=importlib.util.spec_from_file_location(label,root/p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def load(root,ref):
    need(re.fullmatch("[0-9a-f]{40}",ref) is not None and git(root,"rev-parse",ref).decode().strip()==ref,"exact ref")
    git(root,"merge-base","--is-ancestor",FAILED,ref)
    need(git(root,"rev-parse",FAILED+"^{tree}").decode().strip()==FAILED_TREE,"exact actual combined39 activation tree")
    for n,h in PINS.items():
        need(sha(tracked(root,FAILED,n))==h,"exact actual activation input "+n)
        pin(root,ref,n,h)
    prior=module(root,ref,PRIOR,PINS[PRIOR],"exact_e06_previous")
    # Read the actual combined declaration only. Do not run any grouped
    # source/host/app command; no other host fixture or strict app rerun.
    grouped=module(root,ref,COMBINED,PINS[COMBINED],"exact_actual_combined_manifest")
    base,phase,toolchain,follow,m,actual37,g,first,_,extractor=prior.load(root,ref)
    need(len(actual37)==37 and mapsha(actual37)==MAP37 and grouped.NEW_MAP==MAP39,"exact E06 standalone37 and actual combined39")
    need(grouped.GROUPS["E06"]=={prior.SHELF:prior.POST,prior.HELPER:prior.HELPER_SHA},"identical actual combined E06 postimages")
    others={n:h for name,items in grouped.GROUPS.items() if name!="E06" for n,h in items.items()}
    need(others==OTHER_POSTIMAGES and len({**actual37,**others})==39 and mapsha({**actual37,**others})==MAP39,"actual combined39 source-map equivalence")
    need(actual37.get(LAYOUT)==LAYOUT_SHA and sha(tracked(root,ref,LAYOUT))==sha(regular(root/LAYOUT))==FORMAL_LAYOUT_SHA,"exact prepared ReaderLayout, not formal preimage")
    source_inputs={**extractor.PINS,LAYOUT:LAYOUT_SHA}
    need(not set(source_inputs)&set(others),"all E06 support identical in actual combined39")
    expected={**prior.EXTRACTS,Path(LAYOUT).name:LAYOUT_SHA}
    need(len(extractor.PINS)==7 and len(prior.EXTRACTS)==7 and len(expected)==8 and prior.HOST_MARKER==HOST_MARKER,"one actual dependency addition")
    for p,h in source_inputs.items():
        if p in actual37:need(actual37[p]==h,"exact combined prepared host source "+p)
    return prior,phase,toolchain,follow,m,g,first,extractor,source_inputs,expected
def extract(root,ref,out,loaded):
    prior,_,_,follow,_,g,_,extractor,inputs,expected=loaded
    initial,final=follow.reconstruct(root,ref)
    need(len(initial)==len(final)==37 and mapsha({n:sha(b) for n,b in final.items()})==MAP37,"exact standalone E06 source reconstruction")
    need(out.resolve()==out and not out.exists() and root!=out and root not in out.parents,"fresh extract outside checkout")
    with tempfile.TemporaryDirectory(prefix="e06-host-dependency-source-") as t:
        tree=Path(t).resolve()
        for n,h in inputs.items():
            data=final[n] if n in final else g.source_input(root,ref,n,h)
            need(sha(data)==h,"exact actual prepared host dependency "+n)
            f=tree/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
        values=extractor.render(tree)
        need({n:sha(b) for n,b in values.items()}==prior.EXTRACTS,"exact old extracted seven unchanged")
        values[Path(LAYOUT).name]=regular(tree/LAYOUT)
        need({n:sha(b) for n,b in values.items()}==expected,"exact eight extracted source inputs")
        # Actual source closure: the formerly omitted full file defines each
        # missing type and its additional in-file geometry helpers.
        layout=values["ReaderLayout.swift"].decode();window=values["ReadingWindow.swift"].decode()
        need(all(x in layout for x in ("struct ReaderLayout: Equatable","struct TurnPickup","struct PaperToolRegion: Equatable","struct ReaderHinge: Equatable")) and
             "ReaderLayout" in window and "TurnPickup" in window,"exact dependency declarations")
        out.mkdir(mode=0o700)
        for n,data in sorted(values.items()):
            with (out/n).open("xb") as f:f.write(data)
    verify_extract(out,expected)
def verify_extract(out,expected):
    need(out.is_dir() and not out.is_symlink() and out.resolve()==out,"exact extract directory")
    values={p.name:sha(regular(p)) for p in out.iterdir()}
    need(values==expected,"exact eight extracted source files; extra/missing/drift forbidden")
def make_fixtures(root,work,loaded):
    prior,_,_,_,m,_,_,_,_,_=loaded
    dest=work/"fixtures"
    sp.run([sys.executable,"-I","-B",str(root/prior.EPUB_FIXTURES),str(dest)],cwd=root,check=True,timeout=60)
    prior.verify_fixtures(dest,m);return dest
def check(root,ref,loaded):
    with tempfile.TemporaryDirectory(prefix="e06-host-only-check-") as t:
        work=Path(t).resolve();extract(root,ref,work/"extract",loaded);make_fixtures(root,work,loaded)
    print(CHECK,flush=True)
def zip_sources(zipdir,commit):
    # Rebuild only the same previously approved pinned library from its exact
    # regular tracked Swift sources; no package resolver or other host fixture.
    need(git(zipdir,"rev-parse","HEAD").decode().strip()==commit,"exact ZIP checkout")
    folder=zipdir/"Sources/ZIPFoundation"
    names=git(zipdir,"ls-tree","-r","--name-only",commit,"--","Sources/ZIPFoundation").decode().splitlines()
    selected=sorted(n for n in names if n.startswith("Sources/ZIPFoundation/") and n.endswith(".swift") and len(n.split("/"))==3)
    need(bool(selected) and {str(f.relative_to(zipdir)) for f in folder.glob("*.swift")}==set(selected),"exact ZIP Swift source set")
    for n in selected:need(regular(zipdir/n)==tracked(zipdir,commit,n,zip_source=True),"ZIP source drift "+n)
    return [zipdir/n for n in selected]
def compile_commands(root,prior,sdk,work,sources,expected):
    out=work/"extract";lib=work/"lib";binary=work/"chapter-snapshot"
    zipcmd=["xcrun","--sdk","macosx","swiftc","-sdk",sdk,"-O","-parse-as-library","-module-name","ZIPFoundation","-emit-library","-emit-module","-emit-module-path",lib/"ZIPFoundation.swiftmodule",*sources,"-o",lib/"libZIPFoundation.dylib"]
    hostcmd=["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,"-I",lib,"-L",lib,"-lZIPFoundation","-Xlinker","-rpath","-Xlinker",lib,*[out/n for n in sorted(expected)],root/SOURCE/"ChapterSnapshotChecks.swift","-o",binary]
    return zipcmd,hostcmd,[binary,work/"fixtures"]
def host(root,ref,loaded,sdk,work):
    prior,phase,_,_,m,g,_,_,_,expected=loaded
    out=work/"extract";fixtures=work/"fixtures";zipdir=work/"zip";lib=work/"lib"
    extract(root,ref,out,loaded);verify_extract(out,expected)
    if not phase.phase(root,work,"E06-fixture-bytes",[sys.executable,"-I","-B",root/prior.EPUB_FIXTURES,fixtures],60):return False
    prior.verify_fixtures(fixtures,m)
    zipdir.mkdir();lib.mkdir()
    if not phase.phase(root,work,"ZIP-source-init",["git","-C",zipdir,"init","-q"],30):return False
    if not phase.phase(root,work,"ZIP-source-fetch",["git","-C",zipdir,"-c","credential.helper=","fetch","-q","--no-tags","--depth=1",prior.ZIP["url"],prior.ZIP["commit"]],120):return False
    need(g.git(zipdir,"rev-parse","FETCH_HEAD").decode().strip()==prior.ZIP["commit"],"exact unchanged ZIP dependency commit")
    if not phase.phase(root,work,"ZIP-source-checkout",["git","-C",zipdir,"checkout","-q","--detach","FETCH_HEAD"],30):return False
    sources=zip_sources(zipdir,prior.ZIP["commit"])
    zipcmd,hostcmd,fixturecmd=compile_commands(root,prior,sdk,work,sources,expected)
    if not phase.phase(root,work,"ZIP-module",zipcmd,300):return False
    verify_extract(out,expected)
    pin(root,ref,SOURCE+"/ChapterSnapshotChecks.swift",prior.PINS[SOURCE+"/ChapterSnapshotChecks.swift"])
    if not phase.phase(root,work,"E06-dependency-repair-compile",hostcmd,300):return False
    return phase.phase(root,work,"E06-dependency-repair-fixture",fixturecmd,120,HOST_MARKER)
def execute(root,ref,loaded):
    _,_,toolchain,_,_,g,first,_,_,_=loaded
    sdk=toolchain.toolchain(g,first)
    with tempfile.TemporaryDirectory(prefix="e06-native-host-only-") as t:
        ok=host(root,ref,loaded,sdk,Path(t).resolve())
    print("E06_DEPENDENCY_REPAIR_HOST","PASS" if ok else "FAIL",flush=True)
    need(ok,"E06 corrected host failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","host"));p.add_argument("--ref",required=True);a=p.parse_args()
    loaded=load(ROOT,a.ref)
    if a.mode=="check":check(ROOT,a.ref,loaded)
    else:execute(ROOT,a.ref,loaded)
