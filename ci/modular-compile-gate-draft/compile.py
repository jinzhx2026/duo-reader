"""One Mac compile-only fixture/build runner; never boots or executes app."""
import argparse,base64,hashlib,importlib.util,json,os,platform,re,runpy,subprocess as sp,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import gate
ROOT=Path.cwd()
def run(label,cmd,timeout=300,cwd=ROOT):
    print("MODULE",label,"BEGIN",flush=True)
    try:sp.run([str(x) for x in cmd],cwd=cwd,timeout=timeout,check=True)
    except (OSError,sp.SubprocessError) as e:raise RuntimeError(label+" failed") from e
    print("MODULE",label,"OK",flush=True)
def excerpt(text,start,end):
    lines=text.splitlines(keepends=True)
    a=next(i for i,x in enumerate(lines) if x.startswith(start))
    b=next(i for i,x in enumerate(lines[a:],a) if x.startswith(end))
    return "".join(lines[a:b+1])
def before(text,prefix):
    return "".join(text.splitlines(keepends=True)[:next(i for i,x in enumerate(text.splitlines()) if x.startswith(prefix))])
def fixtures(root,tmp):
    sdk=sp.check_output(["xcrun","--sdk","macosx","--show-sdk-path"],text=True,timeout=30).strip()
    def swift(label,names,args=()):
        exe=tmp/label
        run(label+"-compile",["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk",sdk,*names,"-o",exe])
        run(label+"-fixture",[exe,*args],120)
    swift("E06",["DuoReader/ChapterSuggestions.swift","ci/chapter-suggestions-draft/Tests.swift"])
    swift("D05",["DuoReader/GroupDraftPolicy.swift","ci/group-draft-d05/GroupDraftPolicyTests.swift"])
    policy=(root/"DuoReader/SourcePolicy.swift").read_text()
    pure=before(policy,"@MainActor")
    rules=tmp/"RegionRules.swift"
    rules.write_text("import Foundation\n"+"".join(x for x in pure.splitlines(keepends=True) if not x.startswith("import ")))
    swift("D06",[rules,"ci/source-policy-route-draft/RegionPolicyChecks.swift"])
    swift("B08",["DuoReader/ReaderLayout.swift","DuoReader/ReadingWindow.swift","ci/paper-haptic-draft/PaperHapticChecks.swift"])
    swift("C-audio",["DuoReader/ListeningIntent.swift","ci/audio-session-intent-draft/IntentCheck.swift"])
    # Archive fixture uses exact same synthetic originals and previous
    # reviewed test sources, with actual final combined helper/plan.
    txt="落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
    epub=runpy.run_path(str(root/"ci/epub-d09/build_fixture.py"))["build"]()
    docx=base64.b64decode((root/"ci/docx-sdk273/Harbor.b64").read_bytes())
    for name,data,want in (
        ("Harbor.txt",txt,"6d97c23a7da31503ece1749e3d25700cfb6f2b945820502de4eda78330412e17"),
        ("PocketOrbit.epub",epub,"c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a"),
        ("Harbor.docx",docx,"8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2")):
        gate.need(gate.sha(data)==want,"D10 fixture bytes "+name)
        (tmp/name).write_bytes(data)
    main=tmp/"main.swift"
    main.write_text((root/"ci/archive-integrity-draft/main.swift").read_text().replace("try ArchiveFileCheck.verify(","_ = try ArchiveFileCheck.verify(")+(root/"ci/archive-transaction-draft/host_extra.swift").read_text())
    swift("D10-helper",["DuoReader/ArchiveFileCheck.swift",main],[tmp/"originals",tmp/"Harbor.txt",tmp/"PocketOrbit.epub",tmp/"Harbor.docx"])
    index=tmp/"Index.swift";index.write_text(before((root/"DuoReader/CollectionStore.swift").read_text(),"@MainActor"))
    lang=tmp/"CatalogLanguage.swift"
    language=excerpt(policy,"enum CatalogLanguage:","}")
    old=gate.blob(root,gate.BASE,"DuoReader/SourcePolicy.swift").decode()
    gate.need(language==excerpt(old,"enum CatalogLanguage:","}"),"D10: Region changed CatalogLanguage excerpt")
    lang.write_text(language)
    swift("D10-plan",[index,lang,"DuoReader/ArchiveFileCheck.swift","DuoReader/ArchiveRecoveryPlan.swift","ci/archive-transaction-followup-draft/ArchivePlanChecks.swift"],[tmp/"transaction",tmp/"Harbor.txt",tmp/"PocketOrbit.epub"])
    run("shared-reader",["bash","ci/test_reader.sh"],300)
    run("shared-collection",["bash","ci/test_collection.sh"],300)
def compiler(root,ref):
    gate.need(platform.system()=="Darwin" and platform.machine()=="arm64","Mac arm64 only; no native claim on Linux")
    gate.need(os.environ.get("DEVELOPER_DIR")=="/Applications/Xcode_27.3.app/Contents/Developer","exact Xcode path")
    v=sp.check_output(["xcodebuild","-version"],text=True,timeout=30).splitlines()
    sdk=sp.check_output(["xcrun","--sdk","iphonesimulator","--show-sdk-version"],text=True,timeout=30).strip()
    gate.need(v==["Xcode 27.3","Build version 27C47"] and sdk=="27.3","exact toolchain")
    changed=gate.assert_prepared(root,ref)
    with tempfile.TemporaryDirectory(prefix="six-module-fixtures-") as t:
        fixtures(root,Path(t))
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
    # Exactly one app/extension/XCTest compilation (no test action).
    print("MODULE APP-COMPILE BEGIN",flush=True)
    c.build()
    print("MODULE APP-COMPILE OK",flush=True)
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
    gate.assert_prepared(root,ref)
    print("SIX MODULES FIXTURES AND COMPILE ONLY OK",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--ref",required=True)
    a=p.parse_args();compiler(ROOT,a.ref)
