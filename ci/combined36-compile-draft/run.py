"""Exact combined36 source, existing five host groups and strict app compile."""
import argparse,hashlib,importlib.util,subprocess as sp,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/combined36-compile-draft"
MARKER="COMBINED36_NEW_FIXTURES_AND_STRICT_COMPILE_ONLY OK"
COMBINED="ci/combined35-compile-draft/run.py"
COMBINED_CHECK="ci/combined35-compile-draft/check.py"
SUCCESSOR="ci/combined36-d04-consumer-draft/check.py"
PINS={
COMBINED:"19d5b0f81ff80fc7697ad143f4b2cc325fa1cf7e9c4a3b6580e9ab0db8f18fe8",
COMBINED_CHECK:"86581f0944f1df87f21260de91ebacf4caf3f8567a80ab040765daa52592c73a",
SUCCESSOR:"6ebbcf6fd26bd6535faaf3bcc545b92560fb62c8bac1f4727a8ff289ef8f9a38",
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def module(root,ref,path,name):
    p=root/path;raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+path],timeout=30)
    need(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(raw)==sha(p.read_bytes())==PINS[path],"reviewed predecessor module drift "+path)
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def load(root,ref):
    runner=module(root,ref,COMBINED,"combined35_runner")
    c=module(root,ref,COMBINED_CHECK,"combined35_checker")
    successor=module(root,ref,SUCCESSOR,"combined36_source_checker")
    third,prior,old35,follow35,m,g35,first=c.load(root,ref)
    old,follow,new,g=successor.load(root,ref)
    need(new["previous_combined35"]["initial"]==m["initial"] and new["previous_combined35"]["final"]==m["final"] and len(new["final"])==36,"exact combined36 predecessor")
    need(new["new_host_checks"]==[] and not new["diagnostic_fixture_included"],"no diagnostic/new host fixture")
    need([p["id"] for p in m["host_checks"]]==["E02-annotation","A06-appearance","A07-progress","D04-removal-focus","A03-rtl-offset"],"exact same five unrun host groups")
    return runner,c,third,prior,old,follow,m,new,g,first
def aggregate(root,ref,runner,c,prior,old,follow,m,g,first):
    # Reuse the reviewed combined35 host loop byte-for-byte. Its only
    # route/config changes are this process-local app subprocess path and
    # completion marker; all fixture plans remain exact and old10 not run.
    runner.DIR=DIR;runner.MARKER=MARKER
    runner.aggregate(root,ref,c,prior,old,follow,m,g,first)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    runner,c,third,prior,old,follow,m,new,g,first=load(ROOT,a.ref)
    if a.mode=="check":
        follow.reconstruct(ROOT,a.ref)
        c.source_checks(ROOT,a.ref,third,follow,m,g)
        print("COMBINED36_SOURCE_REGRESSIONS OK",flush=True)
    elif a.mode=="prepare":
        old.prepare(ROOT,a.ref,follow,g);print("COMBINED36_SOURCE_ONLY_OK",flush=True)
    elif a.mode=="app":
        # Immutable prior strict builder invokes actual one build and
        # full app/extension/XCTest/binary/SwiftFileList/two-plist audit
        # using the process-local complete 36-path overlay.
        prior.strict_app(ROOT,a.ref,old,follow,g,first)
    else:aggregate(ROOT,a.ref,runner,c,prior,old,follow,m,g,first)
