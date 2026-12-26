"""Third batch actual two new Swift fixtures and strict app compile only."""
import argparse,hashlib,importlib.util,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/third-batch-compile-draft"
MARKER="THIRD_BATCH_NEW_FIXTURES_AND_STRICT_COMPILE_ONLY OK"
CHECK_SHA="279d59ae4d8b67073260c14f3d565fd5728864d2afb7c4c79162955cb098931a"
def module(ref):
    p=ROOT/DIR/"check.py"
    raw=sp.check_output(["git","--no-replace-objects","-C",str(ROOT),"show",ref+":"+DIR+"/check.py"],timeout=30)
    if p.is_symlink() or not p.is_file() or p.stat().st_nlink!=1 or hashlib.sha256(p.read_bytes()).hexdigest()!=CHECK_SHA or hashlib.sha256(raw).hexdigest()!=CHECK_SHA:raise RuntimeError("third checker drift")
    spec=importlib.util.spec_from_file_location("third_source_check",p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m
def aggregate(root,ref,prior,old,follow,m,g,first):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS",flush=True)
    checks=m["host_checks"]
    g.need([p["id"] for p in checks]==["E02-annotation","A06-appearance"],"two exact new Swift fixtures")
    results={}
    with tempfile.TemporaryDirectory(prefix="third-batch-host-") as t:
        work=Path(t)
        for plan in checks:
            name=plan["id"];binary=work/name
            try:
                cmp=prior.phase(root,work,name+"-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,*[root/p for p in plan["sources"]],"-o",binary],300)
                ok=cmp and prior.phase(root,work,name+"-fixture",[binary],120,plan["marker"])
            except Exception as error:
                print("PRIVATE_THIRD_HOST_FAILURE",name,repr(error),flush=True);ok=False
            results[name]=bool(ok);print("THIRD_HOST_FIXTURE",name,"PASS" if ok else "FAIL",flush=True)
        # Unchanged strict app/account/Metal/XcodeGen/plist/binary/SwiftFileList
        # audit after both independent fixture attempts, even a fixture failure.
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        print("THIRD_STRICT_APP","PASS" if app else "FAIL",flush=True)
        g.need(len(results)==2 and all(results.values()) and app,"third actual fixture or strict app audit failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    c=module(a.ref);prior,old,follow,m,g,first=c.load(ROOT,a.ref)
    if a.mode=="check":
        follow.reconstruct(ROOT,a.ref);c.source_checks(ROOT,m);print("THIRD_SOURCE_REGRESSIONS OK",flush=True)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print("THIRD_SOURCE_ONLY_34_PATHS OK",flush=True)
    elif a.mode=="app":prior.strict_app(ROOT,a.ref,old,follow,g,first)
    else:aggregate(ROOT,a.ref,prior,old,follow,m,g,first)
