"""D07 actual filesystem capability and aggregate independent Mac checks."""
import argparse, hashlib, importlib.util, os, signal, stat, subprocess as sp, sys, tempfile, time
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/d07-capability-followup"
PRIOR="ci/d07-url-followup/followup.py"
PRIOR_SHA="c8e05b23135f2826cfab16f16ffbe48bded1705a911d4a246993b1a4d06dbff5"
FAIL="3c618a33adcf21be2199cba5859e5215dbb98fe1"
PATCH_SHA="1a298e27cd3a7905c8841a2665ad26775e71a5cbc40b950fee3b06372c1b4599"
FIXTURE_SHA="2c8494f0c65303c92630f74fab1156bbd9cc0cb1512033464b2a4f01b9581fa4"
RULES_SHA="35cdc1789bf707615fca42de4d85b1520dd77bc5b4d22ba085e964f837a4dcf1"
PRE="698ebe5473d766944066d0341beddca434552353da2c76d1d6d102ad76de3c5a"
POST="c1f1f8463ee545b8435d58394fc1d5d6bba4d92ca4527f5b8535f340da7637d4"
NAME="DuoReader/SourcePolicy.swift"
MARKER="SECOND_BATCH_CAPABILITY_ALL_FIXTURES_AND_STRICT_COMPILE_OK"
APP_MARKER="SECOND_BATCH_CAPABILITY_STRICT_APP_ONLY OK"
PHASE_LIMIT=4<<20
def load(root,ref):
    raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+PRIOR],timeout=30)
    p=root/PRIOR
    if p.is_symlink() or not p.is_file() or p.stat().st_nlink!=1 or hashlib.sha256(raw).hexdigest()!=PRIOR_SHA or hashlib.sha256(p.read_bytes()).hexdigest()!=PRIOR_SHA:
        raise RuntimeError("prior D07 runner drift")
    spec=importlib.util.spec_from_file_location("previous_d07_followup",p);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    old,base,m,g,first=prior.load(root,ref)
    g.git(root,"merge-base","--is-ancestor",FAIL,ref)
    g.source_input(root,ref,DIR+"/filesystem-key.patch",PATCH_SHA)
    g.source_input(root,ref,DIR+"/DownloadCapabilityChecks.swift",FIXTURE_SHA)
    plan=m["additional_host_checks"][0]
    g.need(plan["id"]=="D07-permit" and plan["sources"]==["@RegionRules","ci/d07-url-followup/DownloadIdentityChecks.swift"],"exact predecessor fixture")
    plan["sources"]=["@RegionRules",DIR+"/DownloadCapabilityChecks.swift"]
    plan["success_marker"]="D07_SOURCE_DOWNLOAD_PERMIT_CAPABILITY_CHECKS_OK"
    m["generated_extracts"]["RegionRules.swift"]=RULES_SHA
    class Capability:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=base.reconstruct(rr,rf,fixture_bytes=fixture_bytes)
            g.need(len(initial)==len(final)==30 and g.sha(final[NAME])==PRE,"ordered source preimage")
            patch=g.source_input(rr,rf,DIR+"/filesystem-key.patch",PATCH_SHA)
            g.source_input(rr,rf,DIR+"/DownloadCapabilityChecks.swift",FIXTURE_SHA)
            with tempfile.TemporaryDirectory(prefix="d07-capability-") as t:
                work=Path(t);tree=work/"tree";tree.mkdir();p=work/"candidate.patch";p.write_bytes(patch)
                r=g.git(tree,"apply","--numstat","-z",str(p))
                g.need({x.split(b"\t",2)[2].decode() for x in r.split(b"\0") if x}=={NAME},"one path followup")
                path=tree/NAME;path.parent.mkdir();path.write_bytes(final[NAME]);path.chmod(0o644)
                g.git(tree,"apply","--check","--whitespace=error",str(p));g.git(tree,"apply","--whitespace=error",str(p))
                data=g.regular(path)
                g.need(stat.S_IMODE(path.lstat().st_mode)==0o644 and g.sha(data)==POST,"exact new postimage")
                g.need({str(f.relative_to(tree)) for f in tree.rglob("*") if f.is_file() or f.is_symlink()}=={NAME},"exact output")
                final[NAME]=data
            return initial,final
        def verify_epub_fixtures(self,*a):return base.verify_epub_fixtures(*a)
    return old,Capability(),m,g,first
def rules_bytes(source):
    lines=source.decode().splitlines(keepends=True)
    if sum(x.startswith("@MainActor") for x in lines)!=1:raise RuntimeError("region extraction boundary")
    end=next(i for i,x in enumerate(lines) if x.startswith("@MainActor"))
    data=("import Foundation\n"+"".join(x for x in lines[:end] if not x.startswith("import "))).encode()
    if hashlib.sha256(data).hexdigest()!=RULES_SHA:raise RuntimeError("corrected RegionRules drift")
    return data
def stop_owned(proc):
    # Only signal a still-live leader of our own new session; no arbitrary
    # process IDs or unrelated groups. Nested detached descendants may survive.
    if proc.poll() is not None:return
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:return
    try:proc.wait(timeout=5)
    except sp.TimeoutExpired:
        if proc.poll() is None:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
        try:proc.wait(timeout=5)
        except sp.TimeoutExpired:pass
def phase(root,work,label,cmd,timeout=300,marker=None,max_output=PHASE_LIMIT):
    print("MODULE",label,"BEGIN",flush=True)
    log=work/(label+".log");reason=None;proc=None
    try:
        with log.open("xb") as out:
            proc=sp.Popen([str(x) for x in cmd],cwd=root,stdout=out,stderr=sp.STDOUT,start_new_session=True)
            deadline=time.monotonic()+timeout
            while proc.poll() is None:
                if time.monotonic()>=deadline:reason="timeout";break
                if log.stat().st_size>max_output:reason="diagnostic capacity";break
                time.sleep(.10)
            if reason:stop_owned(proc)
    except (OSError,sp.SubprocessError) as error:
        reason=type(error).__name__
        if proc is not None:stop_owned(proc)
    if log.exists():
        size=log.stat().st_size
        with log.open("rb") as f:
            if size<=max_output:data=f.read(max_output)
            else:
                data=f.read(max_output//2)+b"\n[phase log bounded]\n"
                f.seek(-max_output//2,2);data+=f.read(max_output//2)
                reason=reason or "diagnostic capacity"
        sys.stdout.buffer.write(data);sys.stdout.flush()
    else:data=b""
    ok=reason is None and proc is not None and proc.returncode==0 and (marker is None or data.decode("utf-8",errors="replace").splitlines().count(marker)==1)
    if not ok:print("PRIVATE_PHASE_FAILURE",label,reason or "exit/marker",flush=True)
    if ok:print("MODULE",label,"OK",flush=True)
    return ok
def run_groups(plans,prepare_zip,execute,report):
    """No fail-fast; ZIP dependency failure blocks exactly EPUB plans."""
    results={};zip_ok=None
    for plan in plans:
        label=plan["id"]
        if "@ZIPFoundation" in plan["link"]:
            if zip_ok is None:
                try:zip_ok=bool(prepare_zip())
                except Exception as error:
                    print("PRIVATE_ZIP_SETUP_FAILURE",repr(error),flush=True);zip_ok=False
            if not zip_ok:results[label]="BLOCKED";report(label,"BLOCKED");continue
        try:
            compiled=execute(plan,"compile")
            ran=execute(plan,"fixture") if compiled else False
            status="PASS" if compiled and ran else "FAIL"
        except Exception as error:
            print("PRIVATE_GROUP_FAILURE",label,repr(error),flush=True);status="FAIL"
        results[label]=status;report(label,status)
    return results
def fixtures(root,ref,follow,m,g,sdk,work):
    rules=work/"RegionRules.swift";rules.write_bytes(rules_bytes((root/NAME).read_bytes()))
    lib=work/"lib"
    def prepare_zip():
        follow.verify_epub_fixtures(root,work,m)
        z=work/"zip";z.mkdir();lib.mkdir()
        pin=m["zipfoundation"]
        if not phase(root,work,"ZIP-source-init",["git","-C",z,"init","-q"],30):return False
        if not phase(root,work,"ZIP-source-fetch",["git","-C",z,"-c","credential.helper=","fetch","-q","--no-tags","--depth=1",pin["url"],pin["commit"]],120):return False
        g.need(g.git(z,"rev-parse","FETCH_HEAD").decode().strip()==pin["commit"],"ZIP pin")
        if not phase(root,work,"ZIP-source-checkout",["git","-C",z,"checkout","-q","--detach","FETCH_HEAD"],30):return False
        files=sorted((z/"Sources/ZIPFoundation").glob("*.swift"))
        g.need(bool(files) and all(x.is_file() and not x.is_symlink() for x in files),"ZIP source set")
        return phase(root,work,"ZIP-module",["xcrun","--sdk","macosx","swiftc","-sdk",sdk,"-O","-parse-as-library","-module-name","ZIPFoundation","-emit-library","-emit-module","-emit-module-path",lib/"ZIPFoundation.swiftmodule",*files,"-o",lib/"libZIPFoundation.dylib"])
    def execute(plan,kind):
        label=plan["id"];exe=work/label
        if kind=="fixture":
            return phase(root,work,label+"-fixture",[exe,*[work/a[1:] for a in plan["args"]]],120,plan["success_marker"])
        src=[rules if p=="@RegionRules" else root/p for p in plan["sources"]]
        link=[]
        for flag in plan["link"]:
            if flag=="@ZIPFoundation":link.extend(["-I",lib,"-L",lib,"-lZIPFoundation","-Xlinker","-rpath","-Xlinker",lib])
            else:link.append(flag)
        return phase(root,work,label+"-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,*link,*src,"-o",exe])
    return run_groups(m["additional_host_checks"],prepare_zip,execute,lambda label,status:print("HOST_FIXTURE",label,status,flush=True))
def strict_app(root,ref,old,follow,g,first):
    old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    class GateProxy:
        def __getattr__(self,key):return getattr(g,key)
        def reconstruct(self,rr,rf):return follow.reconstruct(rr,rf)
        def assert_prepared(self,rr,rf):return old.verify_prepared(rr,rf,follow,g)
    proxy=GateProxy();first.gate=proxy;first.audit.gate=proxy
    first.compiler(root,ref)
    print(APP_MARKER,flush=True)
def aggregate(root,ref,old,follow,m,g,first):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_D07_CAPABILITY_RUN 51974256275 CANONICAL_STRING_FIXTURE_FAILED",flush=True)
    labels=[p["id"] for p in m["additional_host_checks"]]
    g.need(len(labels)==9 and len(set(labels))==9,"nine unique fixture groups")
    with tempfile.TemporaryDirectory(prefix="second-capability-aggregate-") as t:
        work=Path(t)
        results=fixtures(root,ref,follow,m,g,sdk,work)
        # Even fixture failure must not prevent independent exact app compile.
        app=phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,APP_MARKER,32<<20)
        print("STRICT_APP","PASS" if app else "FAIL",flush=True)
        g.need(set(results)==set(labels) and all(results[x]=="PASS" for x in labels) and app,"required independent fixtures or strict app audit failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    old,follow,m,g,first=load(ROOT,a.ref)
    if a.mode=="check":
        _,final=follow.reconstruct(ROOT,a.ref,fixture_bytes=True);rules_bytes(final[NAME]);print("D07_CAPABILITY_SOURCE_REGRESSIONS OK",flush=True)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print("D07_CAPABILITY_SOURCE_ONLY OK",flush=True)
    elif a.mode=="app":strict_app(ROOT,a.ref,old,follow,g,first)
    else:aggregate(ROOT,a.ref,old,follow,m,g,first)
