"""Superseding second-batch D07 identity gate; no weakened prior evidence."""
import argparse, hashlib, importlib.util, json, stat, subprocess as sp, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/d07-url-followup"
OLD="ci/second-batch-run-draft/compile.py"
OLD_SHA="f6a0ba57a1a1f7d7d2f30f04c298b8335c7ff2a3e8b7fa2877a4b99c5e25edeb"
PATCH_SHA="677b267d9a279bf3b6cc7f8bc09e8fbdbab922566fc179e8bdaab6c4a47340ee"
FIXTURE_SHA="a95d65a7c430380fb0354930c3da84c649a884501747bddf498899bebce79642"
RULES_SHA="954379756bec203aa4d9412bd463d1975069ce953d8cd03862423841b79e7766"
PRE={"DuoReader/CollectionStore.swift":"4178727b8231cda6ecb5b6ef6b8afe245fb670fec279357b01e385311641b87c","DuoReader/SourcePolicy.swift":"6e7e10c11e4f32899ec2fe84499bc66aa0ed92dd232299cd34b9ec80d2ab16d1"}
POST={"DuoReader/CollectionStore.swift":"ff6d78f72136a7354d05577388690abdf5b504c0bc4397a3d32b774aeeb4f4c3","DuoReader/SourcePolicy.swift":"698ebe5473d766944066d0341beddca434552353da2c76d1d6d102ad76de3c5a"}
FAIL="60e7d711eecbdf24f0679ab403d7603a3994dfe0"
MARKER="SECOND_BATCH_D07_IDENTITY_AND_STRICT_COMPILE_ONLY OK"
def load(root,ref):
    p=root/OLD;raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+OLD],timeout=30)
    if p.is_symlink() or not p.is_file() or p.stat().st_nlink!=1 or hashlib.sha256(raw).hexdigest()!=OLD_SHA or hashlib.sha256(p.read_bytes()).hexdigest()!=OLD_SHA:raise RuntimeError("previous exact compiler input drift")
    spec=importlib.util.spec_from_file_location("previous_second_run",p);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    base,m,g,first=old.imports(root,ref)
    g.git(root,"merge-base","--is-ancestor",FAIL,ref)
    g.source_input(root,ref,DIR+"/admission-key.patch",PATCH_SHA)
    g.source_input(root,ref,DIR+"/DownloadIdentityChecks.swift",FIXTURE_SHA)
    # The old manifest is never rewritten. Overlay exactly one ordered source
    # step and one replacement fixture plan, leaving the other eight identical.
    plan=m["additional_host_checks"][0]
    g.need(plan["id"]=="D07-permit" and plan["sources"]==["@RegionRules","ci/store-download-draft/DownloadLifecycleChecks.swift"],"exact D07 fixture predecessor")
    plan["sources"]=["@RegionRules",DIR+"/DownloadIdentityChecks.swift"]
    plan["success_marker"]="D07_SOURCE_DOWNLOAD_PERMIT_IDENTITY_CHECKS_OK"
    m["generated_extracts"]["RegionRules.swift"]=RULES_SHA
    class Followup:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=base.reconstruct(rr,rf,fixture_bytes=fixture_bytes)
            g.need(len(initial)==len(final)==30,"prior exact scope")
            patch=g.source_input(rr,rf,DIR+"/admission-key.patch",PATCH_SHA)
            g.source_input(rr,rf,DIR+"/DownloadIdentityChecks.swift",FIXTURE_SHA)
            with tempfile.TemporaryDirectory(prefix="d07-key-patch-") as t:
                work=Path(t);tree=work/"tree";tree.mkdir();p=work/"candidate.patch";p.write_bytes(patch)
                names={r.split(b"\t",2)[2].decode() for r in g.git(tree,"apply","--numstat","-z",str(p)).split(b"\0") if r}
                g.need(names==set(PRE)==set(POST),"followup scope")
                for n,want in PRE.items():
                    g.need(g.sha(final[n])==want,"ordered D07 preimage "+n)
                    target=tree/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(final[n]);target.chmod(0o644)
                g.git(tree,"apply","--check","--whitespace=error",str(p));g.git(tree,"apply","--whitespace=error",str(p))
                for n,want in POST.items():
                    target=tree/n;data=g.regular(target)
                    g.need(stat.S_IMODE(target.lstat().st_mode)==0o644 and g.sha(data)==want,"D07 postimage "+n)
                    final[n]=data
                g.need({str(p.relative_to(tree)) for p in tree.rglob("*") if p.is_file() or p.is_symlink()}==names,"followup exact output scope")
            return initial,final
        def verify_epub_fixtures(self,*a):return base.verify_epub_fixtures(*a)
    return old,Followup(),m,g,first
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("check","prepare","compile"));p.add_argument("--ref",required=True);a=p.parse_args()
    old,followup,m,g,first=load(ROOT,a.ref)
    if a.mode=="check":
        _,final=followup.reconstruct(ROOT,a.ref,fixture_bytes=True)
        src=final["DuoReader/SourcePolicy.swift"].decode().splitlines(keepends=True)
        g.need(sum(x.startswith("@MainActor") for x in src)==1,"unique rules boundary")
        end=next(i for i,x in enumerate(src) if x.startswith("@MainActor"))
        data=("import Foundation\n"+"".join(x for x in src[:end] if not x.startswith("import "))).encode()
        g.need(g.sha(data)==RULES_SHA,"corrected RegionRules")
        print("D07_IDENTITY_SOURCE_REGRESSIONS OK",flush=True)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,followup,g);print("D07_IDENTITY_SOURCE_ONLY OK",flush=True)
    else:
        print("PRIOR_D07_PERMIT_RUN 51972860854 FIXTURE_EQUALITY_FAILED",flush=True)
        old.compiler(ROOT,a.ref,followup,m,g,first)
        print(MARKER,flush=True)
