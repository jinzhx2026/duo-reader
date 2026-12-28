"""Dormant signed generic build stage only. No CLI, device or workflow."""
import math
import os
from pathlib import Path
import platform
import re
import sys
import time
import scope as s

DEV=Path("/Applications/Xcode_27.3.app/Contents/Developer")
XCODEGEN_SHA="4d9e34b62172d645eed6457cac13fc222569974098ef4ee9c3368bedf0196806"
METAL=b"#include <metal_stdlib>\nusing namespace metal;\nkernel void probe(device uint *v [[buffer(0)]]) { v[0]=1u; }\n"
STREAM=1<<20
def commands(root,work,archive,derived,signature_seconds):
    s.need(type(signature_seconds) is int and signature_seconds>0,"unproved signature command cap")
    x=str(DEV/"usr/bin/xcodebuild");xr="/usr/bin/xcrun"
    gen=work/"xcodegen-dist/xcodegen/bin/xcodegen"
    return [
        ("xcode",30,[x,"-version"],work),
        ("sdk-path",30,[xr,"--sdk","iphonesimulator","--show-sdk-path"],work),
        ("sdk-version",30,[xr,"--sdk","iphonesimulator","--show-sdk-version"],work),
        ("swift-version",30,[xr,"--sdk","iphonesimulator","swiftc","--version"],work),
        ("metal-probe",45,[xr,"--sdk","iphonesimulator","metal","--version"],work),
        ("metal-compile",60,[xr,"--sdk","iphonesimulator","metal","-c","-target","air64-apple-ios27.3-simulator",str(work/"probe.metal"),"-o",str(work/"probe.air")],work),
        ("metal-link",60,[xr,"--sdk","iphonesimulator","metallib",str(work/"probe.air"),"-o",str(work/"probe.metallib")],work),
        ("unzip",60,["/usr/bin/ditto","-x","-k",str(archive),str(work/"xcodegen-dist")],work),
        ("version",30,[str(gen),"--version"],work),
        ("generate",90,[str(gen),"generate","--spec","project.yml"],root),
        ("build",1200,[x,"build-for-testing","-quiet","-project","DuoReader.xcodeproj","-scheme","DuoReader","-configuration","Debug","-sdk","iphonesimulator","-destination","generic/platform=iOS Simulator","-derivedDataPath",str(derived),"ARCHS=arm64","ONLY_ACTIVE_ARCH=NO","IPHONEOS_DEPLOYMENT_TARGET=27.3","CODE_SIGNING_ALLOWED=YES","CODE_SIGN_IDENTITY=-","DUO_HINGE_FLAG=HAS_XCUI_HINGE SHELF76"],root),
    ]
def audit_commands(prior,derived,signature_seconds):
    out=[]
    for kind,(bundle,bid,exe) in prior.BUNDLES.items():
        p=derived/bundle
        out.extend([
            ("arch-"+kind,30,["/usr/bin/xcrun","lipo","-archs",str(p/exe)],derived),
            ("verify-"+kind,signature_seconds,["/usr/bin/codesign","--verify","--strict",str(p)],derived),
            ("display-"+kind,signature_seconds,["/usr/bin/codesign","-d","--verbose=4",str(p)],derived),
            ("entitlements-"+kind,signature_seconds,["/usr/bin/codesign","-d","--entitlements",":-",str(p)],derived)])
    return out
class Clock:
    def __init__(self,origin,deadline,plan,*,audit_reserve,transfer_reserve):
        s.need(type(origin) in (int,float) and type(deadline) in (int,float) and math.isfinite(origin) and math.isfinite(deadline) and 0<deadline-origin<=7200,"single absolute build-stage deadline")
        s.need(all(type(x) is int and x>0 for x in (audit_reserve,transfer_reserve)),"unproved audit or transfer reserve")
        s.need(len(set(n for n,*_ in plan))==len(plan),"duplicate command labels")
        self.origin,self.deadline,self.plan,self.index=origin,deadline,tuple(plan),0
        self.audit_reserve,self.transfer_reserve=audit_reserve,transfer_reserve
        self.last=origin
    def reserve(self,now):
        s.need(type(now) in (int,float) and math.isfinite(now) and self.last<=now<=self.deadline,"absolute clock")
        self.last=now
        remaining=sum(row[1]+2 for row in self.plan[self.index:])+self.audit_reserve+self.transfer_reserve
        s.need(self.deadline-now>=remaining,"insufficient full original command/reap/audit/transfer reserve")
        return self.deadline
    def next(self,label,now):
        self.reserve(now);s.need(self.index<len(self.plan) and self.plan[self.index][0]==label,"exact command order")
        row=self.plan[self.index];self.index+=1
        cutoff=self.deadline-sum(x[1]+2 for x in self.plan[self.index:])-self.audit_reserve-self.transfer_reserve
        return row,cutoff
    def finish(self,now):
        s.need(self.index==len(self.plan) and self.last<=now<=self.deadline-self.transfer_reserve,"build audit incomplete or missed reserve")
def run(repo,root,work,archive,derived,*,origin,deadline,signature_seconds,audit_reserve,transfer_reserve):
    """Dormant precreate build only; reviewed positive new signature/audit/transfer
    caps mandatory. Exact source prepare and archive fetch are prior bounded
    phases of same job. No installation, create, simctl, XCTest or raw publication.
    """
    s.need(platform.system()=="Darwin" and platform.machine()=="arm64","exact native host")
    repo,root,work,archive,derived=map(Path,(repo,root,work,archive,derived))
    _,prior,_,_,owned=s.modules(repo)
    root=owned._work(root);work=owned._work(work)
    s.need(not any(work.iterdir()) and not derived.exists() and derived.parent==work
           and not root.is_relative_to(work) and not work.is_relative_to(root),"fresh disjoint build scratch")
    m=s.source(repo)[1];s.source_guard(repo,root,m)
    s.need(sha_archive(owned,archive)==XCODEGEN_SHA,"exact generator archive")
    plan=commands(root,work,archive,derived,signature_seconds)+audit_commands(prior,derived,signature_seconds)
    clock=Clock(origin,deadline,plan,audit_reserve=audit_reserve,transfer_reserve=transfer_reserve)
    clock.reserve(time.monotonic())
    env=owned._env(work);ledger=[]
    def call(label):
        (name,seconds,argv,cwd),cutoff=clock.next(label,time.monotonic())
        a,b=owned._run(argv,cwd,env,timeout=seconds,stage_deadline=cutoff,stdout_cap=STREAM,stderr_cap=STREAM)
        ledger.append(dict(label=name,stdoutSHA256=s.sha(a),stderrSHA256=s.sha(b),status=0))
        return a,b
    s.need(call("xcode")[0].strip()==b"Xcode 27.3\nBuild version 27C47","exact Xcode build")
    sdk=call("sdk-path")[0].decode("utf8","strict").strip()
    dev=DEV.resolve(strict=True)
    s.need(str(dev) in (str(DEV),"/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer") and sdk==str(dev/"Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk"),"exact simulator SDK")
    s.need(call("sdk-version")[0].strip()==b"27.3","exact SDK version")
    swift=call("swift-version")[0].decode("utf8","strict").strip()
    s.need(swift.startswith("Apple Swift version ") and any(re.fullmatch(r"Target: arm64-apple-macosx[0-9.]+",l) for l in swift.splitlines()),"actual Apple arm64 Swift")
    a,b=call("metal-probe")
    lines=(a+b"\n"+b).decode("utf8","strict").splitlines()
    s.need(any(re.fullmatch(r"Apple (?:metal|LLVM) version [0-9][^\r\n]*",l.strip(),re.I) for l in lines) and not any("missing Metal Toolchain" in l for l in lines),"exact ready Metal; no automatic install in stage")
    with (work/"probe.metal").open("xb") as f:f.write(METAL)
    call("metal-compile");call("metal-link")
    metal_sha=s.sha(owned.regular(work/"probe.metallib",1<<20))
    call("unzip");s.need(sha_archive(owned,archive)==XCODEGEN_SHA,"generator archive changed")
    gen=work/"xcodegen-dist/xcodegen/bin/xcodegen"
    s.need((work/"xcodegen-dist/xcodegen/share/xcodegen/SettingPresets/Platforms/iOS.yml").is_file(),"exact generator layout")
    generator_sha=s.sha(owned.regular(gen,64<<20,execute=True))
    s.need(re.fullmatch(rb"(?:Version: )?2\.46\.0",call("version")[0].strip()),"exact generator version")
    call("generate");s.need(s.sha(owned.regular(gen,64<<20,execute=True))==generator_sha,"generator executable changed")
    before=s.generated(repo,root,m)
    call("build")
    after=s.generated(repo,root,m);s.need(before==after,"generated build drift")
    files=s.filelists(repo,root,derived,m);art=s.artifacts(repo,derived);signed={}
    for kind,(_,bid,_) in prior.BUNDLES.items():
        s.need(call("arch-"+kind)[0].strip()==b"arm64","actual arm64 architecture")
        call("verify-"+kind);a,b=call("display-"+kind);s.need(not a,"unexpected codesign display stdout")
        ent,err=call("entitlements-"+kind)
        signed[kind]=s.signature(kind,bid,b,ent)
    s.need(s.artifacts(repo,derived)==art and s.generated(repo,root,m)==after and s.filelists(repo,root,derived,m)==files,"compiled artifacts changed")
    clock.finish(time.monotonic())
    return dict(scope="precreate-signed-generic-build-only",sourceMapSHA256=s.POSTMAP,generatedBefore=before,
                generatedAfter=after,filelists=files,artifacts=art,signatures=signed,metalSHA256=metal_sha,
                generatorSHA256=generator_sha,commands=ledger,deviceCreated=False,appInstalled=False,nativeTest=False,visual="not-evaluated")
def sha_archive(owned,path):
    return s.sha(owned.regular(path,60_000_000))
