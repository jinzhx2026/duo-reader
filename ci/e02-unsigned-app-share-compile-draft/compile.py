"""Compile-only continuation of the exact Apple-verified E02 pair generation."""
import hashlib
import os
from pathlib import Path
import signal
import subprocess as sp
import sys
import time

TRACE_SHA = "b25390808d0a2ed2668fb1c3bef22f7685016b455de52d326b1d74b0a419a031"
PBX_SHA = "00c9692f4a72eacbe2c347084135060cfd25881c2d34bd2de88b7c281ad6fa49"
POST = "de6471f4c7f86cf2a2fae9c910ad3bfb003ecf1e66e42679de444999ea28b0d7"
PACKAGE = "02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0"
TREE = "c9636773a59ac51af7aa84f4ec18f050f716a56a"
GENERATED = b"E02_XCODEGEN_GENERATED_PAIR_AND_LOCAL_PACKAGE_SCOPE_OK"
# Bounded trace 310s + phase termination margin 30s + toolchain and Metal
# 30+30+45+60+60s + full compile 1200s + exact post-build audits.
OVERALL = 2100

def need(ok):
    if not ok: raise RuntimeError("gate")

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def inputs(derived, target):
    lists=list(derived.glob(f"Build/Intermediates.noindex/**/{target}.build/**/{target}.SwiftFileList"))
    need(len(lists)==1 and lists[0].is_file() and not lists[0].is_symlink())
    return [Path(x).resolve(strict=True) for x in lists[0].read_text().splitlines()]

def audit(derived, root):
    src=root/"DuoReader/SpreadReader.swift"
    app, share = inputs(derived,"DuoReader"), inputs(derived,"BookShare")
    need(app.count(src)==1 and src not in share)
    need(not any(p.name=="PrintedPageAdapterSupport.swift" for p in app+share))
    need((root/"Share/ShareViewController.swift") in share)
    need(not any(p.is_relative_to(root/"DuoReader") for p in share))
    appdir=derived/"Build/Products/Debug-iphonesimulator/DuoReader.app"
    products=[appdir/"DuoReader",appdir/"PlugIns/BookShare.appex/BookShare"]
    for p in products:
        need(p.is_file() and not p.is_symlink() and p.stat().st_size>0)
    return products

def main():
    phase="HOST"
    try:
        root,control,work,archive,trace = [Path(x).resolve(strict=True) for x in sys.argv[1:]]
        need(len({root,control,work})==3 and not any(work.iterdir()) and work.stat().st_mode&0o077==0)
        need(not root.is_relative_to(work) and not work.is_relative_to(root))
        need(not control.is_relative_to(work) and not work.is_relative_to(control))
        need(sha(trace)==TRACE_SHA and sha(trace.with_name("pbx_gate.py"))==PBX_SHA)
        dev=Path("/Applications/Xcode_27.3.app/Contents/Developer").resolve(strict=True)
        need(str(dev) in {"/Applications/Xcode_27.3.app/Contents/Developer","/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer"})
        cutoff=time.monotonic()+OVERALL
        logs=work.parent/"compile-stage-logs"; logs.mkdir(mode=0o700)
        home=logs/"home"; home.mkdir(mode=0o700)
        env=dict(PATH="/usr/bin:/bin:/usr/sbin:/sbin",HOME=str(home),TMPDIR=str(work),LANG="C",
                 DEVELOPER_DIR=str(dev),GIT_CONFIG_GLOBAL="/dev/null",GIT_CONFIG_SYSTEM="/dev/null",
                 GIT_ALLOW_PROTOCOL="file",GIT_TERMINAL_PROMPT="0")
        def run(name,cap,argv,cwd=work):
            need(time.monotonic()+cap<=cutoff)
            with (logs/f"{name}.log").open("x+b") as log:
                proc=sp.Popen([str(a) for a in argv],cwd=cwd,env=env,
                              stdout=log,stderr=sp.STDOUT,start_new_session=True)
                try: rc=proc.wait(timeout=cap)
                except sp.TimeoutExpired:
                    try: os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError: pass
                    proc.wait(timeout=5)
                    raise
                need(rc==0 and log.tell()<=10_000_000)
                log.seek(0)
                return log.read().strip()
        phase="PAIRED_GENERATION"
        # Trace has its own <=310s deadline and cleans up direct subcommands.
        # Caller must preserve the owned outer job cancellation boundary.
        need(run("generated",340,[sys.executable,"-I","-B",trace,root,control,work,archive])==GENERATED)
        print("E02_COMPILE_SAME_HOST_GENERATED_PAIR_OK")
        phase="LOCAL_GRAPH"
        appproject=root/"DuoReader.xcodeproj"
        pbx=appproject/"project.pbxproj"
        pbx_before=sha(pbx)
        package=work/"ZIPFoundation"
        g="/usr/bin/git"; xr="/usr/bin/xcrun"; x=dev/"usr/bin/xcodebuild"
        for name,args,value in [
            ("zip-head",["rev-parse","HEAD"],PACKAGE.encode()),
            ("zip-tree",["rev-parse","HEAD^{tree}"],TREE.encode()),
            ("zip-clean",["status","--porcelain","--untracked-files=all"],b""),
        ]: need(run(name,30,[g,*args],package)==value)
        need(sha(root/"DuoReader/SpreadReader.swift")==POST)
        need(run("live-json",30,["/usr/bin/plutil","-convert","json","-o",logs/"live.json",pbx])==b"")
        need(run("live-audit",30,[sys.executable,"-I","-B",trace.with_name("pbx_gate.py"),
              work/"control.json",logs/"live.json",root,package])==b"E02_XCODEGEN_PBX_LOCAL_PACKAGE_ENVELOPE_ONLY_OK")
        need(not list(appproject.rglob("Package.resolved")))
        print("E02_COMPILE_EXACT_LOCAL_GRAPH_OK")
        phase="TOOLCHAIN"
        need(run("xcode",30,[x,"-version"])==b"Xcode 27.3\nBuild version 27C47")
        sdk=dev/"Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk"
        need(Path(run("sdk-path",30,[xr,"--sdk","iphonesimulator","--show-sdk-path"]).decode()).resolve()==sdk.resolve(strict=True))
        phase="METAL"
        run("metal",45,[xr,"--sdk","iphonesimulator","metal","--version"])
        src=work/"probe.metal"
        src.write_text("#include <metal_stdlib>\nusing namespace metal;\nkernel void probe(device uint *v [[buffer(0)]]) { v[0]=1u; }\n")
        run("metal-compile",60,[xr,"--sdk","iphonesimulator","metal","-c","-target","air64-apple-ios27.3-simulator",src,"-o",work/"probe.air"])
        run("metal-link",60,[xr,"--sdk","iphonesimulator","metallib",work/"probe.air","-o",work/"probe.metallib"])
        phase="COMPILE"
        # Prospective reserve: full compile cap, four 30s audit commands, cleanup.
        need(time.monotonic()+1200+120+20<=cutoff)
        derived=work/"derived"; packages=work/"sourcepackages"
        run("app",1200,[x,"build","-quiet","-project",appproject,"-scheme","DuoReader",
             "-configuration","Debug","-sdk","iphonesimulator","-destination","generic/platform=iOS Simulator",
             "-derivedDataPath",derived,"-clonedSourcePackagesDirPath",packages,
             "-disableAutomaticPackageResolution","-skipPackageUpdates","-disablePackageRepositoryCache",
             "ARCHS=arm64","ONLY_ACTIVE_ARCH=NO","IPHONEOS_DEPLOYMENT_TARGET=27.3",
             "CODE_SIGNING_ALLOWED=NO","CODE_SIGNING_REQUIRED=NO"],root)
        print("E02_COMPILE_UNSIGNED_APP_BUILD_OK")
        phase="FILELISTS"
        for art in audit(derived,root):
            need(run("arch-"+art.name,30,[xr,"lipo","-archs",art])==b"arm64")
        need(run("zip-after",30,[g,"status","--porcelain","--untracked-files=all"],package)==b"")
        need(run("zip-head-after",30,[g,"rev-parse","HEAD"],package)==PACKAGE.encode())
        need(sha(pbx)==pbx_before and sha(root/"DuoReader/SpreadReader.swift")==POST)
        need(not list(appproject.rglob("Package.resolved")))
        for name in ("checkouts","repositories"):
            loc=packages/name
            need(not loc.exists() or (loc.is_dir() and not any(loc.iterdir())))
        print("E02_COMPILE_APP_SHARE_FILELIST_AND_PRODUCTS_OK")
    except (RuntimeError, OSError, ValueError, KeyError, sp.SubprocessError):
        print("E02_COMPILE_"+phase+"_BLOCKED")
        sys.exit(1)

if __name__=="__main__": main()
