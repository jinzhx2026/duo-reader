"""One real compile and exact post-generator/final product audit; no UI."""
import argparse, getpass, importlib.util, os, platform, pwd, re, subprocess as sp, sys
from pathlib import Path
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/"ci/modular-compile-gate-draft"))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import gate, audit
def account():
    user=os.environ.get("USER","")
    gate.need(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,63}",user) is not None,"invalid runner account")
    gate.need(user==os.environ.get("LOGNAME") and user==pwd.getpwuid(os.geteuid()).pw_name and user==getpass.getuser(),"runner account mismatch")
    gate.need(not any(os.environ.get(k) for k in ("GH_TOKEN","GITHUB_TOKEN","ACTIONS_RUNTIME_TOKEN","GITHUB_ENV","GITHUB_OUTPUT","GITHUB_STEP_SUMMARY")),"unexpected inherited CI environment")
def compiler(root,ref):
    gate.need(platform.system()=="Darwin" and platform.machine()=="arm64","Mac arm64 only; no native claim on Linux")
    gate.need(os.environ.get("DEVELOPER_DIR")=="/Applications/Xcode_27.3.app/Contents/Developer","exact Xcode path")
    v=sp.check_output(["xcodebuild","-version"],text=True,timeout=30).splitlines()
    sdk=sp.check_output(["xcrun","--sdk","iphonesimulator","--show-sdk-version"],text=True,timeout=30).strip()
    gate.need(v==["Xcode 27.3","Build version 27C47"] and sdk=="27.3","exact toolchain")
    changed=gate.assert_prepared(root,ref)
    print("PRIOR_FROZEN_FIXTURES_RUN 51965052189 E06 D05 D06 B08 C-audio D10-helper D10-plan shared-reader",flush=True)
    print("PRIOR_COLLECTION_FIXTURE_RUN 51966622768 shared-collection-compile shared-collection-fixture catalog-local-url-shape",flush=True)
    print("PRIOR_APP_COMPILE_RUN 51969047516 APP-COMPILE-OK final-source-scope-failed",flush=True)
    # Existing known compile setup only: no runtime provisioning or app launch.
    spec=importlib.util.spec_from_file_location("known_compile",root/"ci/compile_inner_ticks.py")
    c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
    # The historical helper deliberately sends tool stdout/stderr to DEVNULL.
    # Reuse its exact commands while preserving diagnostics in this job's
    # private encrypted-only compiler log; do not edit historical helper.
    def logged_inner_run(*cmd,read=False,data=None,optional=False):
        result=sp.run(cmd,input=data,stdout=sp.PIPE if read else None,stderr=None,
                      check=not optional,close_fds=True,timeout=600)
        return result.stdout.decode().strip() if read else result.returncode==0
    c.run=logged_inner_run
    print("MODULE HOST-TOOLCHAIN BEGIN",flush=True)
    c.xcode();c.metal();c.generator_fetch();c.generator_install();c.generate()
    print("MODULE HOST-TOOLCHAIN OK",flush=True)
    print("MODULE GENERATED-SCOPE BEGIN",flush=True)
    generated=audit.verify(root,ref)
    print("MODULE GENERATED-SCOPE OK",flush=True)
    # Exactly one app/extension/XCTest compilation (no test action).
    print("MODULE APP-COMPILE BEGIN",flush=True)
    c.build()
    derived=root.parent/"derived"
    products=derived/"Build/Products/Debug-iphonesimulator"
    app=products/"DuoReader.app"
    for path in (app/"DuoReader",app/"PlugIns/BookShare.appex/BookShare"):
        gate.need(path.is_file() and path.stat().st_size>0,"missing compiled product "+str(path))
    gate.need(any(p.is_file() and p.stat().st_size>0 for p in products.rglob("DuoReaderUITests.xctest/DuoReaderUITests")),"missing compiled XCTest bundle")
    inter=derived/"Build/Intermediates.noindex"
    for target,prefix in (("DuoReader","DuoReader/"),("DuoReaderUITests","DuoReaderUITests/")):
        files=[str((root/p).resolve()) for p in changed if p.startswith(prefix)]
        lists=list(inter.rglob(target+".build/Objects-normal/arm64/*.SwiftFileList"))
        gate.need(any(all(p in f.read_text() for p in files) for f in lists),"missing candidate compiler inputs "+target)
    print("MODULE APP-COMPILE OK",flush=True)
    print("MODULE SOURCE-AND-GENERATED-AUDIT BEGIN",flush=True)
    audit.verify(root,ref,generated)
    print("MODULE SOURCE-AND-GENERATED-AUDIT OK",flush=True)
    print("FOLLOWUP_FINAL_SCOPE_AND_APP_COMPILE_ONLY OK",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--ref",required=True);a=p.parse_args();account();compiler(ROOT,a.ref)
