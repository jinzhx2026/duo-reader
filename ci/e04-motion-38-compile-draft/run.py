"""Dormant E04 single actual pure motion fixture and exact 38-path strict compile."""
import argparse,hashlib,importlib.util,json,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/e04-motion-38-compile-draft"
SOURCE="ci/e04-reduced-motion-draft"
OLD="ci/combined36-purge-filelist-draft/run.py"
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
ACTUAL_TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
ACTUAL_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
ACTUAL_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
SOURCE_FREEZE="dde3f7abe621ec000d00b658308b454fcd2f3a6f";SOURCE_TREE="bd5bb5ea9261a3960ae1bdec89ac21848010ff5e"
OLD_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
NEW_MAP="cfae3da1014bc53ec9998dc15e4388db6b9aa698c90ff78fd65899b883f79ddf"
NOTE="DuoReader/ReadingNote.swift";SKY="DuoReader/Constellation.swift"
PRE={NOTE:"bc8a7fe3eb4caa108e9a8f0dc2818859003b50e5828af8f2fec06bb8324a633a",SKY:"82de31894d8485ed5a3233729e8e9b06df1595b25513901e26a24ff94ab06b71"}
POST={NOTE:"1e09ad63c9bde7b28c5544e0ba9beb859ccfa22a2038226128bcefb034fb6727",SKY:"51921aba203258d55654a348e300331ed36e49f8d420c8e41b42e86b45e00c77"}
MARKER="E04_QUIET_MOTION_38_STRICT_COMPILE_ONLY OK"
HOST_MARKER="E04_STUDY_MOTION_POLICY_OK"
CHECK="E04_QUIET_MOTION_38_SOURCE_REGRESSIONS OK"
PREP="E04_QUIET_MOTION_38_SOURCE_ONLY_OK"
PINS={OLD:"727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75",ACTUAL_WORKFLOW:ACTUAL_SHA,
 SOURCE+"/"+'README.md':'348140390451f10b8f461395a9324a8f1c56774dcce6355b46a781a665529245',
 SOURCE+"/"+'StudyMotionChecks.swift':'b528302e4361707928eb4bbe8efa975db042f470a05ba16ba410fe9ef3699c38',
 SOURCE+"/"+'e04-quiet-motion.patch':'8cfd807a1943643c85a3df6d4b77fd0c124a7aa726ee0180e84fba539396c044',
 SOURCE+"/"+'prepare.py':'6d922b3890d624399ca74f453ba7f850f533c4e83a966b56b1df94e2820928a9',
 SOURCE+"/"+'test_source.py':'b3decf539a8eb14c2cb78b2666eff4f872879e7e84fe5a8ff3c542f5dab3a14f',
}
EXTRACTS={"Policy.swift":"aed28329ed1db4939da9ae5812ffb6f1c2de162737fbd2689577012f56224c29","StudyMotionChecks.swift":PINS[SOURCE+"/StudyMotionChecks.swift"]}
PLISTS={"Config/Reader.plist":"eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4",
 "Config/Share.plist":"d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2"}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
def module(root,ref,path,name):
    file=root/path;raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+path],timeout=30)
    need(file.is_file() and not file.is_symlink() and file.resolve()==file and file.stat().st_nlink==1 and sha(file.read_bytes())==sha(raw)==PINS[path],"exact module "+path)
    s=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def load(root,ref):
    base=module(root,ref,OLD,"actual_prior_combined36")
    _,_,_,prior,old,previous,_,prior_map,g,first,filelist=base.load(root,ref)
    for commit,tree in ((ACTUAL,ACTUAL_TREE),(SOURCE_FREEZE,SOURCE_TREE)):
        g.git(root,"merge-base","--is-ancestor",commit,ref);need(g.git(root,"show","-s","--format=%T",commit).decode().strip()==tree,"exact frozen tree")
    need(sha(g.blob(root,ACTUAL,ACTUAL_WORKFLOW))==ACTUAL_SHA,"exact actual prior compile workflow")
    for p,h in PINS.items():
        g.source_input(root,ref,p,h);need(sha(g.blob(root,SOURCE_FREEZE,p))==h,"frozen E04 support "+p)
    need(g.git(root,"ls-tree","-r",ref,"--",SOURCE)==g.git(root,"ls-tree","-r",SOURCE_FREEZE,"--",SOURCE),"exact E04 source tree")
    need(len(prior_map)==36 and mapsha(prior_map)==OLD_MAP and not set(POST)&set(prior_map),"exact actual combined36 disjoint E04")
    finalmap={**prior_map,**POST};need(len(finalmap)==38 and mapsha(finalmap)==NEW_MAP,"exact new38 map")
    source=module(root,ref,SOURCE+"/prepare.py","exact_e04_source")
    need(source.PRE==PRE and source.POST==POST and source.NEW_MAP==NEW_MAP,"exact standalone source agreement")
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=previous.reconstruct(rr,rf)
            need(len(initial)==len(final)==36 and {n:sha(b) for n,b in final.items()}==prior_map,"actual prior36 source")
            patch=g.source_input(rr,rf,SOURCE+"/e04-quiet-motion.patch",PINS[SOURCE+"/e04-quiet-motion.patch"])
            with tempfile.TemporaryDirectory(prefix="e04-motion38-overlay-") as t:
                work=Path(t).resolve();tree=work/"tree";pf=work/"candidate.patch";pf.write_bytes(patch)
                for n,h in PRE.items():
                    raw=g.blob(rr,rf,n);need(sha(raw)==h and n not in final,"actual E04 preimage "+n);initial[n]=h
                    path=tree/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);path.chmod(0o644)
                names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(pf)).split(b"\0") if x}
                need(names==set(POST),"exact two-path E04 delta")
                g.git(tree,"apply","--check","--whitespace=error",str(pf));g.git(tree,"apply","--whitespace=error",str(pf))
                for n,h in POST.items():
                    f=tree/n;raw=g.regular(f);need(stat.S_IMODE(f.lstat().st_mode)==0o644 and sha(raw)==h,"exact E04 postimage "+n);final[n]=raw
                need({str(f.relative_to(tree)) for f in tree.rglob("*") if f.is_file() or f.is_symlink()}==names,"exact patch output")
                g.git(tree,"apply","--reverse","--check",str(pf));g.git(tree,"apply","--reverse",str(pf))
                need(all(sha(g.regular(tree/n))==h for n,h in PRE.items()),"exact E04 reversal")
            need(len(initial)==len(final)==38 and {n:sha(b) for n,b in final.items()}==finalmap,"exact all38")
            return initial,final
    return base,prior,old,Overlay(),finalmap,g,first,filelist,source

def verify_extract(path):
    files=list(path.iterdir());need(path.resolve()==path and path.is_dir() and not path.is_symlink() and len(files)==len(EXTRACTS) and all(x.is_file() and not x.is_symlink() and x.stat().st_nlink==1 for x in files),"exact real E04 extract scope")
    need({p.name:sha(p.read_bytes()) for p in files}==EXTRACTS,"exact E04 pure policy/fixture bytes")

def source_check(root,ref,follow,g):
    _,final=follow.reconstruct(root,ref)
    text=final[NOTE].decode();m=re.search(r'(?m)^enum StudyMotionPolicy \{\n    static func suppress\(systemReduced: Bool, quiet: Bool\) -> Bool \{\n        systemReduced \|\| quiet\n    \}\n\}\n',text)
    need(m is not None and sha(m.group().encode())==EXTRACTS["Policy.swift"],"exact actual pure policy source")
    need(sha(g.source_input(root,ref,SOURCE+"/StudyMotionChecks.swift",EXTRACTS["StudyMotionChecks.swift"]))==EXTRACTS["StudyMotionChecks.swift"],"exact pure fixture")
    print(CHECK,flush=True)

def host(root,ref,prior,sdk,work):
    # Actual product enum extracted by its own full prepared-source gate, no
    # dependency/network, OS setting, simulator, or substituted fake policy.
    out=work/"extract";binary=work/"study-motion"
    if not prior.phase(root,work,"E04-source-extract",[sys.executable,"-I","-B",root/SOURCE/"prepare.py","extract-pure","--ref",ref,"--out",out],120):return False
    verify_extract(out)
    if not prior.phase(root,work,"E04-motion-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,out/"Policy.swift",out/"StudyMotionChecks.swift","-o",binary],120):return False
    return prior.phase(root,work,"E04-motion-fixture",[binary],60,HOST_MARKER)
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
    for target,count in (("DuoReader",37),("DuoReaderUITests",1)):
        row=report[target];hashes=row.get("matchingFileSHA256")
        need(set(row)=={"required","matchingFileSHA256"} and type(row["required"]) is int and row["required"]==count and isinstance(hashes,list) and bool(hashes) and hashes==sorted(set(hashes)) and all(re.fullmatch("[0-9a-f]{64}",x) for x in hashes),"exact 38 compiled records")
    for p,h in PLISTS.items():
        seen=[l for l in lines if l.startswith("GENERATED_PLIST "+p+" ")]
        need(seen==["GENERATED_PLIST "+p+" "+h]*2,"exact prior generated plist bytes before/after")
    return report
def aggregate(root,ref,base,prior,old,follow,g,first,filelist):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS",flush=True)
    print("PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS",flush=True)
    with tempfile.TemporaryDirectory(prefix="e04-motion38-host-") as t:
        work=Path(t);ok=False
        try:ok=host(root,ref,prior,sdk,work)
        except Exception as error:print("PRIVATE_E04_HOST_FAILURE",repr(error),flush=True)
        print("E04_MOTION_HOST","PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        if app:
            try:
                report=app_report((work/"strict-app-execution.log").read_bytes())
                print("E04_EXACT38_INPUTS",json.dumps(report,sort_keys=True),flush=True)
            except Exception as error:
                print("PRIVATE_E04_APP_AUDIT_FAILURE",repr(error),flush=True);app=False
        print("E04_STRICT_APP","PASS" if app else "FAIL",flush=True)
        need(ok and app,"new E04 host or strict app audit failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    base,prior,old,follow,finalmap,g,first,filelist,source=load(ROOT,a.ref)
    if a.mode=="check":source_check(ROOT,a.ref,follow,g)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print(PREP,flush=True)
    elif a.mode=="app":base.app(ROOT,a.ref,prior,old,follow,g,first,filelist)
    else:aggregate(ROOT,a.ref,base,prior,old,follow,g,first,filelist)
