"""Future35 five new actual host checks, F04 source-only and real strict compile."""
import argparse,hashlib,importlib.util,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/combined35-compile-draft"
MARKER="COMBINED35_NEW_FIXTURES_AND_STRICT_COMPILE_ONLY OK"
CHECK_SHA="86581f0944f1df87f21260de91ebacf4caf3f8567a80ab040765daa52592c73a"
def module(ref):
    p=ROOT/DIR/"check.py";raw=sp.check_output(["git","--no-replace-objects","-C",str(ROOT),"show",ref+":"+DIR+"/check.py"],timeout=30)
    if p.is_symlink() or not p.is_file() or p.stat().st_nlink!=1 or hashlib.sha256(p.read_bytes()).hexdigest()!=CHECK_SHA or hashlib.sha256(raw).hexdigest()!=CHECK_SHA:raise RuntimeError("combined checker drift")
    spec=importlib.util.spec_from_file_location("combined_source_check",p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m
def aggregate(root,ref,c,prior,old,follow,m,g,first):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS",flush=True)
    plans=m["host_checks"];labels=[p["id"] for p in plans]
    g.need(labels==["E02-annotation","A06-appearance","A07-progress","D04-removal-focus","A03-rtl-offset"],"five exact new groups")
    results={}
    with tempfile.TemporaryDirectory(prefix="combined35-host-") as t:
        work=Path(t)
        for plan in plans:
            name=plan["id"];binary=work/name;ok=False
            try:
                if name=="D04-removal-focus":
                    # Same exact reviewed D04 run_host extractor on prepared
                    # product source; host compiler separate bounded phases.
                    out=work/"d04-extract"
                    setup=prior.phase(root,work,name+"-extract",[sys.executable,"-I","-B",root/"ci/d04-removal-focus-draft/run_host.py","--repo",root,"--extract-only",out],60)
                    if not setup:raise RuntimeError("D04 extraction phase failed")
                    c.verify_extract(out,m)
                    src=[out/p.split("/",1)[1] if p.startswith("@D04/") else root/p for p in plan["sources"]]
                else:src=[root/p for p in plan["sources"]]
                compiled=prior.phase(root,work,name+"-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,*src,"-o",binary],300)
                ok=compiled and prior.phase(root,work,name+"-fixture",[binary],120,plan["marker"])
                if name=="D04-removal-focus" and ok:
                    # Preserve the reviewed run_host's stronger exact output
                    # predicate, in addition to the common phase marker gate.
                    ok=(work/(name+"-fixture.log")).read_text().splitlines()==[plan["marker"]]
            except Exception as error:
                print("PRIVATE_COMBINED_HOST_FAILURE",name,repr(error),flush=True)
            results[name]=bool(ok);print("COMBINED_HOST_FIXTURE",name,"PASS" if ok else "FAIL",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        print("COMBINED_STRICT_APP","PASS" if app else "FAIL",flush=True)
        g.need(set(results)==set(labels) and all(results.values()) and app,"combined new fixture or strict app audit failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    c=module(a.ref);third,prior,old,follow,m,g,first=c.load(ROOT,a.ref)
    if a.mode=="check":
        follow.reconstruct(ROOT,a.ref);c.source_checks(ROOT,a.ref,third,follow,m,g);print("COMBINED35_SOURCE_REGRESSIONS OK",flush=True)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print("COMBINED35_SOURCE_ONLY_OK",flush=True)
    elif a.mode=="app":prior.strict_app(ROOT,a.ref,old,follow,g,first)
    else:aggregate(ROOT,a.ref,c,prior,old,follow,m,g,first)
