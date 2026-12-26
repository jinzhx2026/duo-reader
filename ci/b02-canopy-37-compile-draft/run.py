"""One new B02 actual extracted gate host fixture + exact 37-path strict compile."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/b02-canopy-37-compile-draft"
SOURCE="ci/b02-canopy-terminal-draft"
OLD="ci/combined36-purge-filelist-draft/run.py"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
ACTUAL_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
SOURCE_FREEZE="e8dfde6bf21f73a98031a93ffd0305e3948d333e";SOURCE_TREE="2c81bd0dd16f766dd4d657b9d32929017b3bf1a9"
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="da4efb7f098d76759eea331bfc64f43439801eac5ffdd7959d2d901143b1d524"
PRODUCT="DuoReader/LibraryThreshold.swift"
PRE="35cc12bf53e408274ca85ea8effac6373e81863e6a317a6e6f9e377ba0dc962b"
POST="36c22612419ed867089b042d3ece7b4892f36d850487d67966f5ef4c848057fb"
EXTRACT="5dcc5895cce58d85fe31b6d7231b009f9552e09b1d0a285441dd4468ff29b521"
MARKER="B02_CANOPY_TERMINAL_37_STRICT_COMPILE_ONLY OK"
HOST_MARKER="B02_CANOPY_PLAYBACK_GATE_HOST_OK"
CHECK="B02_CANOPY_TERMINAL_37_SOURCE_REGRESSIONS OK"
PREP="B02_CANOPY_TERMINAL_37_SOURCE_ONLY_OK"
PINS={
 OLD:"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75",
 ACTUAL_WORKFLOW:ACTUAL_SHA,
 SOURCE+"/README.md":"cf72d9fe4e226ae4a6cd1b691c143fa905e9ab211431259c3e31bcb578471b12",
 SOURCE+"/canopy-terminal.patch":"cd1e4bd8ff55b8a2785a8ba7e26b86907552484d14afb8b5c7809aa979d92c5d",
 SOURCE+"/CanopyPlaybackGateChecks.swift":"239a707af490078a75512ac0e5f913e641b525aff2266f990ab94dce75edec3f",
 SOURCE+"/extract_gate.py":"2bad3f2b31dc9b45f8955678e3d9d8edbd60bef7499653d04f1a63211ce48788",
 SOURCE+"/test_candidate.py":"f511b8c513bf88a066f367f7c92023bda18df7630721d949e51fbb6211df908c",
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
        need(sha(g.blob(root,SOURCE_FREEZE,p))==h,"frozen B02 support "+p)
    need(g.git(root,"ls-tree","-r",ref,"--",SOURCE)==g.git(root,"ls-tree","-r",SOURCE_FREEZE,"--",SOURCE),"exact B02 source package tree")
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and PRODUCT not in prior_map,"exact actual combined36 source")
    finalmap={**prior_map,PRODUCT:POST}
    need(len(finalmap)==37 and mapsha(finalmap)==NEW_MAP,"exact distinct B02 37 map")
    extractor=module(root,ref,SOURCE+"/extract_gate.py","exact_actual_gate_extractor")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=previous.reconstruct(rr,rf)
            need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==prior_map,"actual prior 36 source")
            before=g.blob(rr,rf,PRODUCT)
            need(sha(before)==sha(g.blob(rr,ACTUAL,PRODUCT))==PRE and PRODUCT not in final,"exact untouched prior threshold source")
            patch=g.source_input(rr,rf,SOURCE+"/canopy-terminal.patch",PINS[SOURCE+"/canopy-terminal.patch"])
            with tempfile.TemporaryDirectory(prefix="b02-canopy37-overlay-") as t:
                work=Path(t);tree=work/"tree";pf=work/"candidate.patch";pf.write_bytes(patch)
                f=tree/PRODUCT;f.parent.mkdir(parents=True);f.write_bytes(before);f.chmod(0o644)
                names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
                need(names=={PRODUCT},"exact single-path B02 delta")
                g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf))
                after=g.regular(f);need(stat.S_IMODE(f.lstat().st_mode)==0o644 and sha(after)==POST,"exact B02 postimage")
                need({str(x.relative_to(tree)) for x in tree.rglob("*") if x.is_file() or x.is_symlink()}==names,"exact patch output")
                tail=b"private struct CanopyFilm: UIViewRepresentable"
                need(before.count(tail)==after.count(tail)==1 and before.split(tail)[1]==after.split(tail)[1],"normal threshold timing and input source unchanged")
                g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf))
                need(g.regular(f)==before,"exact B02 reversal");final[PRODUCT]=after
            initial[PRODUCT]=PRE
            need(len(initial)==len(final)==37 and {n:sha(b) for n,b in final.items()}==finalmap,"exact all37")
            return initial,final
    return base,prior,old,Overlay(),finalmap,g,first,filelist,extractor
def verify_extract(path):
    p=Path(path);need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(p.read_bytes())==EXTRACT,"exact actual pure gate extract")
def source_check(root,ref,follow,extractor):
    _,final=follow.reconstruct(root,ref)
    with tempfile.TemporaryDirectory(prefix="b02-canopy37-source-") as t:
        p=Path(t)/"LibraryThreshold.swift";p.write_bytes(final[PRODUCT])
        out=Path(t)/"CanopyPlaybackGate.swift";out.write_bytes(extractor.render(p));verify_extract(out)
    print(CHECK,flush=True)
def host(root,prior,sdk,work):
    out=work/"CanopyPlaybackGate.swift";binary=work/"canopy-gate"
    if not prior.phase(root,work,"B02-gate-extract",[sys.executable,"-I","-B",root/SOURCE/"extract_gate.py","--source",root/PRODUCT,"--out",out],60):return False
    verify_extract(out)
    if not prior.phase(root,work,"B02-gate-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,out,root/SOURCE/"CanopyPlaybackGateChecks.swift","-o",binary],300):return False
    if not prior.phase(root,work,"B02-gate-fixture",[binary],120,HOST_MARKER):return False
    return (work/"B02-gate-fixture.log").read_text().splitlines()==[HOST_MARKER]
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
    with tempfile.TemporaryDirectory(prefix="b02-canopy37-host-") as t:
        work=Path(t);ok=False
        try:ok=host(root,prior,sdk,work)
        except Exception as error:print("PRIVATE_B02_HOST_FAILURE",repr(error),flush=True)
        print("B02_GATE_HOST","PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:
                report=app_report((work/"strict-app-execution.log").read_bytes())
                print("B02_EXACT37_INPUTS",json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:
                print("PRIVATE_B02_APP_AUDIT_FAILURE",repr(error),flush=True);app=False
        print("B02_STRICT_APP","PASS" if app else "FAIL",flush=True)
        need(ok and app,"new B02 host or strict app audit failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    base,prior,old,follow,finalmap,g,first,filelist,extractor=load(ROOT,a.ref)
    if a.mode=="check":source_check(ROOT,a.ref,follow,extractor)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=="app":base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
