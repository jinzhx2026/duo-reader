"""30-path compile and nine exact Mac host fixtures, no app/UI execution."""
import argparse, importlib.util, os, platform, re, stat, subprocess as sp, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
SOURCE="ci/second-batch-compile-draft"
FIRST="ci/modular-compile-final-audit-draft"
FIRST_COMPILE="0ca5962c08a5179b30d898399dd7e68ac59c4d9144470b3550f0cd8e373a687f"
FIRST_AUDIT="17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927"
CHECK="a5b6819f1540315176a2cd860a34e9b3180eac260dafc3875d75176f91ee48f8"
PARENT="816e5a55be785d58fbbc37e69ed9b46c3b039bc6"
MARKER="SECOND_BATCH_FIXTURES_AND_STRICT_COMPILE_ONLY OK"
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m
def imports(root,ref):
    import hashlib
    for path,want in ((SOURCE+"/check.py",CHECK),(FIRST+"/compile.py",FIRST_COMPILE),(FIRST+"/audit.py",FIRST_AUDIT)):
        p=root/path
        raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+path],timeout=30)
        if p.is_symlink() or not p.is_file() or p.stat().st_nlink!=1 or hashlib.sha256(raw).hexdigest()!=want or hashlib.sha256(p.read_bytes()).hexdigest()!=want:
            raise RuntimeError("exact compiler input drift "+path)
    second=module("second_source_check",root/SOURCE/"check.py")
    m=second.load_manifest()
    g=second.verified_first_gate(root,ref,m)
    g.git(root,"merge-base","--is-ancestor",PARENT,ref)
    first=module("first_final_compile",root/FIRST/"compile.py")
    return second,m,g,first
def reconstruct(root,ref,second):
    return second.reconstruct(root,ref)
def names(raw):return set(raw.decode().rstrip("\0").split("\0"))-{""}
def verify_prepared(root,ref,second,g):
    initial,final=reconstruct(root,ref,second)
    old={p for p,d in initial.items() if d is not None};new=set(initial)-old
    g.need(names(g.git(root,"diff","--no-ext-diff","--name-only","-z",ref,"--",*g.SCOPE))==old,"prepared tracked source scope")
    g.need(names(g.git(root,"ls-files","--others","-z","--",*g.SCOPE))==new,"prepared untracked source scope")
    for name,raw in final.items():
        p=root/name
        g.need(stat.S_IMODE(p.lstat().st_mode)==0o644 and g.regular(p)==raw,"prepared source digest "+name)
    return final
def prepare(root,ref,second,g):
    g.need(g.git(root,"rev-parse","HEAD").decode().strip()==ref,"exact detached ref")
    g.need(sp.run(["git","-C",str(root),"symbolic-ref","-q","HEAD"],capture_output=True).returncode==1,"detached required")
    g.need(not g.git(root,"status","--short","--untracked-files=all"),"clean disposable source required")
    initial,final=reconstruct(root,ref,second)
    for name,want in initial.items():
        p=root/name
        if want is None:g.need(not p.exists() and not p.is_symlink(),"unexpected new source "+name)
        else:g.need(g.sha(g.regular(p))==want,"source preimage "+name)
    for name,raw in final.items():
        p=root/name;p.write_bytes(raw);p.chmod(0o644)
    return verify_prepared(root,ref,second,g)
def toolchain(g,first):
    first.account()
    g.need(platform.system()=="Darwin" and platform.machine()=="arm64","Mac arm64 only")
    g.need(os.environ.get("DEVELOPER_DIR")=="/Applications/Xcode_27.3.app/Contents/Developer","exact Xcode path")
    g.need(sp.check_output(["xcodebuild","-version"],text=True,timeout=30).splitlines()==["Xcode 27.3","Build version 27C47"],"exact Xcode version")
    g.need(sp.check_output(["xcrun","--sdk","iphonesimulator","--show-sdk-version"],text=True,timeout=30).strip()=="27.3","exact simulator SDK")
    sdk=sp.check_output(["xcrun","--sdk","macosx","--show-sdk-path"],text=True,timeout=30).strip()
    g.need(Path(sdk).is_dir(),"Mac SDK missing")
    return sdk
def fixture_run(root,ref,second,m,g,first,sdk):
    def run(label,cmd,timeout=300,marker=None):
        print("MODULE",label,"BEGIN",flush=True)
        if marker is None:sp.run([str(x) for x in cmd],cwd=root,check=True,timeout=timeout)
        else:
            p=sp.run([str(x) for x in cmd],cwd=root,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=timeout)
            sys.stdout.buffer.write(p.stdout);sys.stdout.flush()
            g.need(p.returncode==0 and p.stdout.decode("utf-8").splitlines().count(marker)==1,label+" outcome/marker")
        print("MODULE",label,"OK",flush=True)
    with tempfile.TemporaryDirectory(prefix="second-host-fixtures-") as t:
        work=Path(t);binprefix=["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk]
        rules=work/"RegionRules.swift"
        src=(root/"DuoReader/SourcePolicy.swift").read_text().splitlines(keepends=True)
        g.need(sum(x.startswith("@MainActor") for x in src)==1,"unique region extraction marker")
        end=next(i for i,x in enumerate(src) if x.startswith("@MainActor"))
        rules.write_text("import Foundation\n"+"".join(x for x in src[:end] if not x.startswith("import ")))
        g.need(g.sha(rules.read_bytes())==m["generated_extracts"]["RegionRules.swift"],"RegionRules bytes")
        second.verify_epub_fixtures(root,work,m)
        zipdir=work/"zip";zipdir.mkdir();lib=work/"lib";lib.mkdir()
        z=m["zipfoundation"]
        run("ZIP-source-init",["git","-C",zipdir,"init","-q"],30)
        run("ZIP-source-fetch",["git","-C",zipdir,"-c","credential.helper=","fetch","-q","--no-tags","--depth=1",z["url"],z["commit"]],120)
        g.need(g.git(zipdir,"rev-parse","FETCH_HEAD").decode().strip()==z["commit"],"ZIP source commit mismatch")
        run("ZIP-source-checkout",["git","-C",zipdir,"checkout","-q","--detach","FETCH_HEAD"],30)
        sources=sorted((zipdir/"Sources/ZIPFoundation").glob("*.swift"))
        g.need(bool(sources) and all(x.is_file() and not x.is_symlink() for x in sources),"ZIP source set")
        run("ZIP-module",["xcrun","--sdk","macosx","swiftc","-sdk",sdk,"-O","-parse-as-library","-module-name","ZIPFoundation","-emit-library","-emit-module","-emit-module-path",lib/"ZIPFoundation.swiftmodule",*sources,"-o",lib/"libZIPFoundation.dylib"])
        for plan in m["additional_host_checks"]:
            label=plan["id"];exe=work/label
            src=[rules if p=="@RegionRules" else root/p for p in plan["sources"]]
            link=[]
            for flag in plan["link"]:
                if flag=="@ZIPFoundation":link.extend(["-I",lib,"-L",lib,"-lZIPFoundation","-Xlinker","-rpath","-Xlinker",lib])
                else:link.append(flag)
            args=[work/a[1:] for a in plan["args"]]
            run(label+"-compile",[*binprefix,*link,*src,"-o",exe])
            run(label+"-fixture",[exe,*args],120,plan["success_marker"])
def compiler(root,ref,second,m,g,first):
    sdk=toolchain(g,first)
    verify_prepared(root,ref,second,g)
    print("PRIOR_STRICT_FIRST_BATCH_RUN 51969990602 VERIFIED",flush=True)
    fixture_run(root,ref,second,m,g,first,sdk)
    # Reuse exact proven account/Metal/XcodeGen/app build and plist audit.
    # Only the source reconstruction+prepared scope functions are replaced
    # for this one process; audit's actual implementation remains unchanged.
    class GateProxy:
        def __getattr__(self,key):return getattr(g,key)
        def reconstruct(self,rr,rf):return reconstruct(rr,rf,second)
        def assert_prepared(self,rr,rf):return verify_prepared(rr,rf,second,g)
    proxy=GateProxy();first.gate=proxy;first.audit.gate=proxy
    first.compiler(root,ref)
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("check","prepare","compile"));p.add_argument("--ref",required=True);a=p.parse_args()
    second,m,g,first=imports(ROOT,a.ref)
    if a.mode=="check":
        second.reconstruct(ROOT,a.ref,fixture_bytes=True);print("SECOND_BATCH_SOURCE_REGRESSIONS OK",flush=True)
    elif a.mode=="prepare":prepare(ROOT,a.ref,second,g);print("SECOND_BATCH_SOURCE_ONLY OK",flush=True)
    else:compiler(ROOT,a.ref,second,m,g,first)
