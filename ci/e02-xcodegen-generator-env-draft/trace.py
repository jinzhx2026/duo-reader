"""Inert sequential host trace, not an OS network isolation mechanism."""
import hashlib, os, signal, subprocess as sp, sys
import time
DEADLINE=time.monotonic()+310
from pathlib import Path

phase="HOST"
try:
    root, control, work, archive = [Path(s).resolve(strict=True) for s in sys.argv[1:]]
    here=Path(__file__).resolve().parent
    need=lambda ok: None if ok else sys.exit("E02_LOCAL_TRACE_SCOPE_FAILED")
    need(len({root,control,work})==3 and not any(work.iterdir()) and work.stat().st_mode&0o077==0)
    need(hashlib.sha256(archive.read_bytes()).hexdigest()=="4d9e34b62172d645eed6457cac13fc222569974098ef4ee9c3368bedf0196806")
    phase="DEVELOPER"
    dev=Path("/Applications/Xcode_27.3.app/Contents/Developer").resolve(strict=True)
    need(str(dev) in ["/Applications/Xcode_27.3.app/Contents/Developer","/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer"])
    home=work/"home"; home.mkdir(mode=0o700)
    env=dict(PATH="/usr/bin:/bin:/usr/sbin:/sbin",TMPDIR=str(work), HOME=str(home),
             LANG="C",DEVELOPER_DIR=str(dev),GIT_TERMINAL_PROMPT="0",
             GIT_CONFIG_GLOBAL="/dev/null",GIT_CONFIG_SYSTEM="/dev/null",GIT_ALLOW_PROTOCOL="file")
    def call(stage,cap,argv,cwd=work,over=None):
        with (work/f"{stage}.log").open("x+b") as out:
            proc=sp.Popen([str(x) for x in argv],cwd=cwd,env=over or env,start_new_session=True,stdout=out,stderr=sp.STDOUT)
            try: rc=proc.wait(timeout=max(0.1,min(cap,DEADLINE-time.monotonic())))
            except sp.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL); proc.wait(); sys.exit("E02_LOCAL_TRACE_TIMEOUT_"+stage.upper())
            if rc: sys.exit("E02_LOCAL_TRACE_FAILED_"+stage.upper())
            if out.tell()>10_000_000: sys.exit("E02_LOCAL_TRACE_LOG_LIMIT")
            out.seek(0); return out.read().strip()
    g="/usr/bin/git"; x=dev/"usr/bin/xcodebuild"; xr="/usr/bin/xcrun"
    need(call("control-head",30,[g,"rev-parse","HEAD"],control)==b"568b90b2d6da719e215a4ddd68103bb761a08443")
    need(not call("control-clean",30,[g,"status","--porcelain","--untracked-files=all"],control))
    need(call("prepare",30,[sys.executable,"-I","-B",here.parent/"guard.py","prepare",root])==b"E02_APP_FULL_ORIGINAL_ONE_PATH_OK")
    phase="DEVELOPER"
    need(call("xcode",30,[x,"-version"])==b"Xcode 27.3\nBuild version 27C47")
    phase="SDK"
    need(call("sdk",30,[xr,"--sdk","iphonesimulator","--show-sdk-version"])==b"27.3")
    phase="ZIP_FETCH"
    package=work/"ZIPFoundation"; package.mkdir(mode=0o700)
    call("init",30,[g,"init","-q"],package)
    fetchenv=dict(env,GIT_ALLOW_PROTOCOL="https")
    pin="02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0"
    call("one-fetch",120,[g,"-c","credential.helper=","-c","http.followRedirects=false","fetch","-q","--depth=1","--no-tags",
                         "https://github.com/weichsel/ZIPFoundation.git",pin],package,fetchenv)
    need(call("pin",30,[g,"rev-parse","FETCH_HEAD"],package).decode()==pin)
    need(call("tree",30,[g,"rev-parse","FETCH_HEAD^{tree}"],package)==b"c9636773a59ac51af7aa84f4ec18f050f716a56a")
    call("checkout",30,[g,"checkout","-q","--detach","FETCH_HEAD"],package)
    phase="APP_VARIANT"
    need(call("spec",30,[sys.executable,"-I","-B",here/"make_spec.py",root,package])==b"E02_XCODEGEN_SCRATCH_LOCAL_PACKAGE_ONLY_OK")
    phase="ARCHIVE_EXTRACT"
    dist=work/"dist"; call("extract",60,["/usr/bin/ditto","-x","-k",archive,dist])
    gen=dist/"xcodegen/bin/xcodegen"
    need(b"2.46.0" in call("generator-version",30,[gen,"--version"]))
    # Same bounded synthetic navigator identity for both XcodeGen commands only.
    genenv=dict(env,USER="duo_build")
    phase="APP_CONTROL"
    call("control-generate-only",90,[gen,"generate","--spec","project.yml"],control,genenv)
    phase="APP_VARIANT"
    call("variant-generate-only",90,[gen,"generate","--spec","E02.scratch-local-spec.yml"],root,genenv)
    phase="PBX_GRAPH"
    for n, src in [("control",control),("variant",root)]:
        call(n+"-json",30,["/usr/bin/plutil","-convert","json","-o",work/(n+".json"),src/"DuoReader.xcodeproj/project.pbxproj"])
    for plist in ("Reader.plist","Share.plist"):
        need((root/"Config"/plist).read_bytes()==(control/"Config"/plist).read_bytes())
    need(call("pbx",30,[sys.executable,"-I","-B",here/"pbx_gate.py",work/"control.json",work/"variant.json",root,package])==b"E02_XCODEGEN_PBX_LOCAL_PACKAGE_ENVELOPE_ONLY_OK")
    print("E02_XCODEGEN_GENERATED_PAIR_AND_LOCAL_PACKAGE_SCOPE_OK")
    # Stop here: the build action is deliberately separate, to assert runner-level
    # egress scope and retain this generated pair under the same owned workspace.
except (SystemExit, OSError, ValueError, KeyError, UnicodeError, sp.SubprocessError):
    # Allowlisted phase only; never emit usernames, paths or child diagnostics.
    print("E02_XCODEGEN_"+phase+"_BLOCKED")
    sys.exit(1)
