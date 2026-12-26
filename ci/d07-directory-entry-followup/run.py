"""Combined final D07 actual-directory-entry and E06 pure boundary aggregate."""
import argparse, hashlib, importlib.util, stat, subprocess as sp, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
DIR="ci/d07-directory-entry-followup"
E06="ci/chapter-suggestions-utf16-boundaries-draft"
PRIOR="ci/d07-capability-followup/run.py"
PRIOR_SHA="5fd2e43034dc6136f4beb0f9a4367798b644189c51d877ba69ac0d49852fbdea"
FAIL="b3ad938dc1978f110277209fa1833790e3e6681b"
PATCH_SHA="40b7fe26506d06f77197411880974faae5857fe909dc8a308bc8d92820fb748d"
FIXTURE_SHA="42a5f96631013c12ec61b1748e29bfeb306b8e68ae469a2c111bd1d3ae102d01"
RULES_SHA="954d0df75e676a8233e47a4e020c1a44bfd3dfc1a283177afd887d4aa0a08dc7"
ADAPTER_SHA="555f32e4ee340c90933e6146c8f86c7acd7f596667a041bdd1a33f4b8e860db8"
BOUNDARY_SHA="b2c705d079510152d0f66edc6f30d94c07b66dc1db6af0644b65109adc8d50b7"
PRE={"DuoReader/SourcePolicy.swift":"c1f1f8463ee545b8435d58394fc1d5d6bba4d92ca4527f5b8535f340da7637d4","DuoReader/CollectionStore.swift":"ff6d78f72136a7354d05577388690abdf5b504c0bc4397a3d32b774aeeb4f4c3"}
POST={"DuoReader/SourcePolicy.swift":"e981c99667f4945fb9ddca412e7e9672f5bae62579072ee56ec86f4fa640a3ae","DuoReader/CollectionStore.swift":"ba17de731aa3e4dd593497e9d0106c501fd7ced0d38da5d7240ed929b15fb839"}
MARKER="SECOND_BATCH_FINAL_D07_E06_ALL_FIXTURES_AND_STRICT_COMPILE_OK"
def load(root,ref):
    raw=sp.check_output(["git","--no-replace-objects","-C",str(root),"show",ref+":"+PRIOR],timeout=30)
    p=root/PRIOR
    if p.is_symlink() or not p.is_file() or p.stat().st_nlink!=1 or hashlib.sha256(raw).hexdigest()!=PRIOR_SHA or hashlib.sha256(p.read_bytes()).hexdigest()!=PRIOR_SHA:raise RuntimeError("prior aggregate drift")
    spec=importlib.util.spec_from_file_location("prior_aggregate",p);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    old,base,m,g,first=prior.load(root,ref)
    g.git(root,"merge-base","--is-ancestor",FAIL,ref)
    inputs={DIR+"/directory-entry.patch":PATCH_SHA,DIR+"/DownloadDirectoryEntryChecks.swift":FIXTURE_SHA,E06+"/ChapterSuggestionPresentation.swift":ADAPTER_SHA,E06+"/BoundaryTests.swift":BOUNDARY_SHA}
    for p,h in inputs.items():g.source_input(root,ref,p,h)
    d=m["additional_host_checks"][0]
    g.need(d["id"]=="D07-permit" and d["sources"]==["@RegionRules","ci/d07-capability-followup/DownloadCapabilityChecks.swift"],"exact D07 predecessor")
    d["sources"]=["@RegionRules",DIR+"/DownloadDirectoryEntryChecks.swift"]
    d["success_marker"]="D07_SOURCE_DOWNLOAD_PERMIT_DIRECTORY_ENTRY_CHECKS_OK"
    m["generated_extracts"]["RegionRules.swift"]=RULES_SHA
    e=next(p for p in m["additional_host_checks"] if p["id"]=="E06-presentation")
    g.need(e["sources"]==["DuoReader/ChapterSuggestions.swift","ci/chapter-suggestions-ui-draft/ChapterSuggestionPresentation.swift","ci/chapter-suggestions-ui-draft/Tests.swift"],"exact E06 predecessor")
    e["sources"]=["DuoReader/ChapterSuggestions.swift",E06+"/ChapterSuggestionPresentation.swift","ci/chapter-suggestions-ui-draft/Tests.swift"]
    m["additional_host_checks"].append({"id":"E06-boundary","sources":["DuoReader/ChapterSuggestions.swift",E06+"/ChapterSuggestionPresentation.swift",E06+"/BoundaryTests.swift"],"link":[],"args":[],"scope":"pure exact UTF-16 grapheme boundaries; not app integration","success_marker":"exact UTF-16 grapheme boundary checks passed"})
    class Overlay:
        def reconstruct(self,rr,rf,fixture_bytes=False):
            initial,final=base.reconstruct(rr,rf,fixture_bytes=fixture_bytes)
            g.need(len(initial)==len(final)==30,"prior exact 30 paths")
            g.need(g.sha(final["DuoReader/ChapterSuggestions.swift"])=="6e72849c5d8dd0e43623c5fe0d159c261a73b3be10f1c7ac01e7678a64e19715","exact unchanged E06 helper")
            for p,h in inputs.items():g.source_input(rr,rf,p,h)
            patch=g.source_input(rr,rf,DIR+"/directory-entry.patch",PATCH_SHA)
            with tempfile.TemporaryDirectory(prefix="final-d07-entry-") as t:
                work=Path(t);tree=work/"tree";tree.mkdir();p=work/"candidate.patch";p.write_bytes(patch)
                names={x.split(b"\t",2)[2].decode() for x in g.git(tree,"apply","--numstat","-z",str(p)).split(b"\0") if x}
                g.need(names==set(PRE)==set(POST),"final D07 scope")
                for n,want in PRE.items():
                    g.need(g.sha(final[n])==want,"ordered preimage "+n)
                    file=tree/n;file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(final[n]);file.chmod(0o644)
                g.git(tree,"apply","--check","--whitespace=error",str(p));g.git(tree,"apply","--whitespace=error",str(p))
                for n,want in POST.items():
                    file=tree/n;raw=g.regular(file)
                    g.need(stat.S_IMODE(file.lstat().st_mode)==0o644 and g.sha(raw)==want,"ordered postimage "+n)
                    final[n]=raw
                g.need({str(f.relative_to(tree)) for f in tree.rglob("*") if f.is_file() or f.is_symlink()}==names,"exact output")
            return initial,final
        def verify_epub_fixtures(self,*a):return base.verify_epub_fixtures(*a)
    return prior,old,Overlay(),m,g,first
def rules_bytes(source):
    lines=source.decode().splitlines(keepends=True)
    if sum(x.startswith("@MainActor") for x in lines)!=1:raise RuntimeError("unique rules boundary")
    end=next(i for i,x in enumerate(lines) if x.startswith("@MainActor"))
    data=("import Foundation\nimport Darwin\n"+"".join(x for x in lines[:end] if not x.startswith("import "))).encode()
    if hashlib.sha256(data).hexdigest()!=RULES_SHA:raise RuntimeError("final Darwin rules SHA")
    return data
def aggregate(root,ref,prior,old,follow,m,g,first):
    sdk=old.toolchain(g,first);old.verify_prepared(root,ref,follow,g)
    print("PRIOR_AGGREGATE_RUN 51975693900 SEVEN_FIXTURES_AND_STRICT_APP_PASS_D07_E06_FAIL",flush=True)
    labels=[p["id"] for p in m["additional_host_checks"]]
    g.need(len(labels)==10 and len(set(labels))==10,"nine required groups plus unique E06 boundary")
    prior.rules_bytes=rules_bytes
    with tempfile.TemporaryDirectory(prefix="second-final-fixes-") as t:
        work=Path(t)
        try:results=prior.fixtures(root,ref,follow,m,g,sdk,work)
        except Exception as error:
            print("PRIVATE_FIXTURE_SETUP_FAILURE",repr(error),flush=True)
            results={n:"BLOCKED" for n in labels}
            for n in labels:print("HOST_FIXTURE",n,"BLOCKED",flush=True)
        app=prior.phase(root,work,"strict-app-execution",[sys.executable,"-I","-B",root/DIR/"run.py","app","--ref",ref],3600,prior.APP_MARKER,32<<20)
        print("STRICT_APP","PASS" if app else "FAIL",flush=True)
        g.need(set(results)==set(labels) and all(results[x]=="PASS" for x in labels) and app,"required final independent fixtures or strict app audit failed")
    print(MARKER,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("check","prepare","compile","app"));p.add_argument("--ref",required=True);a=p.parse_args()
    prior,old,follow,m,g,first=load(ROOT,a.ref)
    if a.mode=="check":
        _,final=follow.reconstruct(ROOT,a.ref,fixture_bytes=True);rules_bytes(final["DuoReader/SourcePolicy.swift"]);print("D07_E06_FINAL_SOURCE_REGRESSIONS OK",flush=True)
    elif a.mode=="prepare":old.prepare(ROOT,a.ref,follow,g);print("D07_E06_FINAL_SOURCE_ONLY OK",flush=True)
    elif a.mode=="app":prior.strict_app(ROOT,a.ref,old,follow,g,first)
    else:aggregate(ROOT,a.ref,prior,old,follow,m,g,first)
